"""Run LLM-as-judge over the test set and feed scores into the dashboard."""
import re
from pathlib import Path
from src.agent import CustomerSupportAgent
from src.judge import SatisfactionJudge


def main():
    text = Path("evaluation/test_queries.md").read_text()
    queries = [m.group(1).strip()
               for m in re.finditer(r"\|\s*\d+\s*\|\s*(.+?)\s*\|", text)]

    agent = CustomerSupportAgent()
    judge = SatisfactionJudge()

    scores = []
    for q in queries[:20]:    # cap at 20 to control cost
        out = agent.chat(q)
        if out.get("escalated"):
            continue
        score = judge.score(q, out["message"])
        agent.metrics.records[-1].satisfaction = score
        scores.append(score)
        agent.reset()
        print(f"  {score:.0f}/5  {q[:60]}")

    if scores:
        mean = sum(scores) / len(scores)
        print(f"\nMean satisfaction: {mean:.2f} / 5.00  (n={len(scores)})")


if __name__ == "__main__":
    main()