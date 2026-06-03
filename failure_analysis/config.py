def is_ai_failure_analysis_enabled(config) -> bool:
    return config.getoption("--ai-failure-analysis", default="N").upper() == "Y"
