import difflib
import json
from typing import Optional, Set

from .diff import DiffResult, NodeDiff

ALL_BUCKETS = {"modified", "new", "removed"}


def _buckets(select: Optional[Set[str]]) -> Set[str]:
    return ALL_BUCKETS if select is None else (set(select) & ALL_BUCKETS)


def _body_unified_diff(old: Optional[str], new: Optional[str]) -> str:
    old_lines = (old or "").splitlines()
    new_lines = (new or "").splitlines()
    diff_lines = difflib.unified_diff(old_lines, new_lines, lineterm="", n=3)
    # Drop the ---/+++ file headers; keep hunks.
    body = [ln for ln in diff_lines if not ln.startswith("---") and not ln.startswith("+++")]
    return "\n".join(body)


def _dimension_lines(dc_name: str, detail: dict) -> list:
    lines = []
    if dc_name == "body":
        lines.append("    · body changed")
        diff_text = _body_unified_diff(detail.get("old"), detail.get("new"))
        for dl in diff_text.splitlines():
            lines.append(f"        {dl}")
    elif dc_name == "fqn":
        lines.append(f"    · fqn changed: {detail.get('old')} -> {detail.get('new')}")
    else:  # config, relation, persisted_description
        label = {
            "config": "config changed",
            "relation": "relation changed",
            "persisted_description": "persisted description changed",
        }[dc_name]
        parts = []
        for key, change in (detail.get("changes") or {}).items():
            parts.append(f"{key}: {change['old']} -> {change['new']}")
        lines.append(f"    · {label}: " + "; ".join(parts))
    return lines


def render_text(result: DiffResult, select: Optional[Set[str]] = None) -> str:
    buckets = _buckets(select)
    out = []

    if "modified" in buckets:
        out.append(f"Modified ({len(result.modified)})")
        for nd in result.modified:
            out.append(f"  {nd.unique_id}")
            for name, dc in nd.changed_dimensions.items():
                out.extend(_dimension_lines(name, dc.detail))
        out.append("")

    if "new" in buckets:
        out.append(f"New ({len(result.new)})")
        for uid in result.new:
            out.append(f"  {uid}")
        out.append("")

    if "removed" in buckets:
        out.append(f"Removed ({len(result.removed)})")
        for uid in result.removed:
            out.append(f"  {uid}")
        out.append("")

    return "\n".join(out).rstrip() + "\n"


def render_markdown(result: DiffResult, select: Optional[Set[str]] = None) -> str:
    buckets = _buckets(select)
    out = ["# dbt state diff", ""]

    if "modified" in buckets:
        out.append(f"## Modified ({len(result.modified)})")
        for nd in result.modified:
            out.append(f"- `{nd.unique_id}`")
            for name, dc in nd.changed_dimensions.items():
                if name == "body":
                    out.append("  - body changed")
                    diff_text = _body_unified_diff(dc.detail.get("old"), dc.detail.get("new"))
                    out.append("    ```diff")
                    for dl in diff_text.splitlines():
                        out.append(f"    {dl}")
                    out.append("    ```")
                elif name == "fqn":
                    out.append(f"  - fqn changed: `{dc.detail.get('old')}` -> `{dc.detail.get('new')}`")
                else:
                    parts = [
                        f"{k}: `{c['old']}` -> `{c['new']}`"
                        for k, c in (dc.detail.get("changes") or {}).items()
                    ]
                    out.append(f"  - {name} changed: " + "; ".join(parts))
        out.append("")

    if "new" in buckets:
        out.append(f"## New ({len(result.new)})")
        out.extend(f"- `{uid}`" for uid in result.new)
        out.append("")

    if "removed" in buckets:
        out.append(f"## Removed ({len(result.removed)})")
        out.extend(f"- `{uid}`" for uid in result.removed)
        out.append("")

    return "\n".join(out).rstrip() + "\n"


def _node_to_dict(nd: NodeDiff) -> dict:
    dims = {}
    for name, dc in nd.changed_dimensions.items():
        dims[name] = {"changed": True, **dc.detail}
    return {"unique_id": nd.unique_id, "resource_type": nd.resource_type, "dimensions": dims}


def to_json_dict(result: DiffResult, select: Optional[Set[str]] = None) -> dict:
    buckets = _buckets(select)
    modified = [_node_to_dict(nd) for nd in result.modified] if "modified" in buckets else []
    new = list(result.new) if "new" in buckets else []
    removed = list(result.removed) if "removed" in buckets else []
    return {
        "schema_version": 1,
        "summary": {"modified": len(modified), "new": len(new), "removed": len(removed)},
        "manifest_schema_version": {
            "current": result.current_schema_version,
            "previous": result.previous_schema_version,
        },
        "modified": modified,
        "new": new,
        "removed": removed,
    }


def render_json(result: DiffResult, select: Optional[Set[str]] = None) -> str:
    return json.dumps(to_json_dict(result, select), indent=2)
