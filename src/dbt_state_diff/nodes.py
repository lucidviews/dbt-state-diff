RELEVANT_RESOURCE_TYPES = {"model", "seed", "snapshot", "test"}


def relevant_nodes(manifest: dict) -> dict:
    nodes = manifest.get("nodes") or {}
    return {
        uid: node
        for uid, node in nodes.items()
        if node.get("resource_type") in RELEVANT_RESOURCE_TYPES
    }


def disabled_nodes(manifest: dict) -> dict:
    disabled = manifest.get("disabled") or {}
    result = {}
    for uid, entries in disabled.items():
        if not entries:
            continue
        node = entries[0]
        if node.get("resource_type") in RELEVANT_RESOURCE_TYPES:
            result[uid] = node
    return result
