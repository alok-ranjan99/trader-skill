# Intraday desk (paper-trading, Phase 0-1)
Adds to the trader-skill fork: data, features, fee model, LLM analysis, guardrails, paper log, scoring and a static dashboard. US stocks, long only, $1,000 fixed capital, 1% risk per trade, max 3 trades, same-day exit.
Not financial advice. Paper trade for 8+ weeks before real money.

## Setup (10 minutes)
1. Get a free key at aistudio.google.com -> Get API key. In the repo: Settings -> Secrets and variables -> Actions -> new secret `GEMINI_API_KEY`.
2. Optional variable `GEMINI_MODEL` (default `gemini-4-hydrogen`). To use Claude: secret `ANTHROPIC_API_KEY`, variables `LLM_PROVIDER=anthropic`, optional `ANTHROPIC_MODEL=claude-opus-5-5`.
3. Actions tab -> intraday -> Run workflow (session: premarket) to test. Dashboard is `docs/index.html`; point Vercel (framework: Other, output dir `docs`) at the repo, or enable GitHub Pages from /docs.
Local: `python -m intraday.run premarket && python -m intraday.dashboard`; tests: `python tests/test_core.py`. Without a key it runs in data-only mode.
Schedule: pre-market about 6:30 PM IST; open run 9:35 ET (8:05 PM IST in US winter, 7:05 PM IST in summer); scoring after close.
The model only proposes. `validate.py` rejects bad level order, stops wider than 1.5 ATR, weak reward/risk and recomputes size and net-of-fee P&L itself.
Fee model in config.json is an estimate of INDmoney Plan B: check against your account.
