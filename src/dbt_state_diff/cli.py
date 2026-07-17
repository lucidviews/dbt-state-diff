import argparse
import sys
from typing import List, Optional

from .diff import diff_manifests
from .loader import SUPPORTED_SCHEMA_VERSIONS, ManifestError, load_manifest, schema_version
from .render import render_json, render_markdown, render_text


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dbt-state-diff",
        description="Emulate dbt state:modified and show a diff between two manifest.json files.",
    )
    parser.add_argument("--state", required=True, help="Path to the PREVIOUS manifest.json")
    parser.add_argument(
        "--current", default="target/manifest.json", help="Path to the current manifest.json"
    )
    parser.add_argument(
        "--select",
        action="append",
        choices=["modified", "new", "removed"],
        help="Bucket(s) to show; repeatable. Default: all.",
    )
    parser.add_argument(
        "--format", choices=["text", "markdown", "json"], default="text", help="Output format."
    )
    return parser


def _warn_unsupported(manifest: dict, label: str) -> None:
    version = schema_version(manifest)
    if version is not None and version not in SUPPORTED_SCHEMA_VERSIONS:
        print(
            f"warning: {label} manifest schema version v{version} is not officially "
            f"supported (supported: {sorted(SUPPORTED_SCHEMA_VERSIONS)}); attempting anyway.",
            file=sys.stderr,
        )


def main(argv: Optional[List[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        current = load_manifest(args.current)
        previous = load_manifest(args.state)
    except ManifestError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    _warn_unsupported(current, "current")
    _warn_unsupported(previous, "previous (--state)")

    result = diff_manifests(current, previous)
    select = set(args.select) if args.select else None

    if args.format == "json":
        print(render_json(result, select))
    elif args.format == "markdown":
        print(render_markdown(result, select))
    else:
        print(render_text(result, select))

    buckets = select if select is not None else {"modified", "new", "removed"}
    changed = bool(
        ("modified" in buckets and result.modified)
        or ("new" in buckets and result.new)
        or ("removed" in buckets and result.removed)
    )
    return 1 if changed else 0


if __name__ == "__main__":
    sys.exit(main())
