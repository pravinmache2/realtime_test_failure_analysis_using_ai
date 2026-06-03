from reporting.html import append_report_section


def attach_analysis_to_report(item, report, analysis_text: str) -> None:
    """Add AI failure analysis to the pytest HTML report."""
    append_report_section(
        item,
        report,
        title="AI Failure Analysis",
        body=analysis_text,
        as_preformatted=True,
    )
