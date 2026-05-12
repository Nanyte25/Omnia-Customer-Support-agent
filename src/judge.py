from typing import Optional

class SatisfactionJudge:
    def __init__(self):
        from src.config.llm_config import get_llm
        self.llm = get_llm(temperature=0.0)

    def score(self, query: str, response: str) -> Optional[float]:
        prompt = f"""You are evaluating a customer support response.
Customer query: {query}
Agent response: {response}
Score 1-5 on helpfulness and accuracy.
Reply with ONLY a single digit (1-5). No explanation."""
        try:
            result = self.llm.invoke(prompt)
            score = float(result.content.strip()[0])
            if 1.0 <= score <= 5.0:
                return score
        except Exception:
            pass
        return None
