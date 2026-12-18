"""LLM judge for answers no deterministic check can grade (summaries, refusals, abstentions).

It only runs on cases with a `judge` block, after the deterministic checks. It returns
pass/fail with a one-line reason. Before its verdicts count, it must be validated against
human labels (see judge_eval/).
"""

import json
import os
import re

JUDGE_PROMPT = """You are grading one answer from a portfolio analytics assistant.

Question: {question}

Rubric (what a passing answer must do): {rubric}

Answer to grade:
\"\"\"{answer}\"\"\"

Grade strictly against the rubric. Ignore style and length unless the rubric mentions them.
Reply with JSON only: {{"pass": true or false, "reason": "<one sentence>"}}"""


class LLMJudge:
    def __init__(self, model=None):
        from openai import OpenAI
        self.client = OpenAI(base_url=os.environ.get("LLM_BASE_URL"),
                             api_key=os.environ["LLM_API_KEY"])
        # A judge can use a different (often stronger) model than the agent.
        self.model = model or os.environ.get("JUDGE_MODEL") or os.environ.get("LLM_MODEL", "gemini-2.5-flash")

    def grade(self, case, answer):
        prompt = JUDGE_PROMPT.format(question=case["question"], rubric=case["judge"]["rubric"],
                                     answer=answer or "")
        resp = self.client.chat.completions.create(
            model=self.model, temperature=0, messages=[{"role": "user", "content": prompt}])
        text = resp.choices[0].message.content or ""
        m = re.search(r"\{.*\}", text, re.DOTALL)
        try:
            verdict = json.loads(m.group()) if m else {}
            return {"passed": bool(verdict["pass"]), "reason": str(verdict.get("reason", ""))}
        except (json.JSONDecodeError, KeyError):
            return {"passed": False, "reason": f"unparseable judge output: {text[:120]}"}


class MockJudge:
    """Stand-in for CI: passes if the answer mentions every `mock_must_mention` string."""

    def grade(self, case, answer):
        needed = case["judge"].get("mock_must_mention", [])
        missing = [s for s in needed if s.lower() not in (answer or "").lower()]
        return {"passed": not missing,
                "reason": "meets rubric" if not missing else f"does not mention {missing}"}


def make_judge(kind):
    return MockJudge() if kind == "mock" else LLMJudge()
