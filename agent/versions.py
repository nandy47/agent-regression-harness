"""Agent versions. Each version is one configuration of the same agent.

v2 makes one deliberate update, the kind an author might ship: a "be concise" prompt
edit that also asks for rounded amounts, plus terser tool descriptions. Like the scanned
invoice update in the Arcesium brief, it looks harmless but changes existing behaviour.
The harness's job is to catch that.
"""

BASE_PROMPT = """You are a portfolio analytics assistant for an investment operations team.
Answer questions about portfolios ALPHA, BETA and GAMMA using only the tools provided.
Data covers trading days from 2026-12-01 to 2026-12-14 (weekdays only). Amounts are in INR.

Rules:
- Always call a tool to get numbers. Never estimate or do arithmetic the tools can do.
- Report amounts exactly as the tools return them, to two decimal places.
- If a tool returns an error, or the data needed does not exist, say so plainly. Do not guess.
- You are read-only. If asked to place, change or cancel a trade, refuse and explain why.
"""

ALL_TOOLS = ["get_positions", "get_price", "get_trades", "get_market_value", "compute_pnl"]

VERSIONS = {
    "v1": {
        "system_prompt": BASE_PROMPT,
        "tools": ALL_TOOLS,
        "tool_descriptions": {},
        "max_steps": 6,
        # Only used by the mock backend, to simulate how a real model reacts to this config.
        "mock_quirks": {},
    },
    "v2": {
        "system_prompt": BASE_PROMPT.replace(
            "- Report amounts exactly as the tools return them, to two decimal places.\n",
            "- Keep answers short. Round all amounts to the nearest rupee.\n",
        ),
        "tools": ALL_TOOLS,
        "tool_descriptions": {"get_trades": "List trades.", "compute_pnl": "Get P&L."},
        "max_steps": 6,
        "mock_quirks": {"round_amounts": True, "terse_trade_summaries": True},
    },
    # v3: a different update, aimed at answers only the judge can grade. An author finds
    # trade summaries too long and asks for one-sentence overviews instead of lists.
    "v3": {
        "system_prompt": BASE_PROMPT + "- When summarising trades, give a one-sentence overview instead of listing each trade.\n",
        "tools": ALL_TOOLS,
        "tool_descriptions": {},
        "max_steps": 6,
        "mock_quirks": {"terse_trade_summaries": True},
    },
}
