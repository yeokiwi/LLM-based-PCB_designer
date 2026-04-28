# PCB Designer AI Agent

An open-source agentic pipeline that turns a natural-language hardware
description into a manufacturable PCB.

> **Status — v0.2.0.** Stages 1-5 are wired end-to-end against pluggable
> LLM providers. Layout and Gerber generation still stub out to the EDA
> backend; see [Roadmap](#roadmap).

## Pipeline

```
prompt
  │
  ▼
[1] requirements   ── BoardRequirements   ✅ wired
[2] bom            ── BillOfMaterials     ✅ wired (LLM + distributor loop)
[3] datasheet      ── cached PDFs         ✅ wired (httpx, content-addressed)
[4] footprint      ── KiCad library names ✅ wired (LLM)
[5] schematic      ── flat netlist        ✅ wired (LLM, refdes-validated)
[6] layout         ── placement+routing   ⏳ stub  (KiCad + Freerouting)
[7] gerber         ── manufacturing files ⏳ stub
```

Each stage is a `Stage` subclass under `src/pcb_designer/pipeline/`. They
communicate by mutating a shared `PipelineState` (see `models.py`).

## Pluggable LLMs

The pipeline only talks to LLMs through `pcb_designer.llm.LLMProvider`.
Four concrete providers are included:

| Provider   | `PCB_LLM_PROVIDER` | Notes                                                              |
|------------|--------------------|--------------------------------------------------------------------|
| Anthropic  | `anthropic`        | Default; uses prompt caching on the system message.               |
| OpenAI     | `openai`           | Standard `chat.completions` with tool calls.                      |
| DeepSeek   | `deepseek`         | OpenAI-compatible. Models: `deepseek-chat`, `deepseek-reasoner`.  |
| Local      | `local`            | Any OpenAI-compatible server (Ollama, vLLM, LM Studio…).          |

To use DeepSeek:

```bash
export PCB_LLM_PROVIDER=deepseek
export PCB_LLM_MODEL=deepseek-chat
export DEEPSEEK_API_KEY=sk-...
```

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
# Stages 1-5 (everything wired today). The CLI's `design` command stops at
# Gerber, but layout/gerber are still stubs and will no-op.
pcb-designer design "A small USB-C dev board with an STM32G0 that blinks an LED"

# Just the first stage if you only want structured requirements:
pcb-designer requirements "A small USB-C dev board with an STM32G0 that blinks an LED" \
  --out artifacts/req.json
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

- **BOM stage**: replace `StubDistributor` with real Octopart / Digi-Key /
  Mouser adapters (interface is already in `distributor/base.py`).
- **Footprint stage**: resolve LLM-proposed names against an actual KiCad
  `.pretty` library; on miss, fall back to vision-LLM extraction from the
  cached datasheet PDF and emit a generated `.kicad_mod`.
- **Schematic stage**: optionally lower the netlist into a
  [`SKiDL`](https://github.com/devbisme/skidl) script for round-tripping
  through KiCad's importer.
- **Layout stage**: KiCad `pcbnew` placement, Freerouting via DSN.
- **Gerber stage**: `kicad-cli pcb export gerbers` + drill + P&P.
- **Altium / Cadence adapters**.

## License

Apache-2.0.
