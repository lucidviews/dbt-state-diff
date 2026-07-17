from dataclasses import dataclass
from typing import Callable, Dict


@dataclass
class DimensionChange:
    changed: bool
    detail: dict


def _unrendered_config(node: dict) -> dict:
    return node.get("unrendered_config") or {}


def _persist_docs(node: dict) -> dict:
    return (node.get("config") or {}).get("persist_docs") or {}


def same_body(old: dict, new: dict) -> DimensionChange:
    o, n = old.get("raw_code"), new.get("raw_code")
    return DimensionChange(o != n, {"old": o, "new": n})


# Fields dbt's config comparison marks CompareBehavior.Exclude, so they do NOT
# count toward same_config. database/schema/alias are compared separately by
# same_database_representation. Verified against dbt-core config.py; this set is
# dbt-version-dependent.
_CONFIG_EXCLUDE = {"database", "schema", "alias", "tags", "group"}


def same_config(old: dict, new: dict) -> DimensionChange:
    oc, nc = _unrendered_config(old), _unrendered_config(new)
    changes = {}
    for key in sorted(set(oc) | set(nc)):
        if key in _CONFIG_EXCLUDE:
            continue
        if oc.get(key) != nc.get(key):
            changes[key] = {"old": oc.get(key), "new": nc.get(key)}
    return DimensionChange(bool(changes), {"changes": changes})


def same_fqn(old: dict, new: dict) -> DimensionChange:
    o, n = old.get("fqn"), new.get("fqn")
    return DimensionChange(o != n, {"old": o, "new": n})


def same_database_representation(old: dict, new: dict) -> DimensionChange:
    oc, nc = _unrendered_config(old), _unrendered_config(new)
    changes = {}
    for key in ("database", "schema", "alias"):
        if oc.get(key) != nc.get(key):
            changes[key] = {"old": oc.get(key), "new": nc.get(key)}
    return DimensionChange(bool(changes), {"changes": changes})


def same_persisted_description(old: dict, new: dict) -> DimensionChange:
    # Mirrors dbt: use the NEW node's persist_docs settings to decide what counts.
    persist = _persist_docs(new)
    changes = {}

    if persist.get("relation"):
        if old.get("description") != new.get("description"):
            changes["description"] = {
                "old": old.get("description"),
                "new": new.get("description"),
            }

    if persist.get("columns"):
        old_cols = {k: (v or {}).get("description") for k, v in (old.get("columns") or {}).items()}
        new_cols = {k: (v or {}).get("description") for k, v in (new.get("columns") or {}).items()}
        if old_cols != new_cols:
            changes["columns"] = {"old": old_cols, "new": new_cols}

    return DimensionChange(bool(changes), {"changes": changes})


DIMENSIONS: Dict[str, Callable[[dict, dict], DimensionChange]] = {
    "body": same_body,
    "config": same_config,
    "persisted_description": same_persisted_description,
    "fqn": same_fqn,
    "relation": same_database_representation,
}


def compare_node(old: dict, new: dict) -> dict:
    return {name: fn(old, new) for name, fn in DIMENSIONS.items()}
