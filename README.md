# dbt-state-diff

A standalone CLI and Python library that emulates how dbt computes
`state:modified` between two `manifest.json` files, and additionally reports
**what** changed per node. dbt's own state comparison reduces every comparison
to a boolean and tells you only *which* nodes changed; this tool surfaces the
field-level detail.

- No dbt install required - it reads raw `manifest.json` as JSON.
- Standard library only, no third-party runtime dependencies.

## Install

Install the CLI straight from GitHub. `pipx` is recommended so the
`dbt-state-diff` console script is available on your PATH in its own isolated
environment:

```bash
pipx install git+https://github.com/lucidviews/dbt-state-diff.git
```

Alternatives:

```bash
# uv
uv tool install git+https://github.com/lucidviews/dbt-state-diff.git

# plain pip (into the current environment)
pip install git+https://github.com/lucidviews/dbt-state-diff.git
```

Pin to a specific release or commit by appending it, e.g.
`git+https://github.com/lucidviews/dbt-state-diff.git@v0.1.0`.

All of these provide the `dbt-state-diff` console script.

### From source (development)

```bash
git clone https://github.com/lucidviews/dbt-state-diff.git
cd dbt-state-diff
pip install -e ".[dev]"
python -m pytest -q
```

## Usage

```bash
dbt-state-diff --state PREV_MANIFEST --current CURRENT_MANIFEST \
               [--select modified|new|removed] \
               [--format text|markdown|json]
```

- `--state` points at the **previous** manifest (mirrors dbt's `--state`). Required.
- `--current` points at the **current** manifest. Required.
- `--select` restricts which buckets are shown (repeatable; default all).
- `--format` is `text` (default), `markdown`, or `json`.

Both manifests must be supplied explicitly; there is no default path.

### Exit codes

- `0` - ran successfully, no differences.
- `1` - ran successfully, differences found.
- `2` - usage/input error (missing file, invalid JSON, bad args).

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

- No `state:modified.contract`.
- Sources, exposures, metrics, semantic models, saved queries, and unit tests
  are not compared.

## Fidelity & versioning reference

### Manifest version this tool was built against

- **dbt manifest schema:** **v12** (dbt-core 1.10 - 1.12+). Best-effort for
  v10/v11 (see `SUPPORTED_SCHEMA_VERSIONS` in `src/dbt_state_diff/loader.py`).
- **dbt comparison logic mirrored:** verified against **dbt-core `1.9.latest`**
  (the `same_*` semantics have been stable across the v12-era lines).
  - Node selection: `core/dbt/graph/selector_methods.py` (`StateSelectorMethod`)
  - Per-node comparison: `core/dbt/contracts/graph/nodes.py`
    (`same_body`, `same_config`, `same_persisted_description`, `same_fqn`,
    `same_database_representation`)
- Relevant definitions in the dbt Core repo
  - <https://github.com/dbt-labs/dbt-core/blob/main/core/dbt/artifacts/resources/v1/config.py>
  - <https://github.com/dbt-labs/dbt-common/blob/main/dbt_common/contracts/config/base.py>

## Agents

See `AGENTS.md` for the agent-facing usage contract.
