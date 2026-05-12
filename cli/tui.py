"""
tui.py

Optional Textual full-screen TUI for Omnia.

Split pane: conversation log on the left, live pipeline trace on the right.
Same agent underneath — demonstrates clean separation between agent and UI.

Run via: omnia tui

Requires: pip install textual
"""

import time
import threading
from typing import Optional

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import (
    Footer,
    Header,
    Input,
    Label,
    RichLog,
    Static,
)
from textual.binding import Binding
from textual import work


PIPELINE_STEPS = [
    ("query_received",   "Query received"),
    ("bm25_retrieval",   "BM25 keyword search"),
    ("vector_retrieval", "Vector similarity search"),
    ("rrf_fusion",       "RRF score fusion"),
    ("fallback_check",   "Fallback / escalation check"),
    ("context_trim",     "Dynamic context selection"),
    ("llm_generation",   "LLM generation"),
    ("metrics_capture",  "Metrics capture"),
]


class PipelinePanel(Static):
    """Right-hand panel showing the retrieval pipeline state."""

    def __init__(self):
        super().__init__()
        self._step = -1

    def compose(self) -> ComposeResult:
        yield Label("[bold]Pipeline[/bold]\n", id="pipeline-title")
        for step_id, label in PIPELINE_STEPS:
            yield Label(f"  ○  {label}", id=f"step-{step_id}", classes="step-idle")

    def reset(self):
        self._step = -1
        for step_id, _ in PIPELINE_STEPS:
            lbl = self.query_one(f"#step-{step_id}", Label)
            lbl.update(f"  ○  {_label_for(step_id)}")
            lbl.remove_class("step-active", "step-done")
            lbl.add_class("step-idle")

    def advance(self, n: int):
        for i, (step_id, step_label) in enumerate(PIPELINE_STEPS):
            lbl = self.query_one(f"#step-{step_id}", Label)
            if i < n:
                lbl.update(f"  ✓  {step_label}")
                lbl.remove_class("step-idle", "step-active")
                lbl.add_class("step-done")
            elif i == n:
                lbl.update(f"  ●  {step_label}")
                lbl.remove_class("step-idle", "step-done")
                lbl.add_class("step-active")
            else:
                lbl.update(f"  ○  {step_label}")
                lbl.remove_class("step-active", "step-done")
                lbl.add_class("step-idle")


def _label_for(step_id: str) -> str:
    return next((label for sid, label in PIPELINE_STEPS if sid == step_id), step_id)


class MetricsBar(Static):
    """Bottom-right metrics display, updated after each query."""

    def update_metrics(self, summary: dict):
        if not summary or "message" in summary:
            return
        text = (
            f"[bold]Queries:[/bold] {summary['total_queries']}  "
            f"[bold]Avg latency:[/bold] {summary['avg_latency_ms']}ms  "
            f"[bold]Fallbacks:[/bold] {summary['fallback_rate_pct']}%  "
            f"[bold]Escalations:[/bold] {summary['escalation_rate_pct']}%"
        )
        self.update(text)


class OmniaTUI(App):
    """Full-screen Textual TUI for the Omnia support agent."""

    CSS = """
    Screen {
        background: #0d1117;
    }
    Header {
        background: #1a2233;
        color: #58a6ff;
    }
    #chat-panel {
        width: 2fr;
        border: solid #30363d;
        padding: 0 1;
    }
    #right-panel {
        width: 1fr;
        border: solid #30363d;
    }
    PipelinePanel {
        height: 1fr;
        padding: 1;
    }
    MetricsBar {
        height: 3;
        background: #161b22;
        padding: 1;
        color: #8b949e;
    }
    #input-bar {
        background: #161b22;
        border-top: solid #30363d;
        padding: 0 1;
    }
    Input {
        background: #0d1117;
        border: solid #30363d;
        color: #e6edf3;
    }
    .step-idle {
        color: #8b949e;
    }
    .step-active {
        color: #f0e68c;
        text-style: bold;
    }
    .step-done {
        color: #3fb950;
    }
    #pipeline-title {
        color: #58a6ff;
        margin-bottom: 1;
    }
    """

    BINDINGS = [
        Binding("ctrl+c", "quit", "Quit"),
        Binding("ctrl+r", "reset_session", "New session"),
    ]

    TITLE = "Omnia Retail — Customer Support Agent"

    def __init__(self, agent):
        super().__init__()
        self.agent = agent
        self._session_id: Optional[str] = None

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal():
            with Vertical(id="chat-panel"):
                yield RichLog(id="chat-log", highlight=True, markup=True, wrap=True)
                with Vertical(id="input-bar"):
                    yield Input(placeholder="Type your query and press Enter…", id="query-input")
            with Vertical(id="right-panel"):
                yield PipelinePanel()
                yield MetricsBar()
        yield Footer()

    def on_mount(self):
        self._session_id = self.agent.start_session()
        log = self.query_one("#chat-log", RichLog)
        log.write("[bold cyan]Omnia Retail Customer Support[/bold cyan]")
        log.write(f"[dim]Session: {self._session_id}  |  Ctrl+R to reset  |  Ctrl+C to quit[/dim]")
        log.write("")
        self.query_one("#query-input", Input).focus()

    def on_input_submitted(self, event: Input.Submitted):
        query = event.value.strip()
        if not query:
            return
        self.query_one("#query-input", Input).value = ""
        self._handle_query(query)

    @work(thread=True)
    def _handle_query(self, query: str):
        log = self.query_one("#chat-log", RichLog)
        pipeline = self.query_one(PipelinePanel)
        metrics_bar = self.query_one(MetricsBar)

        # show the query immediately
        self.call_from_thread(log.write, f"\n[bold white]You:[/bold white] {query}")
        self.call_from_thread(pipeline.reset)

        # simulate pipeline step advances — rough timing based on real latencies
        def advance(n):
            self.call_from_thread(pipeline.advance, n)
            time.sleep(0.12)

        advance(0)  # query received
        advance(1)  # bm25
        advance(2)  # vector
        advance(3)  # rrf
        advance(4)  # fallback check

        # actual agent call happens here
        # the remaining steps advance after we get the response
        try:
            response = self.agent.chat(query)["message"]["message"]
        except Exception as e:
            self.call_from_thread(log.write, f"[red]Error: {e}[/red]")
            return

        advance(5)  # context trim
        advance(6)  # llm generation
        advance(7)  # metrics

        # render response
        self.call_from_thread(
            log.write,
            f"\n[bold cyan]Omnia Support:[/bold cyan]\n{response}\n"
        )

        # update metrics bar
        summary = self.agent.get_metrics_summary()
        self.call_from_thread(metrics_bar.update_metrics, summary)

    def action_reset_session(self):
        self._session_id = self.agent.start_session()
        log = self.query_one("#chat-log", RichLog)
        log.clear()
        log.write("[bold green]Session reset.[/bold green]")
        log.write(f"[dim]New session: {self._session_id}[/dim]\n")

    def action_quit(self):
        self.exit()


def run(agent):
    """Called from Click entry point."""
    app = OmniaTUI(agent)
    app.run()
