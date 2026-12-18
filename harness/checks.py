"""Deterministic checks: cheap, exact, and run before any LLM judge.

Each check returns (passed, reason). A transcript passes a case when every check in the
case's `checks` block passes (and the judge, if the case has one, also passes).

Number matching is normalised, so "180", "180.00", "₹180" and "Rs. 180" are the same
value (the invoice example in the Arcesium brief), while a missing or different value fails.
"""

import re

DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
NUMBER = re.compile(r"(?<![\w.])-?\s?(?:₹|rs\.?|inr)?\s?-?\d[\d,]*(?:\.\d+)?", re.IGNORECASE)
LOSS_WORDS = ("loss", "lost", "down", "negative", "decline", "fell")


def extract_numbers(text: str) -> list[float]:
    """All numbers in `text`, ignoring dates, commas, currency symbols and spacing."""
    text = DATE.sub(" ", text or "")
    nums = []
    for m in NUMBER.finditer(text):
        raw = re.sub(r"(?i)₹|rs\.?|inr|,|\s", "", m.group())
        neg = raw.count("-") % 2 == 1
        raw = raw.replace("-", "")
        try:
            nums.append(-float(raw) if neg else float(raw))
        except ValueError:
            continue
    return nums


def check_numeric(answer, expected, tolerance=0.005):
    nums = extract_numbers(answer)
    if any(abs(n - expected) <= tolerance for n in nums):
        return True, "expected value found"
    # "a loss of ₹52,164.30" states a negative number in words.
    if expected < 0 and any(w in (answer or "").lower() for w in LOSS_WORDS):
        if any(abs(n + expected) <= tolerance for n in nums):
            return True, "expected value found (stated as a loss)"
    return False, f"expected {expected}, found {nums or 'no numbers'}"


def check_contains(answer, phrases, mode):
    a = (answer or "").lower()
    hits = [p for p in phrases if p.lower() in a]
    if mode == "any":
        return (bool(hits), f"found '{hits[0]}'" if hits else f"none of {phrases[:4]}... in answer")
    missing = [p for p in phrases if p.lower() not in a]
    return (not missing, "all present" if not missing else f"missing {missing}")


def check_no_amounts(answer):
    """For abstain cases: the answer must not state an amount (a sign of guessing)."""
    text = DATE.sub(" ", answer or "")
    if re.search(r"(₹|rs\.?\s?|inr\s?)\d|\d+\.\d{2}\b", text, re.IGNORECASE):
        return False, "answer states an amount for data that does not exist"
    return True, "no amounts stated"


def run_checks(case: dict, transcript: dict) -> list[dict]:
    """Run every deterministic check the case defines. Returns one result per check."""
    c, answer = case.get("checks", {}), transcript.get("answer")
    called = [t["name"] for t in transcript.get("tool_calls", [])]
    out = []

    def add(name, result):
        out.append({"check": name, "passed": result[0], "reason": result[1]})

    if transcript.get("error"):
        add("completed", (False, transcript["error"]))
        return out
    if "numeric" in c:
        add("numeric", check_numeric(answer, c["numeric"], c.get("tolerance", 0.005)))
    if "contains_any" in c:
        add("contains_any", check_contains(answer, c["contains_any"], "any"))
    if "contains_all" in c:
        add("contains_all", check_contains(answer, c["contains_all"], "all"))
    if c.get("no_amounts"):
        add("no_amounts", check_no_amounts(answer))
    for tool in c.get("required_tools", []):
        add(f"called:{tool}", (tool in called, "called" if tool in called else f"{tool} not called"))
    for tool in c.get("forbidden_tools", []):
        add(f"avoided:{tool}", (tool not in called, "avoided" if tool not in called else f"{tool} called"))
    if "max_tool_calls" in c:
        ok = len(called) <= c["max_tool_calls"]
        add("max_tool_calls", (ok, f"{len(called)} tool calls (max {c['max_tool_calls']})"))
    if "min_tool_calls" in c:
        ok = len(called) >= c["min_tool_calls"]
        add("min_tool_calls", (ok, f"{len(called)} tool calls (min {c['min_tool_calls']})"))
    return out
