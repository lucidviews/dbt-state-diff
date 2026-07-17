import json
import re
from typing import Optional

SUPPORTED_SCHEMA_VERSIONS = {10, 11, 12}


class ManifestError(Exception):
    """Raised when a manifest cannot be read or is not a valid dbt manifest."""


def load_manifest(path: str) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError as exc:
        raise ManifestError(f"Manifest file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ManifestError(f"Invalid JSON in manifest {path}: {exc}") from exc

    if not isinstance(data, dict) or "nodes" not in data:
        raise ManifestError(f"File does not look like a dbt manifest (no 'nodes' key): {path}")
    return data


def schema_version(manifest: dict) -> Optional[int]:
    raw = (manifest.get("metadata") or {}).get("dbt_schema_version")
    if not raw:
        return None
    match = re.search(r"/v(\d+)\.json", raw)
    return int(match.group(1)) if match else None
