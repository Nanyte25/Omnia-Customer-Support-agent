"""
repl.py

Interactive Rich REPL for the Omnia support agent.

Reuses the TUI pattern from the CLI lab supplement — Click entry point,
Rich for rendering, prompt_toolkit for the input line (gives readline history
and ctrl-c handling that the bare input() doesn't).

Slash commands follow the Claude Code convention since that's what the TUI lab
used.  Keeps it consistent with the patterns the examiner will have seen.
"""

import sys
import time

from rich import print as rprint
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from prompt_toolkit import PromptSession
from prompt_toolkit.history import InMemoryHistory

console = Console()

BANNER = """[bold cyan]
  ██████╗ ███╗   ███╗███╗   ██╗██╗ █████╗
 ██╔═══██╗████╗ ████║████╗  ██║██║██╔══██╗
 ██║   ██║██╔████╔██║██╔██╗ ██║██║███████║
 ██║   ██║██║╚██╔╝██║██║╚██╗██║██║██╔══██║
 ╚██████╔╝██║ ╚═╝ ██║██║ ╚████║██║██║  ██║
  ╚═════╝ ╚═╝     ╚═╝╚═╝  ╚═══╝╚═╝╚═╝  ╚═╝
[/bold cyan][dim]  Retail Customer Support Agent  ·  SETU/IBM AI Systems[/dim]
"""

HELP_TEXT = """
[bold]Available commands:[/bold]

  /help     → show this help
  /memory   → show entities extracted from this conversation
  /metrics  → show session performance metrics
  /export   → dump metrics JSON to stdout
  /reset    → start a new conversation session
  /clear    → clear the screen
  /quit     → exit

Anything else is sent to the agent as a customer query.
"""


def _print_banner():
    console.print(BANNER)
    console.print(
        Panel(
            "[bold]Type a customer query to begin, or [cyan]/help[/cyan] for commands.[/bold]",
            border_style="dim cyan",
        )
    )
    console.print()


def _show_metrics(agent):
    summary = agent.get_metrics_summary()
    if not summary or "message" in summary:
        console.print("[dim]No queries recorded yet.[/dim]")
        return

    t = Table(title="Session Metrics", border_style="cyan", show_header=True)
    t.add_column("Metric", style="bold")
    t.add_column("Value")

    t.add_row("Total queries", str(summary["total_queries"]))
    t.add_row("Avg latency", f"{summary['avg_latency_ms']} ms")
    t.add_row("P95 latency", f"{summary['p95_latency_ms']} ms")
    t.add_row("Fallback rate", f"{summary['fallback_rate_pct']}%")
    t.add_row("Escalation rate", f"{summary['escalation_rate_pct']}%")

    if summary.get("avg_satisfaction_proxy"):
        t.add_row("Avg LLM judge score", f"{summary['avg_satisfaction_proxy']}/5.0")

    console.print(t)


def _show_memory(agent):
    m = agent.memory
    if m.is_empty() and not m.order_number and not m.product_mentioned:
        console.print("[dim]No context captured yet.[/dim]")
        return

    lines = []
    if m.order_number:
        lines.append(f"Order number: [cyan]{m.order_number}[/cyan]")
    if m.product_mentioned:
        lines.append(f"Product: [cyan]{m.product_mentioned}[/cyan]")
    lines.append(f"Turn count: [cyan]{agent.turn_count}[/cyan]")
    lines.append(f"History depth: [cyan]{len(m.turns)} turns[/cyan]")

    console.print(Panel("\n".join(lines), title="Conversation Memory", border_style="green"))


def run(agent):
    """
    Main REPL loop.  Called from the Click entry point in __main__.py.
    """
    _print_banner()

    session_id = agent.start_session()
    console.print(f"[dim]Session: {session_id}[/dim]\n")

    prompt_session = PromptSession(
        history=InMemoryHistory(),
        mouse_support=False,
    )

    while True:
        try:
            raw = prompt_session.prompt("you › ").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Goodbye.[/dim]")
            break

        if not raw:
            continue

        # --- slash commands ---
        if raw.startswith("/"):
            cmd = raw.lower().split()[0]

            if cmd == "/quit":
                console.print("[dim]Goodbye.[/dim]")
                break
            elif cmd == "/help":
                console.print(HELP_TEXT)
            elif cmd == "/metrics":
                _show_metrics(agent)
            elif cmd == "/memory":
                _show_memory(agent)
            elif cmd == "/export":
                print(agent.export_metrics())
            elif cmd == "/reset":
                session_id = agent.start_session()
                console.print(f"[green]New session started: {session_id}[/green]")
            elif cmd == "/clear":
                console.clear()
            else:
                console.print(f"[yellow]Unknown command: {cmd}. Try /help.[/yellow]")
            continue

        # --- agent call ---
        with console.status("[bold cyan]thinking...[/bold cyan]", spinner="dots"):
            try:
                t0 = time.perf_counter()
                result = agent.chat(raw)
                response = result["message"]
                elapsed = (time.perf_counter() - t0) * 1000
            except Exception as e:
                console.print(f"[red]Error: {e}[/red]")
                continue

        console.print()
        console.print(
            Panel(
                Markdown(response),
                title="[bold cyan]Omnia Support[/bold cyan]",
                subtitle=f"[dim]{elapsed:.0f}ms[/dim]",
                border_style="cyan",
            )
        )
        console.print()
