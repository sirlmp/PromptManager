"""
日志系统配置

提供统一的日志配置和工具函数
"""
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

# 默认配置
DEFAULT_LOG_LEVEL = "INFO"
DEFAULT_LOG_DIR = "temp/logs"
LOG_PROFILE = os.getenv("LOG_PROFILE", "concise").strip().lower()
_DIAG_PROFILES = {"diag", "diagnostic", "verbose", "debug"}

def setup_logging(
    log_level: Optional[str] = None,
    log_dir: Optional[str] = None,
    log_to_console: bool = True,
    log_to_file: bool = True
) -> logging.Logger:
    """
    配置日志系统
    
    Args:
        log_level: 日志级别（DEBUG/INFO/WARNING/ERROR），默认从环境变量 LOG_LEVEL 读取
        log_dir: 日志目录，默认从环境变量 LOG_DIR 读取或使用 temp/logs
        log_to_console: 是否输出到控制台
        log_to_file: 是否输出到文件
    
    Returns:
        配置好的 logger 实例
    """
    # 读取配置
    log_level = log_level or os.getenv("LOG_LEVEL", DEFAULT_LOG_LEVEL)
    log_dir = log_dir or os.getenv("LOG_DIR", DEFAULT_LOG_DIR)
    
    # 创建日志目录
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)
    
    # 生成日志文件名（按日期）
    log_filename = f"{datetime.now().strftime('%Y-%m-%d')}.log"
    log_filepath = log_path / log_filename
    
    # 配置根 logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))
    root_logger.handlers.clear()
    
    # 日志格式（更紧凑）
    formatter = logging.Formatter(
        fmt="%(asctime)s %(levelname).1s %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    # 控制台 handler
    if log_to_console:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(getattr(logging, log_level.upper()))
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)
    
    # 文件 handler
    if log_to_file:
        file_handler = logging.FileHandler(log_filepath, encoding="utf-8")
        file_handler.setLevel(getattr(logging, log_level.upper()))
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    
    # 禁用第三方库的 INFO 日志（只在失败时显示）
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)
    logging.getLogger("openai._base_client").setLevel(logging.WARNING)
    
    root_logger.info(
        "日志就绪 | level=%s file=%s profile=%s",
        log_level.upper(),
        log_filepath,
        LOG_PROFILE
    )
    
    return root_logger

def get_logger(name: str) -> logging.Logger:
    """
    获取指定名称的 logger
    
    Args:
        name: logger 名称（通常是模块名）
    
    Returns:
        logger 实例
    """
    return logging.getLogger(f"agent.{name}")


def is_diag_enabled() -> bool:
    """判断是否启用详尽日志模式"""
    return LOG_PROFILE in _DIAG_PROFILES


def log_diag(logger: logging.Logger, message: str, level: int = logging.DEBUG) -> None:
    """仅在诊断模式下输出的日志"""
    if is_diag_enabled():
        logger.log(level, message)


def format_log(event: str, **fields) -> str:
    """统一的 key-value 日志格式"""
    compact_fields = [
        f"{key}={value}"
        for key, value in fields.items()
        if value is not None and value != ""
    ]
    if compact_fields:
        return f"{event} | {' '.join(compact_fields)}"
    return event

def log_node_execution(
    logger: logging.Logger,
    node_name: str,
    duration_ms: float,
    token_usage: Optional[dict] = None,
    error: Optional[Exception] = None
):
    """
    记录节点执行信息
    
    Args:
        logger: logger 实例
        node_name: 节点名称
        duration_ms: 执行耗时（毫秒）
        token_usage: token 消耗统计（可选）
        error: 异常信息（可选）
    """
    if error:
        logger.error(
            f"节点 {node_name} 执行失败 [耗时={duration_ms:.2f}ms]",
            exc_info=error
        )
    else:
        log_msg = f"节点 {node_name} 执行完成 [耗时={duration_ms:.2f}ms]"
        
        if token_usage:
            total_tokens = token_usage.get("total_tokens", 0)
            prompt_tokens = token_usage.get("prompt_tokens", 0)
            completion_tokens = token_usage.get("completion_tokens", 0)
            log_msg += f" [tokens={total_tokens} (prompt={prompt_tokens}, completion={completion_tokens})]"
        
        logger.info(log_msg)

def log_llm_call(
    logger: logging.Logger,
    model: str,
    prompt_length: int,
    response_length: int,
    token_usage: Optional[dict] = None,
    duration_ms: Optional[float] = None
):
    """
    记录 LLM 调用信息
    
    Args:
        logger: logger 实例
        model: 模型名称
        prompt_length: 提示词长度（字符数）
        response_length: 响应长度（字符数）
        token_usage: token 消耗统计（可选）
        duration_ms: 调用耗时（毫秒，可选）
    """
    log_msg = f"LLM 调用 [model={model}, prompt_len={prompt_length}, response_len={response_length}]"
    
    if token_usage:
        total_tokens = token_usage.get("total_tokens", 0)
        log_msg += f" [tokens={total_tokens}]"
    
    if duration_ms:
        log_msg += f" [耗时={duration_ms:.2f}ms]"
    
    logger.debug(log_msg)
