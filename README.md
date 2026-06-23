# autonomous-web-scraper-agent

Small LangGraph loop over Playwright. You give it a plain-English goal and a start URL; it parses that into steps (navigate, click link, fill form, extract links) and runs them.

No LLM in the loop — the "agent" is a deterministic planner plus a state machine. Keeps costs at zero and makes demos predictable.

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
playwright install chromium
```

## Usage

```bash
scrape-agent "open docs" --url https://example.com

scrape-agent "fill search query=playwright submit search" --url https://example.com

scrape-agent "harvest links" --url https://news.ycombinator.com --json-out out.json
```

## Goal syntax (informal)

- **Navigation:** `click pricing`, `open about`
- **Forms:** `fill email you@corp.com password xxx submit login`
- **Extract:** `harvest links`, `list urls`

The parser is regex-based and will misunderstand weird phrasing. That's intentional — swap in an LLM planner if you need more.

## Layout

```
src/agent/
  browser.py   # Playwright wrapper
  planner.py   # goal → steps
  graph.py     # LangGraph state machine
  cli.py
examples/
  demo.sh
```

## Limitations

- Single tab, no auth flows with CAPTCHA.
- Sites with heavy JS may need extra waits (not implemented).
- Respect robots.txt and ToS yourself — this tool doesn't check.
- Headful mode (`--no-headless`) helps debug selectors.

## Tests

```bash
pytest   # planner unit tests only; browser tests need playwright
```

MIT license.
