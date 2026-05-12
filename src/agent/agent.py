"""
agent.py

CustomerSupportAgent — multi-turn RAG-backed support agent.

chat() returns a dict {"message", "escalated", "fallback"} so that
judge_run.py, the REPL, and the TUI all share the same interface.
"""

import time
import uuid
from dataclasses import dataclass, field
from typing import List, Optional

from langchain_core.messages import HumanMessage, SystemMessage

from ..retrieval.hybrid_retriever import HybridRetriever
from .memory import ConversationMemory
from .fallback import check_fallback
from ..metrics.tracker import run_llm_judge


SYSTEM_PROMPT = """You are a customer support agent for Omnia Retail Ltd, an Irish \
e-commerce company selling consumer electronics.

Your job is to help customers with questions about orders, returns, shipping, warranties, \
payments, and account issues. You should:
- Be polite and empathetic — support conversations are often frustrating for the customer
- Answer based on the company policies and past resolution examples provided below
- If the information is not in the provided context, say so clearly and give contact details
- Do not invent policies or make promises the company has not made
- Keep responses concise — customers do not want to read an essay

If a customer mentions an order number, confirm it back to them. If they mention a product, \
reference it specifically in your answer.
"""


@dataclass
class MetricRecord:
    """Single query record. satisfaction is set externally by judge_run.py."""
    query: str
    latency_ms: float
    retrieved_doc_count: int
    top_rrf_score: float
    fallback_triggered: bool
    escalation_triggered: bool
    satisfaction: Optional[float] = None
    turn_number: int = 0
    timestamp: float = field(default_factory=time.time)


class MetricsStore:
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.records: List[MetricRecord] = []
        self.start_time = time.time()

    def add(self, record: MetricRecord):
        self.records.append(record)

    def summary(self) -> dict:
        if not self.records:
            return {"message": "No queries recorded yet"}
        latencies = [r.latency_ms for r in self.records]
        scores = [r.satisfaction for r in self.records if r.satisfaction is not None]
        n = len(self.records)
        return {
            "total_queries":       n,
            "avg_latency_ms":      round(sum(latencies) / n, 1),
            "p95_latency_ms":      round(sorted(latencies)[int(n * 0.95)], 1),
            "fallback_rate_pct":   round(sum(1 for r in self.records if r.fallback_triggered) / n * 100, 1),
            "escalation_rate_pct": round(sum(1 for r in self.records if r.escalation_triggered) / n * 100, 1),
            "avg_satisfaction":    round(sum(scores) / len(scores), 2) if scores else None,
            "avg_docs_retrieved":  round(sum(r.retrieved_doc_count for r in self.records) / n, 1),
            "session_duration_s":  round(time.time() - self.start_time, 1),
        }


class CustomerSupportAgent:
    def __init__(self, k_retrieve: int = 4, enable_judge: bool = False):
        from ..config.llm_config import get_llm, get_embeddings
        self.llm = get_llm(temperature=0.2)
        self.judge_llm = get_llm(temperature=0.0) if enable_judge else None
        self.retriever = HybridRetriever(get_embeddings(), k_dense=k_retrieve, k_sparse=k_retrieve)
        self.memory = ConversationMemory()
        self.enable_judge = enable_judge
        self.turn_count = 0
        self._session_id = str(uuid.uuid4())[:8]
        self.metrics = MetricsStore(self._session_id)

    def start_session(self, session_id: Optional[str] = None) -> str:
        self._session_id = session_id or str(uuid.uuid4())[:8]
        self.memory.reset()
        self.turn_count = 0
        self.metrics = MetricsStore(self._session_id)
        return self._session_id

    def reset(self):
        """Reset conversation memory between queries. Metrics records are preserved."""
        self.memory.reset()
        self.turn_count = 0

    def chat(self, user_message: str) -> dict:
        """
        Returns:
            {"message": str, "escalated": bool, "fallback": bool}
        """
        t_start = time.perf_counter()
        self.turn_count += 1

        scored_docs = self.retriever.retrieve_with_scores(user_message, top_k=4)
        fallback = check_fallback(user_message, scored_docs)

        if fallback.should_fallback:
            response_text = fallback.fallback_response
            self._record(user_message, (time.perf_counter() - t_start) * 1000,
                         scored_docs, fallback, "", "")
            self.memory.add_turn("user", user_message)
            self.memory.add_turn("assistant", response_text)
            return {"message": response_text, "escalated": fallback.escalate_to_human, "fallback": True}

        top_score = scored_docs[0][1] if scored_docs else 0
        selected = [doc for doc, score in scored_docs if score >= top_score * 0.5]
        context_block = self._format_context(selected)

        parts = []
        ctx = self.memory.get_context_string()
        if ctx:
            parts.append(ctx)
        parts.append(f"Relevant knowledge base entries:\n{context_block}")
        parts.append(f"Customer: {user_message}")
        parts.append("Agent:")

        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content="\n\n".join(parts)),
        ]
        response = self.llm.invoke(messages)
        response_text = response.content.strip()

        latency_ms = (time.perf_counter() - t_start) * 1000
        self._record(user_message, latency_ms, scored_docs, fallback, response_text, context_block)
        self.memory.add_turn("user", user_message)
        self.memory.add_turn("assistant", response_text)

        return {"message": response_text, "escalated": False, "fallback": False}

    def _format_context(self, docs) -> str:
        parts = []
        for i, doc in enumerate(docs, 1):
            cat = doc.metadata.get("category", "general")
            doc_type = doc.metadata.get("type", "kb")
            parts.append(f"[{i}] ({doc_type}/{cat})\n{doc.page_content}")
        return "\n\n".join(parts)

    def _record(self, query, latency_ms, scored_docs, fallback, response, context):
        judge_score = None
        if self.enable_judge and self.judge_llm and response and context:
            judge_score = run_llm_judge(query, response, context, self.judge_llm)
        top_score = scored_docs[0][1] if scored_docs else 0.0
        self.metrics.add(MetricRecord(
            query=query,
            latency_ms=round(latency_ms, 1),
            retrieved_doc_count=len(scored_docs),
            top_rrf_score=round(top_score, 5),
            fallback_triggered=fallback.should_fallback,
            escalation_triggered=fallback.escalate_to_human,
            turn_number=self.turn_count,
        ))

    def get_metrics_summary(self) -> dict:
        return self.metrics.summary()

    def export_metrics(self) -> str:
        import json
        from dataclasses import asdict
        return json.dumps(
            {"session_id": self._session_id,
             "records": [asdict(r) for r in self.metrics.records]},
            indent=2,
        )
