import asyncio

from ai_agents.AnalyzerAgent import AnalyzerAgent
from failure_analysis.context import FailureContext


def analyze_test_failure(context: FailureContext) -> str:
    """Run AI failure analysis and return the result text."""
    agent = AnalyzerAgent()
    analysis = asyncio.run(
        agent.analyze_failure(
            context.test_code,
            context.failure_text,
            context.exception_info,
            context.screenshot_base64,
            context.page_html,
        )
    )
    return getattr(analysis, "final_output", None) or str(analysis)
