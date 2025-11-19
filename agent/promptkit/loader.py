"""
提示词加载与渲染系统

核心功能：
1. 加载节点提示词片段（7段标准片段）
2. 加载共享协议和节点特定协议
3. 加载角色参数和资产
4. 使用 Jinja2 渲染变量
5. 基于文件 mtime 的缓存机制
6. Top-N 注入策略（按需过滤资产）
"""

import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional, Set
from jinja2 import Environment, FileSystemLoader, TemplateNotFound
import yaml
from langchain_core.messages import BaseMessage
from agent.utils.logging import log_diag

logger = logging.getLogger(__name__)
_WARNED_PATHS: set[str] = set()


def _warn_once(path: Path, message: str) -> None:
    key = str(path)
    if key in _WARNED_PATHS:
        return
    _WARNED_PATHS.add(key)
    logger.warning(message)


class PromptError(Exception):
    """提示词相关错误基类"""
    pass


class MissingVariableError(PromptError):
    """缺少必填变量"""
    pass


class ManifestError(PromptError):
    """Manifest 配置错误"""
    pass


class PromptStore:
    """
    提示词加载与渲染系统
    
    功能：
    - 按 manifest 顺序加载和拼接提示词片段
    - 加载共享协议和角色资产
    - 使用 Jinja2 渲染变量
    - 基于文件 mtime 的缓存机制
    - Top-N 注入策略
    """
    
    def __init__(self, root: str = "prompts"):
        """
        初始化 PromptStore
        
        Args:
            root: 提示词根目录
        """
        self.root = Path(root)
        if not self.root.exists():
            raise PromptError(f"提示词根目录不存在: {self.root}")
        
        # 缓存：{(node, role): (mtime, rendered_template)}
        self.cache: Dict[tuple, tuple] = {}
        
        # Jinja2 环境
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(self.root)),
            autoescape=False,
            trim_blocks=True,
            lstrip_blocks=True
        )
        
        # 注册自定义过滤器
        self.jinja_env.filters['to_json'] = self._filter_to_json
        self.jinja_env.filters['to_list'] = self._filter_to_list
        
        log_diag(logger, f"PromptStore ready | root={self.root}")
    
    def render(
        self,
        node: str,
        role: str,
        variables: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        渲染节点提示词
        
        Args:
            node: 节点名称 (ae1/ae2/ae3/sc/de)
            role: 角色 ID (role0/role1)
            variables: 节点特定变量
        
        Returns:
            {"system": "...", "user": "...", "style": {...}}
        
        Raises:
            PromptError: 提示词加载/渲染错误
            MissingVariableError: 缺少必填变量
        """
        logger.debug(f"开始渲染提示词: node={node}, role={role}")
        
        # 1. 检查缓存
        cache_key = (node, role)
        if cache_key in self.cache:
            cached_mtime, cached_data = self.cache[cache_key]
            if self._is_cache_valid(node, role, cached_mtime):
                logger.debug(f"使用缓存的提示词: {node}/{role}")
                return self._render_variables(cached_data, variables)
        
        # 2. 加载 manifest
        manifest = self._load_manifest(node)
        
        # 3. 加载并拼接片段
        fragments = self._load_fragments(node, manifest)
        
        # 4. 加载共享协议
        shared_protocols = self._load_shared_protocols(manifest)
        
        # 5. 加载角色参数
        role_params = self._load_role_params(role)
        
        # 6. 加载角色资产
        role_assets = self._load_role_assets(role)
        
        # 7. 组装提示词模板
        prompt_template = self._assemble_prompt(
            fragments=fragments,
            shared_protocols=shared_protocols,
            manifest=manifest
        )
        
        # 8. 缓存
        current_mtime = self._get_max_mtime(node, role)
        cached_data = {
            "template": prompt_template,
            "role_params": role_params,
            "role_assets": role_assets,
            "manifest": manifest
        }
        self.cache[cache_key] = (current_mtime, cached_data)
        
        logger.debug(f"提示词加载完成，已缓存: {node}/{role}")
        
        # 9. 渲染变量
        return self._render_variables(cached_data, variables)
    
    def _load_manifest(self, node: str) -> Dict[str, Any]:
        """
        加载节点 manifest
        
        Args:
            node: 节点名称
        
        Returns:
            manifest 字典
        
        Raises:
            ManifestError: manifest 不存在或格式错误
        """
        manifest_path = self.root / "core" / node / f"{node}.manifest.yaml"
        
        if not manifest_path.exists():
            raise ManifestError(f"Manifest 不存在: {manifest_path}")
        
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                manifest = yaml.safe_load(f)
            
            logger.debug(f"加载 manifest: {manifest_path}")
            return manifest
        
        except Exception as e:
            raise ManifestError(f"Manifest 解析失败: {manifest_path}, 错误: {e}")
    
    def _load_fragments(self, node: str, manifest: Dict) -> Dict[str, str]:
        """
        加载节点的7段片段
        
        Args:
            node: 节点名称
            manifest: manifest 字典
        
        Returns:
            {fragment_name: content}
        """
        fragments = {}
        sections = manifest.get("sections", [])
        
        if not sections:
            logger.warning(f"Manifest 中没有定义 sections: {node}")
            return fragments
        
        node_path = self.root / "core" / node
        
        for section in sections:
            file_name = section.get("file")
            if not file_name:
                continue
            
            fragment_path = node_path / file_name
            
            if fragment_path.exists():
                try:
                    with open(fragment_path, "r", encoding="utf-8") as f:
                        content = f.read()
                    fragments[file_name] = content
                    logger.debug(f"加载片段: {fragment_path}")
                except Exception as e:
                    logger.error(f"加载片段失败: {fragment_path}, 错误: {e}")
                    fragments[file_name] = ""
            else:
                _warn_once(fragment_path, f"片段不存在: {fragment_path}")
                fragments[file_name] = ""
        
        return fragments
    
    def _load_shared_protocols(self, manifest: Dict) -> Dict[str, str]:
        """
        加载共享协议和节点特定协议
        
        支持以下 manifest 字段：
        - inherit_shared_protocols: 旧格式，兼容性支持
        - shared_protocols: 共享协议列表
        - node_protocols: 节点特定协议列表
        
        Args:
            manifest: manifest 字典
        
        Returns:
            {protocol_name: content}
        """
        protocols = {}
        
        # 收集所有协议路径（支持多种格式）
        protocol_paths = []
        
        # 1. 旧格式：inherit_shared_protocols（兼容性）
        protocol_paths.extend(manifest.get("inherit_shared_protocols", []))
        
        # 2. 新格式：shared_protocols
        shared_protocols = manifest.get("shared_protocols", [])
        for protocol_name in shared_protocols:
            # 如果是文件名，添加 _shared_protocols 前缀
            if not protocol_name.startswith("_shared_protocols/"):
                protocol_paths.append(f"_shared_protocols/{protocol_name}")
            else:
                protocol_paths.append(protocol_name)
        
        # 3. 节点特定协议：node_protocols
        node_protocols = manifest.get("node_protocols", [])
        node_name = manifest.get("id", "")
        for protocol_name in node_protocols:
            # 如果是相对路径（如 "protocols/xxx.md"），添加节点前缀
            if not protocol_name.startswith("core/"):
                protocol_paths.append(f"core/{node_name}/{protocol_name}")
            else:
                protocol_paths.append(protocol_name)
        
        # 加载所有协议
        for protocol_path_str in protocol_paths:
            protocol_path = self.root / protocol_path_str
            
            if protocol_path.exists():
                try:
                    with open(protocol_path, "r", encoding="utf-8") as f:
                        content = f.read()
                    protocol_name = protocol_path.stem
                    protocols[protocol_name] = content
                    logger.debug(f"加载协议: {protocol_path}")
                except Exception as e:
                    logger.error(f"加载协议失败: {protocol_path}, 错误: {e}")
            else:
                _warn_once(protocol_path, f"协议文件不存在: {protocol_path}")
        
        return protocols
    
    def _load_role_params(self, role: str) -> Dict[str, Any]:
        """
        加载角色参数（5张卡片）
        
        Args:
            role: 角色 ID
        
        Returns:
            角色参数字典
        """
        params = {}
        role_path = self.root / "roles" / role / "params"
        
        if not role_path.exists():
            _warn_once(role_path, f"角色参数目录不存在: {role_path}")
            return params
        
        # 加载5张卡片
        param_files = {
            "role_identity": "card1_role_identity.json",
            "products_services": "card2_products_services.json",
            "ops_config": "card3_operations_config.json",
            "cust_perception": "card4_customer_perception.json",
            "proactive_engagement": "card5_proactive_engagement.json"
        }
        
        for key, filename in param_files.items():
            file_path = role_path / filename
            if file_path.exists():
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        params[key] = json.load(f)
                    logger.debug(f"加载角色参数: {file_path}")
                except Exception as e:
                    logger.error(f"加载角色参数失败: {file_path}, 错误: {e}")
                    params[key] = {}
            else:
                _warn_once(file_path, f"角色参数文件不存在: {file_path}")
                params[key] = {}
        
        return params
    
    def _load_role_assets(self, role: str) -> Dict[str, Any]:
        """
        加载角色资产
        
        Args:
            role: 角色 ID
        
        Returns:
            角色资产字典
        """
        assets = {}
        role_path = self.root / "roles" / role / "asset"
        
        if not role_path.exists():
            _warn_once(role_path, f"角色资产目录不存在: {role_path}")
            return assets
        
        # 加载资产文件（必需资产）
        required_asset_files = {
            "actions_catalog": "actions.json",
            "chains_catalog": "chains.json",
            "dips_catalog": "dips.json",
            "playbooks": "playbooks.json",
            "milestones": "milestones.json"
        }
        
        # 可选资产（不存在时不报警告）
        optional_asset_files = {
            "lifecycle_map": "lifecycleMap.json"
        }
        
        # 加载必需资产
        for key, filename in required_asset_files.items():
            file_path = role_path / filename
            if file_path.exists():
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        assets[key] = json.load(f)
                    logger.debug(f"加载角色资产: {file_path}")
                except Exception as e:
                    logger.error(f"加载角色资产失败: {file_path}, 错误: {e}")
                    assets[key] = {}
            else:
                _warn_once(file_path, f"角色资产文件不存在: {file_path}")
                assets[key] = {}
        
        # 加载可选资产（静默失败）
        for key, filename in optional_asset_files.items():
            file_path = role_path / filename
            if file_path.exists():
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        assets[key] = json.load(f)
                    logger.debug(f"加载可选角色资产: {file_path}")
                except Exception as e:
                    logger.error(f"加载可选角色资产失败: {file_path}, 错误: {e}")
                    assets[key] = {}
            else:
                # 可选资产不存在时不报警告，只记录 debug 日志
                logger.debug(f"可选角色资产不存在（跳过）: {file_path}")
                assets[key] = {}
        
        return assets
    
    def _assemble_prompt(
        self,
        fragments: Dict[str, str],
        shared_protocols: Dict[str, str],
        manifest: Dict[str, Any]
    ) -> str:
        """
        组装完整提示词模板
        
        Args:
            fragments: 片段字典
            shared_protocols: 共享协议字典
            manifest: manifest 字典（用于获取片段顺序）
        
        Returns:
            完整提示词模板
        """
        parts = []
        
        # 从 manifest 中获取片段顺序
        sections = manifest.get("sections", [])
        
        if sections:
            # 按 manifest 定义的顺序组装片段
            for section in sections:
                file_name = section.get("file")
                if file_name and file_name in fragments:
                    parts.append(fragments[file_name])
        else:
            # 降级：使用默认顺序（兼容旧格式）
            fragment_order = [
                "1_identity.md",
                "2_mission.md",
                "3_boundaries.md",
                "4_methodology.md",
                "5_io_contract.md",
                "6_quality_checklist.md",
                "7_activation.md"
            ]
            
            for fragment_name in fragment_order:
                if fragment_name in fragments:
                    parts.append(fragments[fragment_name])
        
        # 在末尾添加共享协议
        if shared_protocols:
            parts.append("\n\n## 共享协议\n")
            for protocol_name, protocol_content in shared_protocols.items():
                parts.append(f"\n### {protocol_name}\n\n{protocol_content}")
        
        return "\n\n".join(parts)
    
    def _render_variables(
        self,
        cached_data: Dict,
        variables: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        渲染变量
        
        Args:
            cached_data: 缓存的数据（template + role_params + role_assets + manifest）
            variables: 节点特定变量
        
        Returns:
            {"system": "...", "user": "...", "style": {...}}
        
        Raises:
            MissingVariableError: 缺少必填变量
        """
        # 0. 转换 LangChain 消息对象为字典（如果存在）
        variables = self._convert_langchain_messages(variables)
        
        # 1. 合并变量
        all_variables = {
            **cached_data["role_params"],
            **cached_data["role_assets"],
            **variables
        }
        
        # 2. 应用智能资产过滤（每次渲染时都执行，因为过滤条件可能不同）
        all_variables = self._apply_topn_filter(all_variables, variables)
        
        # 3. 验证必填变量
        manifest = cached_data["manifest"]
        required_vars = manifest.get("variables", {}).get("required", [])
        self._validate_required_vars(all_variables, required_vars)
        
        # 4. 使用 Jinja2 渲染
        try:
            template = self.jinja_env.from_string(cached_data["template"])
            rendered = template.render(**all_variables)
        except Exception as e:
            raise PromptError(f"Jinja2 渲染失败: {e}")
        
        # 5. 提取 style 配置
        style = manifest.get("style", {})
        
        # 6. 返回结果（system 和 user 都是完整的提示词）
        return {
            "system": rendered.strip(),
            "user": "",  # 用户提示词由节点自行构建
            "style": style
        }
    
    def _apply_topn_filter(
        self,
        all_variables: Dict[str, Any],
        node_variables: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        应用智能资产过滤策略
        
        过滤规则：
        1. DE 节点：只加载 command_for_de.dip_chain_to_execute 中的 DIPs
        2. SC 节点：基于 ae3_sales_process_snapshot.process_gps.stage_id 过滤 Playbooks/Chains
        3. 通用支持资产（SUPPORT_/HELLO_/GOODBYE_ 等）始终保留
        
        Args:
            all_variables: 所有变量
            node_variables: 节点特定变量
        
        Returns:
            过滤后的变量字典
        """
        # 1. DE 节点：按 DIP 链过滤
        command_for_de = node_variables.get("command_for_de")
        if command_for_de and "dips_catalog" in all_variables:
            dip_chain = command_for_de.get("dip_chain_to_execute", [])
            if dip_chain:
                full_dips_data = all_variables["dips_catalog"]
                
                if isinstance(full_dips_data, list):
                    # 直接是列表格式
                    filtered_dips_list = [
                        dip for dip in full_dips_data
                        if dip.get("id") in dip_chain
                    ]
                    all_variables["dips_catalog"] = filtered_dips_list
                    logger.info(f"DE 过滤：从 {len(full_dips_data)} 个 DIPs 中保留 {len(filtered_dips_list)} 个")
                elif isinstance(full_dips_data, dict) and "dips" in full_dips_data:
                    # {"dips": [...]} 格式
                    full_dips_list = full_dips_data["dips"]
                    filtered_dips_list = [
                        dip for dip in full_dips_list
                        if dip.get("id") in dip_chain
                    ]
                    all_variables["dips_catalog"] = {"dips": filtered_dips_list}
                    logger.info(f"DE 过滤：从 {len(full_dips_list)} 个 DIPs 中保留 {len(filtered_dips_list)} 个")
                elif isinstance(full_dips_data, dict):
                    # {"DIP_ID": {...}} 格式
                    filtered_dips = {
                        dip_id: full_dips_data[dip_id]
                        for dip_id in dip_chain
                        if dip_id in full_dips_data
                    }
                    all_variables["dips_catalog"] = filtered_dips
                    logger.info(f"DE 过滤：保留 {len(filtered_dips)} 个 DIPs")
        
        # 2. SC 节点：按阶段过滤 Playbooks/Chains/Actions
        ae3_snapshot = node_variables.get("ae3_sales_process_snapshot", {})
        process_gps = ae3_snapshot.get("process_gps", {})
        current_stage = process_gps.get("stage_id", "")
        
        if current_stage:
            # 过滤 Playbooks
            if "playbooks" in all_variables:
                all_variables["playbooks"] = self._filter_assets_by_stage(
                    all_variables["playbooks"],
                    current_stage,
                    "Playbooks"
                )
            
            # 过滤 Chains
            if "chains_catalog" in all_variables:
                all_variables["chains_catalog"] = self._filter_assets_by_stage(
                    all_variables["chains_catalog"],
                    current_stage,
                    "Chains"
                )
            
            # Actions 通常不需要过滤，因为它们是信号定义
        
        return all_variables
    
    def _filter_assets_by_stage(
        self,
        assets_data: Any,
        current_stage: str,
        asset_type: str
    ) -> Any:
        """
        按阶段过滤资产
        
        保留规则：
        1. 当前阶段的资产
        2. 通用支持资产（SUPPORT_/HELLO_/GOODBYE_/GENERAL_ 等）
        
        Args:
            assets_data: 资产数据（dict 或 list）
            current_stage: 当前阶段 ID（如 "CONSULTATION", "DIAG" 等）
            asset_type: 资产类型名称（用于日志）
        
        Returns:
            过滤后的资产数据
        """
        # 标准化阶段名称（移除可能的后缀）
        stage_keywords = self._extract_stage_keywords(current_stage)
        
        # 通用资产前缀（始终保留）
        universal_prefixes = ["SUPPORT_", "HELLO_", "GOODBYE_", "GENERAL_", "COMMON_", "FALLBACK_"]
        
        def should_keep_asset(asset_id: str, asset_data: dict = None) -> bool:
            """判断是否保留该资产"""
            # 1. 检查是否是通用资产
            for prefix in universal_prefixes:
                if prefix in asset_id:
                    return True
            
            # 2. 检查是否匹配当前阶段
            for keyword in stage_keywords:
                if keyword in asset_id:
                    return True
            
            # 3. 对于 Playbook，检查其触发条件中的里程碑
            # 如果 requires 或 blocks 中包含当前阶段的里程碑，也应该保留
            if asset_data and asset_type == "Playbooks":
                trigger = asset_data.get("trigger", {})
                requires = trigger.get("requires", [])
                blocks = trigger.get("blocks", [])
                
                # 检查 requires 和 blocks 中的里程碑
                for milestone_id in requires + blocks:
                    for keyword in stage_keywords:
                        if keyword in milestone_id:
                            return True
            
            return False
        
        # 处理不同的数据结构
        if isinstance(assets_data, dict):
            if "playbooks" in assets_data or "chains" in assets_data or "dips" in assets_data:
                # 新格式：{"playbooks": [...]} 或 {"chains": [...]}
                key = "playbooks" if "playbooks" in assets_data else ("chains" if "chains" in assets_data else "dips")
                assets_list = assets_data[key]
                filtered_list = [
                    asset for asset in assets_list
                    if should_keep_asset(asset.get("id", ""), asset)
                ]
                logger.info(
                    f"SC 阶段过滤（{current_stage}）：{asset_type} 从 {len(assets_list)} 个减少到 {len(filtered_list)} 个"
                )
                return {key: filtered_list}
            else:
                # 旧格式：{"ASSET_ID": {...}}
                filtered_dict = {
                    asset_id: asset_data
                    for asset_id, asset_data in assets_data.items()
                    if should_keep_asset(asset_id)
                }
                logger.info(
                    f"SC 阶段过滤（{current_stage}）：{asset_type} 从 {len(assets_data)} 个减少到 {len(filtered_dict)} 个"
                )
                return filtered_dict
        elif isinstance(assets_data, list):
            # 直接是列表
            filtered_list = [
                asset for asset in assets_data
                if should_keep_asset(asset.get("id", ""), asset)
            ]
            logger.info(
                f"SC 阶段过滤（{current_stage}）：{asset_type} 从 {len(assets_data)} 个减少到 {len(filtered_list)} 个"
            )
            return filtered_list
        
        return assets_data
    
    def _extract_stage_keywords(self, stage_id: str) -> List[str]:
        """
        从阶段 ID 中提取关键词
        
        例如：
        - "CONSULTATION" → ["CONSULT", "CONSULTATION"]
        - "DIAG" → ["DIAG", "DIAGNOSTIC"]
        - "VALUE" → ["VALUE"]
        
        Args:
            stage_id: 阶段 ID
        
        Returns:
            关键词列表
        """
        stage_id = stage_id.upper()
        
        # 阶段映射表
        stage_mapping = {
            "CONSULTATION": ["CONSULT", "CONSULTATION"],
            "CONSULT": ["CONSULT", "CONSULTATION"],
            "DIAGNOSTIC": ["DIAG", "DIAGNOSTIC"],
            "DIAG": ["DIAG", "DIAGNOSTIC"],
            "VALUE": ["VALUE"],
            "PLAN": ["PLAN"],
            "PAYMENT": ["PAYMENT", "PAY"],
            "PAY": ["PAYMENT", "PAY"],
            "LOGISTICS": ["LOGI", "LOGISTICS"],
            "LOGI": ["LOGI", "LOGISTICS"],
            "NURTURE": ["NURTURE"],
            "RETENTION": ["RETENTION", "RETAIN"],
            "RETAIN": ["RETENTION", "RETAIN"]
        }
        
        return stage_mapping.get(stage_id, [stage_id])
    
    def _convert_langchain_messages(self, variables: Dict[str, Any]) -> Dict[str, Any]:
        """
        转换变量中的 LangChain 消息对象为字典
        
        LangGraph 的 add_messages reducer 会将字典消息转换为 LangChain 的 BaseMessage 对象。
        此方法将它们转换回字典格式，以便在 Jinja2 模板中使用。
        
        Args:
            variables: 原始变量字典
        
        Returns:
            转换后的变量字典
        """
        result = {}
        for key, value in variables.items():
            if isinstance(value, list):
                # 转换消息列表
                result[key] = [
                    self._message_to_dict(item) if isinstance(item, BaseMessage) else item
                    for item in value
                ]
            elif isinstance(value, BaseMessage):
                # 转换单个消息
                result[key] = self._message_to_dict(value)
            else:
                result[key] = value
        return result
    
    def _message_to_dict(self, msg: BaseMessage) -> Dict[str, Any]:
        """
        将 LangChain 消息对象转换为字典
        
        Args:
            msg: LangChain 消息对象
        
        Returns:
            字典格式的消息
        """
        return {
            "role": msg.type,  # 'human', 'ai', 'system'
            "content": msg.content,
            **msg.additional_kwargs
        }
    
    def _validate_required_vars(
        self,
        variables: Dict[str, Any],
        required: List[str]
    ):
        """
        验证必填变量
        
        Args:
            variables: 变量字典
            required: 必填变量列表
        
        Raises:
            MissingVariableError: 缺少必填变量
        """
        missing = [var for var in required if var not in variables]
        if missing:
            raise MissingVariableError(
                f"缺少必填变量: {', '.join(missing)}"
            )
    
    def _is_cache_valid(self, node: str, role: str, cached_mtime: float) -> bool:
        """
        检查缓存是否有效
        
        Args:
            node: 节点名称
            role: 角色 ID
            cached_mtime: 缓存的最大 mtime
        
        Returns:
            True 如果缓存有效
        """
        try:
            current_mtime = self._get_max_mtime(node, role)
            return current_mtime <= cached_mtime
        except Exception as e:
            logger.warning(f"检查缓存失效时出错: {e}")
            return False
    
    def _get_max_mtime(self, node: str, role: str) -> float:
        """
        获取所有相关文件的最大 mtime
        
        检查文件：
        - core/{node}/*.md
        - core/{node}/*.yaml
        - _shared_protocols/*.md
        - roles/{role}/params/*.json
        - roles/{role}/asset/*.json
        
        Args:
            node: 节点名称
            role: 角色 ID
        
        Returns:
            最大 mtime
        """
        files_to_check = []
        
        # 核心片段和 manifest
        node_path = self.root / "core" / node
        if node_path.exists():
            files_to_check.extend(node_path.glob("*.md"))
            files_to_check.extend(node_path.glob("*.yaml"))
        
        # 共享协议
        shared_path = self.root / "_shared_protocols"
        if shared_path.exists():
            files_to_check.extend(shared_path.glob("*.md"))
        
        # 角色文件
        role_path = self.root / "roles" / role
        if role_path.exists():
            params_path = role_path / "params"
            asset_path = role_path / "asset"
            if params_path.exists():
                files_to_check.extend(params_path.glob("*.json"))
            if asset_path.exists():
                files_to_check.extend(asset_path.glob("*.json"))
        
        # 计算最大 mtime
        if not files_to_check:
            return 0.0
        
        return max(f.stat().st_mtime for f in files_to_check if f.exists())
    
    def clear_cache(self):
        """清空缓存"""
        self.cache.clear()
        logger.info("缓存已清空")
    
    @staticmethod
    def _filter_to_json(value: Any, indent: int = 2) -> str:
        """
        Jinja2 过滤器：将对象转为格式化的 JSON
        
        用法: {{ products_services | to_json }}
        """
        return json.dumps(value, ensure_ascii=False, indent=indent)
    
    @staticmethod
    def _filter_to_list(value: Any) -> str:
        """
        Jinja2 过滤器：将列表或字典转为 Markdown 列表
        
        用法: {{ products_services.products | to_list }}
        """
        if isinstance(value, list):
            return "\n".join(f"- {item}" for item in value)
        elif isinstance(value, dict):
            return "\n".join(f"- {k}: {v}" for k, v in value.items())
        else:
            return str(value)
