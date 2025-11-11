#!/usr/bin/env python3
import json, sys, os, glob
from jsonschema import validate, ValidationError

ROOT = os.path.dirname(os.path.abspath(__file__)) + "/.."
SC = ROOT + "/schemas"
ROLE = ROOT + "/prompts/roles/role0/role0_asset"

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
for a in acts.get("actions",[]):
    validate(a, act_schema)

# Validate Milestones
miles = json.load(open(f"{ROLE}/milestones.json","r",encoding="utf-8"))
for m in miles.get("milestones",[]):
    validate(m, mile_schema)

# Validate DIPs + conflict tactic check (simple)
dips = json.load(open(f"{ROLE}/dips.json","r",encoding="utf-8")).get("dips",[])
for d in dips:
    validate(d, dip_schema)
    proto = (d.get("format",{}).get("protocol","") or "").upper()
    must(not ("CRISIS" in proto and "EMPATHY:VALIDATE" in proto),
         f"DIP conflict tactic in {d.get('id')}")

# Validate Chains (length & questions budget proxy)
chains = json.load(open(f"{ROLE}/chains.json","r",encoding="utf-8")).get("chains",[])
for c in chains:
    validate(c, chain_schema)
    dips_len = len(c["dips"])
    must(2 <= dips_len <= 4, f"Chain dips length out of range (2..4): {c['id']}")

# Validate Playbooks
plays = json.load(open(f"{ROLE}/playbooks.json","r",encoding="utf-8")).get("playbooks",[])
for p in plays:
    validate(p, play_schema)

print("[OK] assets validated.")
