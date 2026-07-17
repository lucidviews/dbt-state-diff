# dbt-state-diff

A standalone CLI and Python library that emulates how dbt computes
`state:modified` between two `manifest.json` files, and additionally reports
**what** changed per node. dbt's own state comparison reduces every comparison
to a boolean and tells you only *which* nodes changed; this tool surfaces the
field-level detail.

- No dbt install required - it reads raw `manifest.json` as JSON.
- Standard library only, no third-party runtime dependencies.

## Install

```bash
pip install -e .        # from the repo root
# or, for development:
pip install -e ".[dev]"
```

This provides the `dbt-state-diff` console script.

## Usage

```bash
dbt-state-diff --state PREV_MANIFEST [--current target/manifest.json] \
               [--select modified|new|removed] \
               [--format text|markdown|json]
```

- `--state` points at the **previous** manifest (mirrors dbt's `--state`).
- `--current` defaults to `target/manifest.json`.
- `--select` restricts which buckets are shown (repeatable; default all).
- `--format` is `text` (default), `markdown`, or `json`.

### Exit codes

- `0` - ran successfully, no differences.
- `1` - ran successfully, differences found.
- `2` - usage/input error (missing file, invalid JSON, bad args).

### Python API

```python
from dbt_state_diff import compare_manifests

result = compare_manifests("target/manifest.json", "prev/manifest.json")
for nd in result.modified:
    print(nd.unique_id, list(nd.changed_dimensions))  # e.g. ['body', 'config']
print(result.summary)  # {"modified": ..., "new": ..., "removed": ...}
```

## What it compares

Nodes are matched by `unique_id` and bucketed into `modified` / `new` /
`removed`. A node is `modified` if any of these dimensions differ (mirroring
dbt's `state:modified`):

| Dimension | dbt method | Compared value |
|---|---|---|
| `body` | `same_body` | `raw_code` |
| `config` | `same_config` | `unrendered_config` (minus excluded keys, see below) |
| `persisted_description` | `same_persisted_description` | description / column docs, only if `persist_docs` on |
| `fqn` | `same_fqn` | `fqn` |
| `relation` | `same_database_representation` | unrendered `database`/`schema`/`alias` |

Scope is **models, seeds, snapshots, and tests only.**

### Known differences from real dbt (non-goals)

- No macro-propagation modified (a model flagged because an upstream macro's SQL
  changed).
- No `state:modified.contract`.
- Sources, exposures, metrics, semantic models, saved queries, and unit tests
  are not compared.

When exact parity with dbt selection matters, use dbt itself.

## Fidelity & versioning reference

**Keep this section current whenever the comparison logic changes.**

### Manifest version this tool was built against

- **dbt manifest schema:** **v12** (dbt-core 1.10 - 1.12+). Best-effort for
  v10/v11 (see `SUPPORTED_SCHEMA_VERSIONS` in `src/dbt_state_diff/loader.py`).
- **dbt comparison logic mirrored:** verified against **dbt-core `1.9.latest`**
  (the `same_*` semantics have been stable across the v12-era lines).
  - Node selection: `core/dbt/graph/selector_methods.py` (`StateSelectorMethod`)
  - Per-node comparison: `core/dbt/contracts/graph/nodes.py`
    (`same_body`, `same_config`, `same_persisted_description`, `same_fqn`,
    `same_database_representation`)
- **When you change the comparison logic, update this block** to state the dbt
  version / manifest schema you re-validated against.

### Where the ignored config keys are defined (fetch dynamically if stale)

`same_config` (`src/dbt_state_diff/compare.py`, constant `_CONFIG_EXCLUDE`)
ignores the config fields dbt marks `CompareBehavior.Exclude`. As currently
reflected in this tool that set is: `database`, `schema`, `alias`, `tags`,
`group` (`database`/`schema`/`alias` are compared instead by the `relation`
dimension).

This set is **defined in dbt, not here**, and can change between dbt versions.
Re-fetch the source of truth rather than trusting the list above if parity
matters:

- **Field definitions (the Exclude markers):** dbt-core
  `core/dbt/artifacts/resources/v1/config.py` - `NodeConfig` (and base config
  classes) fields whose metadata is `CompareBehavior.Exclude.meta()` or
  `metas(..., CompareBehavior.Exclude)`.
  <https://github.com/dbt-labs/dbt-core/blob/main/core/dbt/artifacts/resources/v1/config.py>
- **Comparison machinery:** dbt-common `dbt_common/contracts/config/base.py` -
  `BaseConfig.same_contents` iterates fields and calls
  `CompareBehavior.should_include(fld)` to decide what counts.
  <https://github.com/dbt-labs/dbt-common/blob/main/dbt_common/contracts/config/base.py>

If the Exclude set has changed upstream, update `_CONFIG_EXCLUDE` in
`src/dbt_state_diff/compare.py` (and this section) to match.

## Development

```bash
pip install -e ".[dev]"
python -m pytest -q
```

See `AGENTS.md` for the agent-facing usage contract, and `docs/superpowers/`
for the design spec and implementation plan.
