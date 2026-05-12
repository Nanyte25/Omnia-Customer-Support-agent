"""
__main__.py

Click entry point for the omnia command.

Commands:
  omnia                  → interactive Rich REPL
  omnia "your question"  → one-shot query, print answer and exit
  omnia chat             → explicitly launch the REPL
  omnia tui              → launch the Textual full-screen TUI
  omnia metrics          → print session metrics JSON and exit
  omnia build-kb         → (re)build the vector knowledge base
  omnia --help           → usage

The agent is instantiated once and passed down via Click context so all
subcommands share the same loaded model and vectorstore.
"""

import sys
import click


def _build_agent(enable_judge: bool = False):
    """Shared agent construction — called once per process."""
    import sys, os

    # make sure our src package is importable when running via `python -m cli`
    pkg_root = os.path.join(os.path.dirname(__file__), "..")
    if pkg_root not in sys.path:
        sys.path.insert(0, pkg_root)

    from src.agent.agent import CustomerSupportAgent
    return CustomerSupportAgent(enable_judge=enable_judge)


@click.group(invoke_without_command=True)
@click.argument("query", required=False)
@click.option("--judge", is_flag=True, default=False, help="Enable LLM-as-judge scoring (slower)")
@click.pass_context
def cli(ctx: click.Context, query: str, judge: bool):
    """
    Omnia Retail Customer Support Agent.

    Run without arguments for the interactive REPL.
    Pass a QUERY for a single-shot answer.
    Use subcommands for other modes (tui, metrics, build-kb).
    """
    ctx.ensure_object(dict)
    ctx.obj["judge"] = judge

    if ctx.invoked_subcommand is not None:
        return

    agent = _build_agent(enable_judge=judge)

    if query:
        # one-shot mode
        agent.start_session()
        result = agent.chat(query)
        click.echo(result["message"])
        return

    # default → REPL
    from cli import repl
    repl.run(agent)


@cli.command()
@click.option("--judge", is_flag=True, default=False)
@click.pass_context
def chat(ctx: click.Context, judge: bool):
    """Interactive Rich REPL (same as running omnia with no arguments)."""
    from cli import repl
    agent = _build_agent(enable_judge=judge or ctx.obj.get("judge", False))
    repl.run(agent)


@cli.command()
@click.option("--judge", is_flag=True, default=False)
@click.pass_context
def tui(ctx: click.Context, judge: bool):
    """Full-screen Textual TUI with live pipeline trace."""
    from cli import tui as tui_module
    agent = _build_agent(enable_judge=judge or ctx.obj.get("judge", False))
    tui_module.run(agent)


@cli.command()
@click.option("--force", is_flag=True, default=False, help="Delete and rebuild from scratch")
def build_kb(force: bool):
    """Build (or rebuild) the ChromaDB knowledge base from data/*.json."""
    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    from src.config.llm_config import get_embeddings
    from src.retrieval.vectorstore import get_vectorstore

    if force:
        import shutil
        chroma_dir = os.path.join(os.path.dirname(__file__), "..", ".chroma")
        if os.path.exists(chroma_dir):
            shutil.rmtree(chroma_dir)
            click.echo("Deleted existing vectorstore.")

    click.echo("Building knowledge base…")
    vs = get_vectorstore(get_embeddings(), force_rebuild=force)
    click.echo("Done.")


if __name__ == "__main__":
    cli()
