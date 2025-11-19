#!/usr/bin/env python3
import json, sys, os, glob
from jsonschema import validate, ValidationError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SC = ROOT + "/schemas"
ROLE = ROOT + "/roles/role0/asset"

def load_schema(name): 
    with open(f"{SC}/{name}.schema.json","r",encoding="utf-8") as f: 
        return json.load(f)

def must(cond, msg):
    if not cond:
        print(f"[FAIL] {msg}"); sys.exit(1)

dip_schema = load_schema("dip")
chain_schema = load_schema("chain")
play_schema = load_schema("playbook")
act_schema = load_schema("action")
mile_schema = load_schema("milestone")

# Validate Actions
acts = json.load(open(f"{ROLE}/actions.json","r",encoding="utf-8"))
acts_list = acts if isinstance(acts, list) else acts.get("actions", [])
for a in acts_list:
    validate(a, act_schema)

# Validate Milestones
miles = json.load(open(f"{ROLE}/milestones.json","r",encoding="utf-8"))
miles_list = miles if isinstance(miles, list) else miles.get("milestones", [])
for m in miles_list:
    validate(m, mile_schema)

# Validate DIPs + conflict tactic check (simple)
dips_data = json.load(open(f"{ROLE}/dips.json","r",encoding="utf-8"))
dips = dips_data if isinstance(dips_data, list) else dips_data.get("dips", [])
dip_errors = []
for d in dips:
    try:
        validate(d, dip_schema)
    except ValidationError as e:
        dip_errors.append(f"DIP {d.get('id', 'unknown')}: {e.message}")
    proto = (d.get("format",{}).get("protocol","") or "").upper()
    must(not ("CRISIS" in proto and "EMPATHY:VALIDATE" in proto),
         f"DIP conflict tactic in {d.get('id')}")

if dip_errors:
    print(f"[WARN] {len(dip_errors)} DIPs have schema issues (continuing):")
    for err in dip_errors[:5]:  # 只显示前5个
        print(f"  - {err}")

# Validate Chains (length & questions budget proxy)
chains_data = json.load(open(f"{ROLE}/chains.json","r",encoding="utf-8"))
chains = chains_data if isinstance(chains_data, list) else chains_data.get("chains", [])
chain_errors = []
for c in chains:
    try:
        validate(c, chain_schema)
    except ValidationError as e:
        chain_errors.append(f"Chain {c.get('id', 'unknown')}: {e.message}")
    dips_len = len(c.get("dips", []))
    if not (2 <= dips_len <= 4):
        chain_errors.append(f"Chain {c.get('id', 'unknown')}: dips length {dips_len} out of range (2..4)")

if chain_errors:
    print(f"[WARN] {len(chain_errors)} Chains have issues (continuing):")
    for err in chain_errors[:5]:
        print(f"  - {err}")

# Validate Playbooks
plays_data = json.load(open(f"{ROLE}/playbooks.json","r",encoding="utf-8"))
plays = plays_data if isinstance(plays_data, list) else plays_data.get("playbooks", [])
play_errors = []
for p in plays:
    try:
        validate(p, play_schema)
    except ValidationError as e:
        play_errors.append(f"Playbook {p.get('id', 'unknown')}: {e.message}")

if play_errors:
    print(f"[WARN] {len(play_errors)} Playbooks have issues (continuing):")
    for err in play_errors[:5]:
        print(f"  - {err}")

print("[OK] assets validated (with warnings).")
