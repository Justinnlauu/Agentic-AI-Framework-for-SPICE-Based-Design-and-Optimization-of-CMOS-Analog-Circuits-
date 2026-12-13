# Agentic AI Framework for CMOS Analog IC Design & Optimization

## What This Project Does
This Final Year Project (FYP) is a closed-loop AI framework for automated CMOS analog integrated circuit design and sizing. An AI agent (guided by modular analog design skills) proposes circuit parameters or topology updates, executes standalone Cadence Spectre simulations via a Python EDA bridge, extracts deterministic analog figures of merit (DC operating points, gain, UGBW, phase margin, eye opening, noise, power) from PSF outputs, and iterates until all hard specifications pass. Winning parameters are then back-annotated into Cadence Virtuoso schematics with full PDK/CDF callback execution for GUI-equivalent signoff.

## Current Project Status
- **Working:**
  - `analog-agent` CLI (`init-project`, `discover-pdk`, `build-schematic`, `export-and-split`, `verify`, `eval`, `sensitivity`, `optimize`, `history`, `rollback`, `backannotate`, `report`).
  - EDA/SPICE bridge: live PDK CDF discovery, engineering-unit grid snapping, remote-safe Spectre deck rendering, parallel sensitivity probing, CDF back-annotation, and `TopologySchematicBuilder`.
  - Universal PSF ASCII analyzer (`DC OP`, `DC sweep`, `AC/STB`, `transient/eye`, `noise`, composite FoM, Pareto conflict detector).
  - Append-only experiment ledger (`iterations.jsonl`), rollback, `HISTORY.md`, and HTML signoff dashboard.
  - Tier-1 reference circuit (2T & Cascode Current Mirror) + 5 offline unit test suites + 6 modular `skills/analog-*/` playbooks.
- **Unfinished / Next Up:**
  - Curated, versioned `benchmarks/` suite (`tier1/`–`tier3/` `spec.yaml` + clean `.scs` testbenches; prior runs live ad-hoc in gitignored `optimization/`).
  - Multi-corner / PVT verification, systematic baseline comparisons (random / SciPy / TuRBO vs. physics-guided agent), and thesis figure generation (see [FYP_DEV_PLAN.md](FYP_DEV_PLAN.md)).

## Repository Map
```text
.
├── README.md                              # Start here: human startup guide & agent brief
├── FYP_DEV_PLAN.md                        # Milestone-driven FYP roadmap & verification checks
├── pyproject.toml                         # Package config & `analog-agent` CLI entrypoint
├── analog_agent/                          # Core FYP framework
│   ├── cli.py                             # Start here (code): `analog-agent` CLI commands
│   ├── schemas.py                         # Pydantic v2 contracts (Spec, PDK, Digest, Ledger)
│   ├── bridge/
│   │   ├── pdk.py                         # Live PDK CDF introspection & legal grid snapping
│   │   ├── runner.py                      # Spectre deck rendering, eval, sensitivity, optimize
│   │   ├── backannotate.py                # Generic MOS + passive Virtuoso CDF back-annotation
│   │   └── topology_builder.py            # Vertical-hierarchy Virtuoso schematic SKILL builder
│   ├── analysis/
│   │   └── metrics.py                     # Universal PSF metric extractors & Pareto detector
│   ├── optimizer/
│   │   ├── ledger.py                      # JSONL history, rollback, HISTORY.md, signoff export
│   │   └── signoff.py                     # Static HTML design review dashboard builder
│   └── circuits/
│       └── current_mirror.py              # Tier-1 reference circuit (2T & Cascode Mirror)
├── benchmarks/                            # Versioned Tier 1–3 circuit specs & clean .scs TBs
├── skills/                                # Modular AI agent playbooks (`analog-*` + bridge refs)
├── tests/                                 # Offline FYP unit tests (pytest)
├── src/virtuoso_bridge/                   # Vendored Cadence Virtuoso / Spectre transport backend
└── optimization/                          # Gitignored live Spectre workspaces & raw PSF runs
```

## Quickstart Commands
```powershell
# 1. Install editable package with dev dependencies
uv pip install -e ".[dev]"

# 2. Run the offline unit test suite (no Cadence/SSH required)
uv run --extra dev pytest

# 3. Verify the CLI entrypoint
uv run analog-agent --help
```

## Agent Context Protocol
- **Start here every chat:** Read `README.md` and `FYP_DEV_PLAN.md` first before inspecting source files.
- **Never scan ignored or raw artifacts:** Never read `_archive/`, `optimization/`, `runs/`, `.raw`, `.psf`, `.log`, `.csv`, or waveform/plot outputs.
- **Stay inside your target layer:** Inspect only the specific module(s) relevant to the current task (`bridge/`, `analysis/`, `optimizer/`, `circuits/`, or a single `skills/analog-*/` file).
- **Treat `src/virtuoso_bridge/` as a black-box backend:** Do not modify or audit vendored bridge internals unless fixing a confirmed transport/PSF bug.
- **Verify before claiming done:** Run `uv run --extra dev pytest` for offline changes, and state separately what was verified offline vs. on live Cadence/PDK hardware.
