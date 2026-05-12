"""
tracker.py

Business metrics for Deliverable 1B (Business Metrics Dashboard).

Tracks:
- First response time (latency per query)
- Escalation rate (% queries flagged for human)
- Fallback rate (% queries where retrieval didn't help)
- Satisfaction proxy (LLM-as-judge, 1-5 scale)
- Session length (turns per conversation)

All data is kept in memory for the session and can be exported as JSON.
In a real system you'd write to Postgres or push to a metrics aggregator.

The LLM-as-judge pattern is from the lecture on evaluation — the model
scores its own response on helpfulness and accuracy given the retrieved context.
"""

import json
import time
from dataclasses import dataclass, field, asdict
from typing import List, Optional


@dataclass
class QueryMetric:
    query: str
    latency_ms: float
    retrieved_doc_count: int
    top_rrf_score: float
    fallback_triggered: bool
    escalation_triggered: bool
    llm_judge_score: Optional[float]   # 1-5 or None if judge wasn't run
    turn_number: int
    timestamp: float = field(default_factory=time.time)


@dataclass
class SessionMetrics:
    session_id: str
    queries: List[QueryMetric] = field(default_factory=list)
    start_time: float = field(default_factory=time.time)

    def add(self, metric: QueryMetric):
        self.queries.append(metric)

    def summary(self) -> dict:
        if not self.queries:
            return {"message": "No queries recorded yet"}

        latencies = [q.latency_ms for q in self.queries]
        scores = [q.llm_judge_score for q in self.queries if q.llm_judge_score is not None]

        return {
            "total_queries": len(self.queries),
            "avg_latency_ms": round(sum(latencies) / len(latencies), 1),
            "p95_latency_ms": round(sorted(latencies)[int(len(latencies) * 0.95)], 1),
            "fallback_rate_pct": round(
                sum(1 for q in self.queries if q.fallback_triggered) / len(self.queries) * 100, 1
            ),
            "escalation_rate_pct": round(
                sum(1 for q in self.queries if q.escalation_triggered) / len(self.queries) * 100, 1
            ),
            "avg_satisfaction_proxy": round(sum(scores) / len(scores), 2) if scores else None,
            "avg_docs_retrieved": round(
                sum(q.retrieved_doc_count for q in self.queries) / len(self.queries), 1
            ),
            "session_duration_s": round(time.time() - self.start_time, 1),
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(
            {"session_id": self.session_id, "queries": [asdict(q) for q in self.queries]},
            indent=indent,
        )


def run_llm_judge(query: str, response: str, context: str, llm) -> Optional[float]:
    """
    LLM-as-judge: score the response on helpfulness + accuracy (1-5).
    Returns None if the judge call fails — don't let evaluation errors
    break the main conversation flow.
    """
    judge_prompt = f"""You are an evaluator for a customer support system.

Customer query: {query}

Retrieved context used:
{context[:800]}

Agent response:
{response}

Score the response on a scale of 1-5:
1 = Unhelpful or incorrect
3 = Partially helpful
5 = Fully helpful and accurate

Reply with ONLY a single number (1, 2, 3, 4, or 5). No explanation."""

    try:
        result = llm.invoke(judge_prompt)
        score_text = result.content.strip()
        score = float(score_text[0])  # take the first character
        if 1.0 <= score <= 5.0:
            return score
    except Exception:
        pass
    return None
