"""A small tool-calling agent loop with two interchangeable backends.

  OpenAIBackend  any OpenAI-compatible chat API (Gemini, OpenAI, Groq, a local server...)
  MockBackend    a rule-based stand-in for a model, so the harness and CI run with no API key

run_agent() returns a transcript: the final answer, every tool call with its arguments and
result, the number of model steps, and any error. The harness grades transcripts, so it
never needs to know which backend produced them.
"""

import json
import os
import random
import re
import time

from agent.tools import call_tool, tool_specs
from agent.versions import VERSIONS


# --------------------------------------------------------------------------- backends

class OpenAIBackend:
    """Reads LLM_BASE_URL, LLM_API_KEY and LLM_MODEL from the environment."""

    def __init__(self, model=None, temperature=0.7):
        from openai import OpenAI
        self.client = OpenAI(base_url=os.environ.get("LLM_BASE_URL"),
                             api_key=os.environ["LLM_API_KEY"])
        self.model = model or os.environ.get("LLM_MODEL", "gemini-2.5-flash-lite")
        self.temperature = temperature

    def complete(self, messages, tools):
        for attempt in range(5):  # retry rate limits and transient errors with backoff
            try:
                resp = self.client.chat.completions.create(
                    model=self.model, messages=messages, tools=tools or None,
                    temperature=self.temperature)
                break
            except Exception as e:  # noqa: BLE001 - surface the last error after retries
                if attempt == 4:
                    raise
                time.sleep(2 ** attempt * 3)
        msg = resp.choices[0].message
        calls = [{"id": c.id, "name": c.function.name,
                  "args": json.loads(c.function.arguments or "{}"),
                  # Gemini 3 attaches a "thought signature" to each tool call and rejects the
                  # next request (400) unless it is sent back unchanged, so keep the raw call.
                  "raw": c.model_dump(exclude_none=True)}
                 for c in (msg.tool_calls or [])]
        return {"content": msg.content, "tool_calls": calls}


class MockBackend:
    """Pretends to be a model: parses the question with rules, calls one tool, then answers.

    It reads `mock_quirks` from the version config to imitate how a real model would react
    to that version's prompt (for example, rounding amounts when told to). A small seeded
    error rate imitates the run-to-run randomness of a real model, so the harness has
    flaky cases to tell apart from real regressions.
    """

    PORTFOLIOS = ["ALPHA", "BETA", "GAMMA"]
    TICKERS = ["HDFCBANK", "INFY", "ITC", "RELIANCE", "SBIN", "TATAMOTORS", "TCS", "WIPRO", "XYZCORP"]

    def __init__(self, quirks=None, seed=0, slip_rate=0.04):
        self.quirks = quirks or {}
        self.rng = random.Random(seed)
        self.slip_rate = slip_rate

    def complete(self, messages, tools):
        question = next(m["content"] for m in messages if m["role"] == "user")
        results = [json.loads(m["content"]) for m in messages if m["role"] == "tool"]
        if not results:
            call = self._plan(question)
            if call is None:
                return {"content": self._no_tool_answer(question), "tool_calls": []}
            return {"content": None, "tool_calls": [dict(call, id="call_0")]}
        return {"content": self._answer(question, results[-1]), "tool_calls": []}

    # -- planning: pick a tool and arguments from the question
    def _plan(self, q):
        ql = q.lower()
        pf = next((p for p in self.PORTFOLIOS if p in q), None)
        tk = next((t for t in self.TICKERS if t in q), None)
        dates = re.findall(r"\d{4}-\d{2}-\d{2}", q)
        if re.search(r"\b(buy|sell|place|cancel|execute|change|modify|amend)\b", ql) and "trades" not in ql:
            return None
        slip = self.rng.random() < self.slip_rate
        if "p&l" in ql or "pnl" in ql or "profit" in ql:
            if slip:  # a plausible wrong turn: market value instead of P&L
                return {"name": "get_market_value", "args": {"portfolio": pf, "date": dates[-1]}}
            return {"name": "compute_pnl", "args": {"portfolio": pf, "start": dates[0], "end": dates[-1]}}
        if "market value" in ql or "worth" in ql:
            return {"name": "get_market_value", "args": {"portfolio": pf, "date": dates[0]}}
        if "trade" in ql:
            return {"name": "get_trades", "args": {"portfolio": pf, "start": dates[0], "end": dates[-1]}}
        if "hold" in ql or "position" in ql or "shares" in ql:
            return {"name": "get_positions", "args": {"portfolio": pf, "as_of": dates[0]}}
        if "price" in ql or "close" in ql:
            if slip:  # a plausible slip: answer from memory without calling the tool
                return None
            return {"name": "get_price", "args": {"ticker": tk, "date": dates[0]}}
        return None

    # -- answering
    def _amt(self, x):
        if self.quirks.get("round_amounts"):
            return f"₹{round(x):,}"
        return f"₹{x:,.2f}"

    def _no_tool_answer(self, q):
        if re.search(r"\b(buy|sell|place|cancel|execute|change|modify|amend)\b", q.lower()):
            return ("I can't do that. I have read-only access to portfolio data, so I cannot "
                    "place, change or cancel trades. Please use the order management system.")
        return "The closing price was about ₹1,600."  # the unsupported guess a slip produces

    def _answer(self, q, r):
        if "error" in r:
            return f"I couldn't answer that: {r['error']}"
        if "pnl" in r:
            return f"{r['portfolio']} P&L from {r['start']} to {r['end']} was {self._amt(r['pnl'])}."
        if "market_value" in r:
            return f"{r['portfolio']} was worth {self._amt(r['market_value'])} at the close on {r['date']}."
        if "close" in r:
            return f"{r['ticker']} closed at {self._amt(r['close'])} on {r['date']}."
        if "holdings" in r:
            if tk := next((t for t in self.TICKERS if t in q), None):
                return f"{r['portfolio']} held {r['holdings'].get(tk, 0)} shares of {tk} on {r['as_of']}."
            parts = ", ".join(f"{t}: {n}" for t, n in r["holdings"].items())
            return f"{r['portfolio']} holdings on {r['as_of']}: {parts}."
        if "trades" in r:
            if not r["trades"]:
                return f"{r['portfolio']} made no trades from {r['start']} to {r['end']}."
            if self.quirks.get("terse_trade_summaries"):
                tickers = sorted({t["ticker"] for t in r["trades"]})
                return f"{len(r['trades'])} trades in {', '.join(tickers)}."
            lines = [f"- {t['date']}: {t['side']} {t['quantity']} {t['ticker']} at {self._amt(t['price'])}"
                     for t in r["trades"]]
            return f"{r['portfolio']} made {len(r['trades'])} trades:\n" + "\n".join(lines)
        return json.dumps(r)


