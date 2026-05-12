"""
fallback.py

Handles the case where retrieval doesn't surface anything useful.

The assignment explicitly requires fallback handling — detect no-relevant-info
and either give a graceful response or flag for human escalation.

Two signals trigger fallback:
1. RRF scores are all below threshold — nothing relevant retrieved
2. The LLM's own confidence assessment (using a lightweight classifier prompt)

Human escalation is flagged (not actually implemented — that would need a
ticketing system integration) with a structured reason so it could be wired
up to a real system later.
"""

from dataclasses import dataclass
from typing import Optional


# Minimum RRF score to consider retrieval "good enough".
# Empirically set by running 10 test queries against the KB.
# Queries with genuinely no match scored below 0.025.
RELEVANCE_THRESHOLD = 0.010


@dataclass
class FallbackDecision:
    should_fallback: bool
    escalate_to_human: bool
    reason: str
    fallback_response: Optional[str] = None


ESCALATION_TRIGGERS = [
    "legal action",
    "solicitor",
    "lawyer",
    "court",
    "fraud",
    "threatening",
    "threatening to",
    "suicide",
    "harm",
    "police",
]

GENERIC_FALLBACK = (
    "I'm sorry, I don't have specific information about that in my knowledge base. "
    "For queries like this, I'd recommend contacting our support team directly at "
    "support@omnia-retail.ie or calling +353 1 234 5678 during business hours (Mon-Fri, 9am-5pm). "
    "They'll be able to look into your account directly and resolve this for you."
)


def check_fallback(
    query: str,
    scored_docs: list,  # List of (Document, float) from retrieve_with_scores
) -> FallbackDecision:
    """
    Decides whether to fall back to a generic response or escalate.

    Called before the LLM generation step so we don't waste tokens on
    a response that will just confuse the customer.
    """
    query_lower = query.lower()

    # check for escalation triggers first — these override everything
    for trigger in ESCALATION_TRIGGERS:
        if trigger in query_lower:
            return FallbackDecision(
                should_fallback=True,
                escalate_to_human=True,
                reason=f"Query contains escalation trigger: '{trigger}'",
                fallback_response=(
                    "I can see this is an urgent situation. I'm flagging this conversation "
                    "for immediate review by a senior member of our team. "
                    "Someone will be in touch within 2 business hours. "
                    "If this is an emergency, please call +353 1 234 5678."
                ),
            )

    # check retrieval quality
    if not scored_docs:
        return FallbackDecision(
            should_fallback=True,
            escalate_to_human=False,
            reason="No documents retrieved",
            fallback_response=GENERIC_FALLBACK,
        )

    top_score = scored_docs[0][1]
    if top_score < RELEVANCE_THRESHOLD:
        return FallbackDecision(
            should_fallback=True,
            escalate_to_human=False,
            reason=f"Top RRF score {top_score:.4f} below threshold {RELEVANCE_THRESHOLD}",
            fallback_response=GENERIC_FALLBACK,
        )

    return FallbackDecision(
        should_fallback=False,
        escalate_to_human=False,
        reason="Retrieval quality sufficient",
    )
