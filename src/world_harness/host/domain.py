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
    for index, activity in enumerate(data['activities']):
        if isinstance(activity, str):
            if not activity.strip():
                raise DomainPackError(f"activities[{index}]: expected non-empty name")
        elif isinstance(activity, dict) and isinstance(activity.get('key'), str) and activity['key'].strip():
            pass
        else:
            raise DomainPackError(f"activities[{index}]: expected string or object with key")
    map_data = data['map']
    for key in ('width', 'height'):
        if not isinstance(map_data.get(key), int) or map_data[key] <= 0:
            raise DomainPackError(f"map.{key}: expected positive integer")
    if not isinstance(map_data.get('places', {}), dict):
        raise DomainPackError("map.places: expected object")
    values = data['values']
    for key in ('decision_minutes', 'shop_price'):
        if key in values and not isinstance(values[key], (int, float)):
            raise DomainPackError(f"values.{key}: expected number")
    economy = data['economy']
    if not isinstance(economy.get('items', {}), dict) or not isinstance(economy.get('recipes', {}), dict):
        raise DomainPackError("economy.items/recipes: expected objects")
    for key, text in data['copy'].items():
        if not isinstance(key, str) or not isinstance(text, str):
            raise DomainPackError("copy: keys and values must be strings")
    return DomainPackConfig(*(_obj(data[n], n) if n != 'activities' else data[n] for n in names))