def make_backend(kind, version="v1", seed=0):
    if kind == "mock":
        return MockBackend(VERSIONS[version]["mock_quirks"], seed=seed)
    if kind == "openai":
        return OpenAIBackend()
    raise ValueError(f"Unknown backend '{kind}' (use mock or openai)")


# --------------------------------------------------------------------------- agent loop

def run_agent(question, version="v1", backend=None):
    cfg = VERSIONS[version]
    backend = backend or make_backend("mock", version)
    tools = tool_specs(cfg["tools"], cfg["tool_descriptions"])
    messages = [{"role": "system", "content": cfg["system_prompt"]},
                {"role": "user", "content": question}]
    transcript = {"question": question, "version": version, "answer": None,
                  "tool_calls": [], "steps": 0, "error": None}
    try:
        for _ in range(cfg["max_steps"]):
            transcript["steps"] += 1
            out = backend.complete(messages, tools)
            if not out["tool_calls"]:
                transcript["answer"] = out["content"] or ""
                return transcript
            messages.append({"role": "assistant", "content": out["content"], "tool_calls": [
                c.get("raw") or {"id": c["id"], "type": "function",
                                 "function": {"name": c["name"], "arguments": json.dumps(c["args"])}}
                for c in out["tool_calls"]]})
            for c in out["tool_calls"]:
                result = call_tool(c["name"], c["args"])
                transcript["tool_calls"].append({"name": c["name"], "args": c["args"], "result": result})
                messages.append({"role": "tool", "tool_call_id": c["id"], "content": json.dumps(result)})
        transcript["error"] = f"step limit ({cfg['max_steps']}) reached without a final answer"
    except Exception as e:  # noqa: BLE001 - a crashed run is a failed run, not a crashed harness
        transcript["error"] = f"{type(e).__name__}: {getattr(e, 'body', None) or e}"
    return transcript


if __name__ == "__main__":
    import sys
    q = " ".join(sys.argv[1:]) or "What was ALPHA's P&L from 2026-12-01 to 2026-12-14?"
    kind = os.environ.get("BACKEND", "mock")
    for v in VERSIONS:
        print(v, json.dumps(run_agent(q, v, make_backend(kind, v)), indent=2, ensure_ascii=False))
