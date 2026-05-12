# Omnia Retail — Customer Support Agent

Assignment 1 | SETU/IBM Building AI Systems 2026 | Student: 20120273

---

## What this is

A multi-turn customer support agent for Omnia Retail Ltd (fictional electronics e-commerce company).

Built on top of the Lab 5 and Lab 7 code patterns:
- **Lab 5 RAG pipeline** → ChromaDB vectorstore, chunking, retrieval
- **Lab 7 advanced retrieval** → BM25 + hybrid RRF fusion
- **Lab 2 prompting** → system prompt structure, context management
- **CLI/TUI lab** → Click entry point, Rich REPL, Textual split-pane TUI

## Architecture

```
User query
    │
    ▼
HybridRetriever
    ├─ BM25 keyword search      (good for order numbers, product names)
    └─ Vector similarity search  (good for semantic intent)
           │
           ▼
    Reciprocal Rank Fusion
           │
           ▼
    FallbackCheck
    ├─ Below relevance threshold → generic fallback response
    └─ Escalation keywords      → human escalation flag
           │
           ▼
    Dynamic Context Selection
    (filter docs below 50% of top RRF score)
           │
           ▼
    Prompt Assembly
    ├─ System prompt (role + constraints)
    ├─ Conversation memory (entity summary + recent turns)
    └─ Selected context chunks
           │
           ▼
    LLM generation (GPT-4o-mini or Ollama)
           │
           ▼
    Metrics capture → SessionMetrics
```

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.sample .env
# edit .env with your OpenAI key or Ollama config
```

Build the knowledge base (run once):

```bash
python data/seed_data.py        # generates data/policies.json and data/tickets.json
python -m cli build-kb          # embeds and indexes into .chroma/
```

## Usage

```bash
# Interactive REPL (default)
python -m cli

# One-shot query
python -m cli "What is your returns policy?"

# Full Textual TUI
python -m cli tui

# Or after pip install -e .
omnia
omnia "How do I return a laptop?"
omnia tui
```

### REPL slash commands

| Command | Effect |
|---------|--------|
| `/help` | Show available commands |
| `/memory` | Show extracted entities (order number, product) |
| `/metrics` | Show session performance metrics |
| `/export` | Dump metrics JSON |
| `/reset` | Start a new conversation |
| `/clear` | Clear screen |
| `/quit` | Exit |

## Deliverables

### 1A — Multi-turn Conversational RAG

- **Conversation memory** (`src/agent/memory.py`) — sliding window + entity extraction
- **Hybrid retrieval** (`src/retrieval/hybrid_retriever.py`) — BM25 + vector + RRF
- **Dynamic context selection** — top-k filtered by relative RRF score
- **Fallback handling** (`src/agent/fallback.py`) — threshold check + escalation triggers

### 1B — Edge Case Documentation

11 documented failure modes in `edge_cases.py`.  Run the report:

```bash
python edge_cases.py           # documentation only
python edge_cases.py --live    # exercises each case against the live agent
```

## Retrieval design justification

**Why BM25 + vector?**
Customers often reference exact order numbers (`ORD-48291`) and product model names
that semantic search can miss when the embedding space doesn't cleanly separate them.
BM25 catches these exact matches. Vector search handles paraphrased intent
("I want to send something back" → returns policy). RRF merges both without
requiring a tuned weighting parameter, which matters when you don't have
labelled query-document pairs to tune against.

**Why RRF over weighted sum?**
Weighted sum requires knowing how to normalise scores from two different
distributions (cosine similarity vs BM25 score). RRF only cares about rank
position, which is comparable across retrievers by definition.
