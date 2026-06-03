import os
from dataclasses import dataclass

from openai import AsyncOpenAI
from agents import (
    Agent,
    Runner,
    set_default_openai_client,
    set_default_openai_api,
    set_tracing_disabled,
)

from ai_agents.mcp_filesystem import create_filesystem_mcp_server, get_codebase_root

ESCALATION_MARKER = "NEED_MORE_CONTEXT"

PROMPT_TRIAGE_AGENT = """
You are an experienced Selenium, Python, and pytest developer working on the automation project.

You receive:
- test source code
- failure traceback text
- exception info
- a failure screenshot when one is available

Analyze why the test failed.

When the failure involves element not found, timeout, or visibility errors, inspect the screenshot:
- State whether the target element appears visible on screen.
- An element may exist in the DOM but be hidden, covered, or off-screen — note that if the screenshot supports it.
- If no screenshot was provided, rely on the traceback and exception info only.

If you can identify the root cause with reasonable confidence, give your full analysis.
If you CANNOT determine the root cause, give your best partial analysis and end your response with a line
containing exactly: NEED_MORE_CONTEXT

Provide analysis in text format and a few sentences.
"""

PROMPT_CODEBASE_AGENT = """
You are an experienced Selenium, Python, and pytest developer working on the automation project.

Triage could not determine the root cause from test source, traceback, exception info, and screenshot.
You have read-only access to the project codebase via filesystem tools.

Explore relevant files (POM, lib, conftest, reporting, failure_analysis, and imports referenced by the test).
Read only what you need. Summarize code paths, locators, fixtures, or configuration that explain the failure.
State whether it is a real failure or a flaky test, and suggest concrete fixes.
"""


@dataclass
class AnalysisResult:
    """Wrapper so pytest hooks can read .final_output after multi-phase agent runs."""

    final_output: str
    escalated: bool = False


class AnalyzerAgent:
    def __init__(self):
        self.model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
        deepseek_client = AsyncOpenAI(
            api_key=os.getenv("DEEPSEEK_API_KEY"),
            base_url="https://api.deepseek.com/v1",
        )
        set_default_openai_client(deepseek_client, use_for_tracing=False)
        set_default_openai_api("chat_completions")
        set_tracing_disabled(disabled=True)

        self.triage_agent = Agent(
            name="Failure Triage Agent",
            instructions=PROMPT_TRIAGE_AGENT,
            model=self.model,
        )

    async def analyze_failure(
        self,
        test_code,
        failure_text,
        exception_info,
        screenshot=None,
        page_html=None,
    ):
        triage_result = await self._run_triage(
            test_code=test_code,
            failure_text=failure_text,
            exception_info=exception_info,
            screenshot=screenshot,
        )
        triage_output = triage_result.final_output or ""

        if not _needs_more_context(triage_output):
            return triage_result

        codebase_output = await self._run_codebase_exploration(
            test_code=test_code,
            failure_text=failure_text,
            exception_info=exception_info,
            triage_output=triage_output,
        )

        sections = [f"## Triage\n{triage_output.strip()}"]
        if codebase_output.strip():
            sections.append(
                f"## Codebase exploration (filesystem MCP)\n{codebase_output.strip()}"
            )

        return AnalysisResult(
            final_output="\n\n".join(sections),
            escalated=True,
        )

    async def _run_triage(
        self,
        *,
        test_code,
        failure_text,
        exception_info,
        screenshot,
    ):
        """Run triage with test context and failure screenshot when available."""
        prompt = self._build_triage_prompt(test_code, failure_text, exception_info)
        return await self.run_with_screenshot(
            self.triage_agent,
            text_prompt=prompt,
            screenshot=screenshot,
        )

    async def run_with_screenshot(self, agent, *, text_prompt: str, screenshot=None):
        """Run an agent with a text prompt and optional failure screenshot attached."""
        if screenshot:
            try:
                return await Runner.run(
                    agent,
                    input=[
                        {
                            "role": "user",
                            "content": [
                                {"type": "input_text", "text": text_prompt},
                                {
                                    "type": "input_image",
                                    "image_url": f"data:image/png;base64,{screenshot}",
                                },
                            ],
                        }
                    ],
                )
            except Exception:
                text_prompt = (
                    f"{text_prompt}\n\n"
                    "Note: A failure screenshot was captured but could not be sent to the model."
                )

        return await Runner.run(agent, input=text_prompt)

    async def _run_codebase_exploration(
        self,
        *,
        test_code,
        failure_text,
        exception_info,
        triage_output,
    ) -> str:
        """Explore the repo via filesystem MCP when triage requests more context."""
        prompt = self._build_codebase_prompt(
            test_code=test_code,
            failure_text=failure_text,
            exception_info=exception_info,
            triage_output=triage_output,
        )

        try:
            async with create_filesystem_mcp_server() as filesystem_server:
                codebase_agent = Agent(
                    name="Codebase Explorer",
                    instructions=PROMPT_CODEBASE_AGENT,
                    model=self.model,
                    mcp_servers=[filesystem_server],
                )
                result = await Runner.run(codebase_agent, input=prompt)
                return result.final_output or ""
        except Exception as e:
            root = get_codebase_root()
            return (
                f"(Filesystem MCP unavailable: {e}. "
                f"Ensure Node.js/npx is installed and CODEBASE_ROOT={root} is accessible.)"
            )

    @staticmethod
    def _build_triage_prompt(test_code, failure_text, exception_info) -> str:
        return f"""Test code:
{test_code}

Failure text:
{failure_text}

Exception info:
{exception_info}

A failure screenshot is attached when available. Use it to assess whether UI elements are visible on screen.
"""

    @staticmethod
    def _build_codebase_prompt(
        *,
        test_code,
        failure_text,
        exception_info,
        triage_output,
    ) -> str:
        return f"""Prior triage ({ESCALATION_MARKER}):

{triage_output.strip()}

Test code:
{test_code}

Failure text:
{failure_text}

Exception info:
{exception_info}

Use filesystem tools to inspect the codebase and explain the failure.
"""


def _needs_more_context(text: str) -> bool:
    return ESCALATION_MARKER in (text or "")
