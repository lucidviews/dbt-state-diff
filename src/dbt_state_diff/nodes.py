RELEVANT_RESOURCE_TYPES = {"model", "seed", "snapshot", "test"}


def relevant_nodes(manifest: dict) -> dict:
    nodes = manifest.get("nodes") or {}
    return {
        uid: node
        for uid, node in nodes.items()
        if node.get("resource_type") in RELEVANT_RESOURCE_TYPES
    }
