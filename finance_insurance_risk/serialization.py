"""Schema v1 serialization, validation, integrity checks, and delta JSON save/load."""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Tuple

from .models import (
    SCHEMA_VERSION,
    AgentBroker,
    CatastropheReport,
    Claim,
    Insurer,
    Policy,
    RecordedEvent,
    ReinsuranceTreaty,
)
from .money import ZERO


@dataclass
class InsuranceWorldState:
    schema_version: int = SCHEMA_VERSION
    insurers: Dict[str, Insurer] = field(default_factory=dict)
    staff: Dict[str, AgentBroker] = field(default_factory=dict)
    policies: Dict[str, Policy] = field(default_factory=dict)
    events: Dict[str, RecordedEvent] = field(default_factory=dict)
    claims: Dict[str, Claim] = field(default_factory=dict)
    treaties: List[ReinsuranceTreaty] = field(default_factory=list)
    catastrophes: List[CatastropheReport] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "insurers": {k: v.to_dict() for k, v in self.insurers.items()},
            "staff": {k: v.to_dict() for k, v in self.staff.items()},
            "policies": {k: v.to_dict() for k, v in self.policies.items()},
            "events": {k: v.to_dict() for k, v in self.events.items()},
            "claims": {k: v.to_dict() for k, v in self.claims.items()},
            "treaties": [t.to_dict() for t in self.treaties],
            "catastrophes": [c.to_dict() for c in self.catastrophes],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InsuranceWorldState":
        version = data.get("schema_version")
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported schema_version {version!r}; expected {SCHEMA_VERSION}")
        return cls(
            schema_version=version,
            insurers={k: Insurer.from_dict(v) for k, v in data.get("insurers", {}).items()},
            staff={k: AgentBroker.from_dict(v) for k, v in data.get("staff", {}).items()},
            policies={k: Policy.from_dict(v) for k, v in data.get("policies", {}).items()},
            events={k: RecordedEvent.from_dict(v) for k, v in data.get("events", {}).items()},
            claims={k: Claim.from_dict(v) for k, v in data.get("claims", {}).items()},
            treaties=[ReinsuranceTreaty.from_dict(t) for t in data.get("treaties", [])],
            catastrophes=[CatastropheReport.from_dict(c) for c in data.get("catastrophes", [])],
        )


def validate_state(state: InsuranceWorldState) -> List[str]:
    """Run integrity checks across insurers, policies, events, claims, and invariants."""
    errors: List[str] = []
    if state.schema_version != SCHEMA_VERSION:
        errors.append(f"Invalid schema_version: {state.schema_version}")

    for pid, p in state.policies.items():
        if p.insurer_id not in state.insurers:
            errors.append(f"Policy {pid} references missing insurer {p.insurer_id}")
        if not p.allow_cap_override_rule and p.total_paid_claims > p.liability_cap:
            errors.append(f"Policy {pid} total_paid_claims exceeds liability_cap")
        if p.annual_premium <= ZERO:
            errors.append(f"Policy {pid} has non-positive premium")

    seen_paid_keys = set()
    for cid, c in state.claims.items():
        if c.policy_id not in state.policies:
            errors.append(f"Claim {cid} references missing policy {c.policy_id}")
        if c.event_id not in state.events:
            errors.append(f"Claim {cid} references missing event {c.event_id}")
        if c.insurer_id not in state.insurers:
            errors.append(f"Claim {cid} references missing insurer {c.insurer_id}")
        if c.stage.value == "paid":
            if c.idempotency_key in seen_paid_keys:
                errors.append(f"Duplicate paid claim idempotency key: {c.idempotency_key}")
            seen_paid_keys.add(c.idempotency_key)

    return errors


# --- Delta JSON Diff & Apply ---

def compute_delta(base: Dict[str, Any], current: Dict[str, Any]) -> Dict[str, Any]:
    """Compute a minimal delta dictionary mapping changed keys/records from base -> current."""
    delta: Dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "set": {},
        "delete": [],
    }
    for key in sorted(set(base.keys()) | set(current.keys())):
        if key == "schema_version":
            continue
        in_base = key in base
        in_curr = key in current
        if in_base and not in_curr:
            delta["delete"].append(key)
        elif in_curr and not in_base:
            delta["set"][key] = copy.deepcopy(current[key])
        elif base[key] != current[key]:
            b_val, c_val = base[key], current[key]
            if isinstance(b_val, dict) and isinstance(c_val, dict):
                sub_set: Dict[str, Any] = {}
                sub_del: List[str] = []
                for sk in sorted(set(b_val.keys()) | set(c_val.keys())):
                    if sk in b_val and sk not in c_val:
                        sub_del.append(sk)
                    elif sk in c_val and (sk not in b_val or b_val[sk] != c_val[sk]):
                        sub_set[sk] = copy.deepcopy(c_val[sk])
                delta["set"][key] = {"__dict_delta__": True, "set": sub_set, "delete": sub_del}
            else:
                delta["set"][key] = copy.deepcopy(c_val)
    return delta


def apply_delta(base: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    """Apply a delta dictionary produced by `compute_delta` onto a base snapshot."""
    if delta.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"Unsupported delta schema_version: {delta.get('schema_version')!r}")
    out = copy.deepcopy(base)
    for key in delta.get("delete", []):
        out.pop(key, None)
    for key, val in delta.get("set", {}).items():
        if isinstance(val, dict) and val.get("__dict_delta__") is True:
            target = out.get(key)
            if not isinstance(target, dict):
                target = {}
            for sk in val.get("delete", []):
                target.pop(sk, None)
            for sk, sv in val.get("set", {}).items():
                target[sk] = copy.deepcopy(sv)
            out[key] = target
        else:
            out[key] = copy.deepcopy(val)
    out["schema_version"] = SCHEMA_VERSION
    return out


def save_json(path: str | Path, state: InsuranceWorldState) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(state.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def load_json(path: str | Path) -> InsuranceWorldState:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return InsuranceWorldState.from_dict(data)


def save_delta_json(path: str | Path, base: InsuranceWorldState, current: InsuranceWorldState) -> Tuple[Path, Dict[str, Any]]:
    delta = compute_delta(base.to_dict(), current.to_dict())
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(delta, ensure_ascii=False, indent=2), encoding="utf-8")
    return p, delta


def load_delta_json(path: str | Path, base: InsuranceWorldState) -> InsuranceWorldState:
    delta = json.loads(Path(path).read_text(encoding="utf-8"))
    merged = apply_delta(base.to_dict(), delta)
    return InsuranceWorldState.from_dict(merged)
