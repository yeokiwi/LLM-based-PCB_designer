# PCB Designer AI Agent

An open-source agentic pipeline that turns a natural-language hardware
description into a manufacturable PCB.

> **Status — v0.1.0 skeleton.** The architecture is in place and the
> first stage (natural language → structured requirements) works
> end-to-end. The remaining stages are stubs with clearly defined
> contracts; see [Roadmap](#roadmap).

## Pipeline

```
prompt
  │
  ▼
[1] requirements   ── BoardRequirements   ✅ wired end-to-end
[2] bom            ── BillOfMaterials     ⏳ stub
[3] datasheet      ── per-part PDFs       ⏳ stub
[4] footprint      ── .kicad_mod files    ⏳ stub
[5] schematic      ── netlist             ⏳ stub
[6] layout         ── placement+routing   ⏳ stub  (KiCad + Freerouting)
[7] gerber         ── manufacturing files ⏳ stub
```

Each stage is a `Stage` subclass under `src/pcb_designer/pipeline/`. They
communicate by mutating a shared `PipelineState` (see `models.py`).

## Pluggable LLMs

The pipeline only talks to LLMs through `pcb_designer.llm.LLMProvider`.
Three concrete providers are included:

| Provider   | `PCB_LLM_PROVIDER` | Notes                                            |
|------------|--------------------|--------------------------------------------------|
| Anthropic  | `anthropic`        | Default; uses prompt caching on the system msg. |
| OpenAI     | `openai`           | Standard `chat.completions` with tool calls.    |
| Local      | `local`            | Any OpenAI-compatible server (Ollama, vLLM…).   |

## EDA backends

The `EdaBackend` interface is implemented by:

- `KiCadBackend` — first-class target (KiCad 8 + Freerouting).
- `AltiumBackend`, `CadenceBackend` — adapter stubs, planned.

## Install

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env  # then fill in your API key
```

## Use

```bash
# Stage 1 only (the one wired today):
pcb-designer requirements "A small USB-C dev board with an STM32G0 that blinks an LED" \
  --out artifacts/req.json

# Full pipeline (most stages no-op for now):
pcb-designer design "A small USB-C dev board with an STM32G0 that blinks an LED"
```

Programmatic use:

```python
from pcb_designer.orchestrator import Orchestrator

state = Orchestrator().run(
    "USB-C dev board with an STM32G0 blinking an LED",
    stop_after="requirements",
)
print(state.requirements.model_dump_json(indent=2))
```

## Tests

```bash
pytest
```

The requirements stage is covered by tests using a `FakeLLM` double, so
no API key is required to run the suite.

## Roadmap

- **BOM stage**: LLM proposes parts → distributor lookup (Octopart /
  Digi-Key / Mouser) → re-prompt on stockouts.
- **Footprint stage**: KiCad library match → community lookup → vision-LLM
  extraction from datasheet land patterns → deterministic `.kicad_mod`.
- **Schematic stage**: LLM emits a [`SKiDL`](https://github.com/devbisme/skidl)
  script bounded by datasheet reference designs.
- **Layout stage**: KiCad `pcbnew` placement, Freerouting via DSN.
- **Gerber stage**: `kicad-cli pcb export gerbers` + drill + P&P.
- **Altium / Cadence adapters**.

## License

Apache-2.0.
