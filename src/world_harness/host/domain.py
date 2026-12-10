"""Validated five-part DomainPack configuration."""
from __future__ import annotations
import json
from pathlib import Path
from dataclasses import dataclass

class DomainPackError(ValueError): pass

@dataclass(frozen=True)
class DomainPackConfig:
    map: dict
    activities: list
    values: dict
    economy: dict
    copy: dict

def _obj(value, path):
    if not isinstance(value, dict): raise DomainPackError(f"{path}: expected object")
    return value

def load_domain_pack(source: str | Path | dict) -> DomainPackConfig:
    if isinstance(source, (str, Path)):
        try: data=json.loads(Path(source).read_text())
        except (OSError, json.JSONDecodeError) as exc: raise DomainPackError(f"pack: {exc}") from exc
    else: data=source
    data=_obj(data, "pack")
    names=("map", "activities", "values", "economy", "copy")
    for name in names:
        if name not in data: raise DomainPackError(f"{name}: required")
    if not isinstance(data['activities'], list) or not data['activities']:
        raise DomainPackError("activities: expected non-empty array")
    return DomainPackConfig(*(_obj(data[n], n) if n != 'activities' else data[n] for n in names))
