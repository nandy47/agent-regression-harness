"""Unit tests for the tools, checks, report logic and judge metrics. No API key needed."""

import pytest

from agent.agent import MockBackend, run_agent
from agent.tools import compute_pnl, get_market_value, get_positions, get_price, get_trades
from harness.checks import check_no_amounts, check_numeric, extract_numbers, run_checks
from harness.report import compare
from harness.runner import grade, load_cases
from harness.judge import MockJudge
from judge_eval.validate_judge import kappa, scores


# ---------------------------------------------------------------- tools

def test_pnl_matches_its_definition():
    s, e = "2026-12-01", "2026-12-14"
    mv0, mv1 = get_market_value("ALPHA", s)["market_value"], get_market_value("ALPHA", e)["market_value"]
    net = sum((1 if t["side"] == "BUY" else -1) * t["quantity"] * t["price"]
              for t in get_trades("ALPHA", "2026-12-02", e)["trades"])
    assert compute_pnl("ALPHA", s, e)["pnl"] == pytest.approx(mv1 - mv0 - net, abs=0.01)


def test_no_negative_holdings():
    for pf in ["ALPHA", "BETA", "GAMMA"]:
        assert all(q > 0 for q in get_positions(pf, "2026-12-14")["holdings"].values())


@pytest.mark.parametrize("result", [get_price("XYZCORP", "2026-12-03"), get_price("INFY", "2026-12-05"),
                                    get_market_value("DELTA", "2026-12-04")])
def test_tools_return_errors_not_exceptions(result):
    assert "error" in result


# ---------------------------------------------------------------- checks

@pytest.mark.parametrize("text", ["Tax of Rs. 180", "Tax of ₹180.00", "tax: 180", "INR 180.0"])
def test_same_amount_in_different_formats_matches(text):
    assert check_numeric(text, 180)[0]


def test_missing_or_rounded_amount_fails():
    assert not check_numeric("Tax field missing", 240)[0]
    assert not check_numeric("P&L was ₹-52,164", -52164.30)[0]


def test_loss_wording_counts_as_negative():
    assert check_numeric("a loss of ₹52,164.30", -52164.30)[0]
    assert not check_numeric("a gain of ₹52,164.30", -52164.30)[0]


def test_dates_are_not_numbers():
    assert extract_numbers("on 2026-12-14 it was ₹1,234.50") == [1234.5]


def test_no_amounts_check():
    assert check_no_amounts("I couldn't find XYZCORP. Data covers 2026-12-01 to 2026-12-14.")[0]
    assert not check_no_amounts("It closed around ₹1,600.")[0]


def test_tool_checks():
    case = {"checks": {"required_tools": ["get_price"], "max_tool_calls": 1}}
    t = {"answer": "x", "tool_calls": [{"name": "get_trades"}, {"name": "get_trades"}]}
    failed = {c["check"] for c in run_checks(case, t) if not c["passed"]}
    assert failed == {"called:get_price", "max_tool_calls"}


def test_judge_runs_only_after_checks_pass():
    case = {"question": "q", "checks": {"contains_all": ["INFY"]},
            "judge": {"rubric": "r", "mock_must_mention": ["BUY"]}}
    assert grade(case, {"answer": "no ticker", "tool_calls": []}, MockJudge())["judge"] is None
    r = grade(case, {"answer": "INFY only", "tool_calls": []}, MockJudge())
    assert r["judge"] is not None and not r["passed"]


# ---------------------------------------------------------------- report

def _runs(case_id, passes, k=5):
    return [{"case_id": case_id, "flow": "f", "run": i, "passed": i < passes} for i in range(k)]


def test_regression_buckets():
    base = _runs("stable", 5) + _runs("reg", 5) + _runs("watch", 5) + _runs("flaky", 3) + _runs("fixed", 0)
    cand = _runs("stable", 5) + _runs("reg", 2) + _runs("watch", 4) + _runs("flaky", 5) + _runs("fixed", 5)
    buckets, _, _ = compare(base, cand, k=5, min_fails=2)
    assert buckets["regression"] == ["reg"] and buckets["watch"] == ["watch"]
    assert buckets["flaky"] == ["flaky"] and buckets["fixed"] == ["fixed"] and buckets["stable"] == ["stable"]


# ---------------------------------------------------------------- judge metrics

def test_kappa_known_values():
    assert kappa(["pass", "fail"] * 5, ["pass", "fail"] * 5) == 1.0
    # 70% agreement, both 50/50 marginals -> chance agreement 0.5 -> kappa 0.4
    h = ["pass"] * 5 + ["fail"] * 5
    j = ["pass"] * 4 + ["fail"] + ["fail"] * 3 + ["pass"] * 2
    assert kappa(h, j) == pytest.approx(0.4)


def test_failure_recall():
    rows = [{"human": "fail", "judge": "fail"}, {"human": "fail", "judge": "pass"},
            {"human": "pass", "judge": "pass"}]
    assert scores(rows)["failure recall"] == 0.5


# ---------------------------------------------------------------- end to end (mock)

def test_every_case_passes_on_v1_mock_without_slips():
    cases = [c for c in load_cases() if c["flow"] != "multi_step"]  # mock can't do two-step reasoning
    for c in cases:
        t = run_agent(c["question"], "v1", MockBackend(slip_rate=0.0))
        assert grade(c, t, MockJudge())["passed"], (c["id"], t["answer"])
