"""Command-line entry point: ``pcb-designer``."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.json import JSON

from pcb_designer.orchestrator import Orchestrator

app = typer.Typer(help="PCB Designer AI Agent — natural language to manufacturable PCB.")
console = Console()


@app.command()
def requirements(
    prompt: str = typer.Argument(..., help="Natural-language board description."),
    out: Path | None = typer.Option(None, "--out", "-o", help="Write JSON to this path."),
) -> None:
    """Parse a description into structured BoardRequirements (only stage wired in v0.1.0)."""
    orch = Orchestrator()
    state = orch.run(prompt, stop_after="requirements")
    if state.requirements is None:
        console.print("[red]Requirements stage produced no output.[/red]")
        raise typer.Exit(code=1)

    payload = state.requirements.model_dump()
    text = json.dumps(payload, indent=2)
    console.print(JSON(text))
    if out is not None:
        out.write_text(text)
        console.print(f"[green]Wrote[/green] {out}")


@app.command()
def design(
    prompt: str = typer.Argument(..., help="Natural-language board description."),
) -> None:
    """Run the full pipeline. Most stages are stubs in v0.1.0."""
    orch = Orchestrator()
    state = orch.run(prompt)
    console.print(JSON(state.model_dump_json()))


def main() -> None:
    app()


if __name__ == "__main__":
    sys.exit(main())
