# Real-time test failure analysis with LLM/AI

A sample pytest + Selenium framework that analyzes failed UI tests **during the run** and attaches results to the HTML report—no separate post-run step.

## Main idea

Pytest exposes hooks that run while each test executes. When a test fails, we capture everything useful about that moment and pass it to an LLM before moving on to the next test.

The entry point is `pytest_runtest_makereport` in `failure_analysis/hooks.py`:

```python
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()

    if report.when == "call" and report.failed:
        # capture context, optional AI analysis, attach to HTML report
```

`call.when == "call"` means we only react to the test body failing—not setup/teardown noise. At that point pytest already gives you rich context without extra instrumentation.

## What pytest provides on failure

| Context | Source | Used for |
|---------|--------|----------|
| Test source code | `inspect.getsource(item.obj)` | What the test was trying to do |
| Failure text / traceback | `report.longreprtext` | Stack trace and assertion message |
| Exception info | `call.excinfo` | Exception type, message, location |
| Browser screenshot | `driver.get_screenshot_as_base64()` | Whether elements are visible on screen |
| Screenshot file | `screenshots/FAILED_<test>.png` | Local artifact + HTML report step |

That is enough for many failures (wrong assertion, bad locator in traceback, obvious UI state). When it is not, the agent escalates to read the project codebase via MCP.

## Advantages

- **Drop-in for pytest** — Register plugins in `conftest.py` and enable with `--ai-failure-analysis=Y`. Existing tests, fixtures, and reports keep working; AI runs only on failure and only when you opt in.
- **No post-run pipeline** — Analysis happens inside `pytest_runtest_makereport`, so results land in the same HTML report as steps and screenshots. Reviewers do not need a separate log scrape or CI job.
- **Faster triage** — The agent gets traceback, source, exception, and a screenshot in one pass. UI failures (missing vs hidden elements) are easier to judge than reading a stack trace alone.
- **Broader than UI** — The hook is test-type agnostic. This repo uses Selenium; the same pattern applies to API tests (request/response in context) or BDD (scenario text + step definitions) once you capture the right artifacts in `failure_analysis/context.py`.
- **Extensible context** — Filesystem MCP is one connector; Jira, CI, or RAG can follow the same escalation model (see [Further improvements](#further-improvements)).

## How analysis works

Analysis is **opt-in** via `--ai-failure-analysis=Y` (default `N`). When enabled:

1. **Triage** — An agent receives test code, traceback, exception info, and the failure screenshot. For element-not-found or timeout errors it checks whether the target appears visible in the screenshot (including hidden/off-screen cases). If the root cause is clear, it returns a short analysis. Otherwise it ends with `NEED_MORE_CONTEXT`.

2. **Codebase exploration** (only if triage escalates) — A second agent uses the [official filesystem MCP server](https://www.npmjs.com/package/@modelcontextprotocol/server-filesystem) to read POM files, locators, `lib/`, `conftest.py`, and related code. Tools are read-only.

Results are appended to the pytest-html report under **AI Failure Analysis**.

Even with AI disabled, failures still get a **Screenshot on Failure** step in the collapsible test-steps section (see `reporting/`).

## Further improvements

This sample keeps context small on purpose. In production you would typically add more sources before or after triage:

**External context via MCP** — Today the analyzer gets test code, traceback, exception info, screenshot, and (on escalation) the repo via filesystem MCP. Additional MCP servers can supply, for example:

- **Jira** — linked ticket, acceptance criteria, recent comments, known defects
- **CI / Git** — last green build, diff on the failing branch, flaky-test history
- **Test management** — case ID, steps, expected vs actual from the test catalog

Each server exposes tools the agent calls when triage returns `NEED_MORE_CONTEXT`, using the same escalation pattern as codebase exploration.

**Business knowledge via RAG** — Code and stack traces rarely explain *why* a flow should behave a certain way. Many teams add a RAG chatbot over Confluence, internal docs, or API specs. The failure agent queries it with the test name, feature area, or error message to answer product questions (“Is this field optional after login?”) that neither the DOM nor the POM will show.

**Suggested production flow**

1. Triage — code, traceback, screenshot (as in this repo)
2. MCP — Jira, codebase, and other connectors in parallel or sequence
3. RAG — domain context when the failure looks like a spec or UX mismatch

That combination cuts down false “automation bug” calls when the app or requirements changed.

## Project layout

```
demo_ui/
├── conftest.py              # Browser session, CLI options, plugin registration
├── failure_analysis/        # Failure hooks, context capture, AI orchestration
├── reporting/               # HTML report steps, CSS/JS, screenshots
├── ai_agents/               # AnalyzerAgent + filesystem MCP wiring
├── lib/                     # SeleniumActions, browser manager
├── POM/                     # Page objects and locators
└── testcases/               # pytest tests
```

Plugins are loaded from `conftest.py`:

```python
pytest_plugins = [
    "failure_analysis.hooks",
    "reporting.hooks",
    "reporting.steps",
]
```

## Prerequisites

- Python 3.12+
- Selenium Grid or local hub (see `docker-compose.yml`)
- For AI analysis: `DEEPSEEK_API_KEY`, Node.js/`npx` (filesystem MCP on escalation)

```bash
pip install -r requirements.txt
export DEEPSEEK_API_KEY=your_key
```

## Run tests

```bash
# Standard run (screenshots + steps, no AI)
pytest testcases/ --html=output/report.html --self-contained-html

# With AI failure analysis
pytest testcases/ --ai-failure-analysis=Y --html=output/report.html --self-contained-html
```

## Configuration

| Option | Default | Description |
|--------|---------|-------------|
| `--base-url` | Sauce Demo login URL | Application under test |
| `--selenium-hub-url` | `http://127.0.0.1:4444/wd/hub` | Selenium Grid hub |
| `--test-browser` | `chrome` | `chrome` or `firefox` |
| `--ai-failure-analysis` | `N` | `Y` or `N` — run AI on failure |

Environment variables:

| Variable | Description |
|----------|-------------|
| `DEEPSEEK_API_KEY` | Required when `--ai-failure-analysis=Y` |
| `DEEPSEEK_MODEL` | Optional, default `deepseek-chat` |
| `CODEBASE_ROOT` | Root path for filesystem MCP, default project root |

## Extending the sample

- Add steps in tests with the `test_step` fixture or via `SeleniumActions` (auto-tracked in the HTML report).
- Adjust triage/codebase prompts in `ai_agents/AnalyzerAgent.py`.
- Point MCP at another directory with `CODEBASE_ROOT` if tests run from a monorepo subfolder.


## Disclaimer
- Most of the code is generated using AI coding tool.
- This is not real application, but similar idea is tested private application with large test suite. 
- Deepseek LLM is used for demo purpose but can be changed to OpenAI, Claude or any other provider
