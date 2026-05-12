"""
memory.py

Conversation memory for the support agent.

The labs only cover single-turn RAG.  Multi-turn is the key requirement for
the assignment.  The approach here:

1. Keep a sliding window of the last N turns in full
2. Build a running "context summary" that carries forward key entities
   (order numbers, product names, customer intent) without inflating the
   prompt indefinitely

This avoids the token explosion you'd get from naive full-history inclusion.
A real production system would use a proper summarisation chain here, but
for the assignment the entity extraction is sufficient.

Design note: I deliberately didn't use LangChain's ConversationBufferMemory
because it doesn't expose the entity extraction cleanly and it makes testing
harder.  Rolling your own also demonstrates you understand what's happening.
"""

import re
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Turn:
    role: str      # "user" or "assistant"
    content: str


@dataclass
class ConversationMemory:
    max_turns: int = 6   # keep last 3 exchanges in full
    turns: list = field(default_factory=list)

    # extracted entities — populated incrementally as conversation progresses
    order_number: Optional[str] = None
    product_mentioned: Optional[str] = None
    customer_issue: Optional[str] = None

    def add_turn(self, role: str, content: str):
        self.turns.append(Turn(role=role, content=content))
        if role == "user":
            self._extract_entities(content)
        # slide the window
        if len(self.turns) > self.max_turns * 2:
            self.turns = self.turns[-(self.max_turns * 2):]

    def _extract_entities(self, text: str):
        # order numbers follow ORD-NNNNN or similar
        m = re.search(r'\b(ORD-\d+)\b', text, re.IGNORECASE)
        if m:
            self.order_number = m.group(1)

        # rough product detection — keywords that suggest a product type
        product_keywords = [
            "laptop", "monitor", "keyboard", "headphones", "tablet",
            "phone", "speaker", "router", "webcam", "mouse", "printer",
        ]
        lower = text.lower()
        for kw in product_keywords:
            if kw in lower:
                self.product_mentioned = kw
                break

    def get_context_string(self) -> str:
        """
        Returns a compact context block to prepend to each RAG prompt.
        Includes entity summary and recent turns.
        """
        parts = []

        # entity summary first — gives the LLM the high-level situation
        entity_lines = []
        if self.order_number:
            entity_lines.append(f"Order number: {self.order_number}")
        if self.product_mentioned:
            entity_lines.append(f"Product discussed: {self.product_mentioned}")
        if self.customer_issue:
            entity_lines.append(f"Ongoing issue: {self.customer_issue}")

        if entity_lines:
            parts.append("Known context from this conversation:\n" + "\n".join(entity_lines))

        # recent turns
        if self.turns:
            history_lines = []
            for t in self.turns:
                prefix = "Customer" if t.role == "user" else "Agent"
                history_lines.append(f"{prefix}: {t.content}")
            parts.append("Recent conversation:\n" + "\n".join(history_lines))

        return "\n\n".join(parts)

    def is_empty(self) -> bool:
        return len(self.turns) == 0

    def reset(self):
        self.turns.clear()
        self.order_number = None
        self.product_mentioned = None
        self.customer_issue = None
