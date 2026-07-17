from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .compare import DimensionChange, compare_node
from .loader import load_manifest, schema_version
from .nodes import relevant_nodes


@dataclass
class NodeDiff:
    unique_id: str
    resource_type: str
    dimensions: Dict[str, DimensionChange]

    @property
    def changed_dimensions(self) -> Dict[str, DimensionChange]:
        return {name: dc for name, dc in self.dimensions.items() if dc.changed}


@dataclass
class DiffResult:
    modified: List[NodeDiff] = field(default_factory=list)
    new: List[str] = field(default_factory=list)
    removed: List[str] = field(default_factory=list)
    current_schema_version: Optional[int] = None
    previous_schema_version: Optional[int] = None

    @property
    def summary(self) -> dict:
        return {
            "modified": len(self.modified),
            "new": len(self.new),
            "removed": len(self.removed),
        }

    @property
    def has_changes(self) -> bool:
        return bool(self.modified or self.new or self.removed)


def diff_manifests(current: dict, previous: dict) -> DiffResult:
    cur_nodes = relevant_nodes(current)
    prev_nodes = relevant_nodes(previous)

    modified: List[NodeDiff] = []
    new: List[str] = []
    for uid, node in cur_nodes.items():
        if uid in prev_nodes:
            dims = compare_node(prev_nodes[uid], node)
            if any(dc.changed for dc in dims.values()):
                modified.append(NodeDiff(uid, node.get("resource_type", ""), dims))
        else:
            new.append(uid)

    removed = [uid for uid in prev_nodes if uid not in cur_nodes]

    modified.sort(key=lambda nd: nd.unique_id)
    return DiffResult(
        modified=modified,
        new=sorted(new),
        removed=sorted(removed),
        current_schema_version=schema_version(current),
        previous_schema_version=schema_version(previous),
    )


def compare_manifests(current_path: str, previous_path: str) -> DiffResult:
    current = load_manifest(current_path)
    previous = load_manifest(previous_path)
    return diff_manifests(current, previous)
