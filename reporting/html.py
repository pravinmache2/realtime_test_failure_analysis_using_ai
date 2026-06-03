import html
import json

from reporting.paths import ASSETS_DIR

_css_js_injected = False


def inject_css_js_once(item, report):
    """Inject CSS and JavaScript into the HTML report (only once per session)."""
    global _css_js_injected
    if _css_js_injected:
        return

    try:
        pytest_html = item.config.pluginmanager.getplugin("html")
        if pytest_html is None:
            return

        css_path = ASSETS_DIR / "test_steps.css"
        js_path = ASSETS_DIR / "test_steps.js"
        css_content = css_path.read_text() if css_path.exists() else ""
        js_content = js_path.read_text() if js_path.exists() else ""

        if not (css_content or js_content):
            return

        if not hasattr(report, "extra"):
            report.extra = []
        if not isinstance(report.extra, list):
            report.extra = list(report.extra)

        inject_html = ""
        if css_content:
            inject_html += f"<style type=\"text/css\">{css_content}</style>"
        if js_content:
            js_json = json.dumps(js_content)
            inject_html += f"""<script type="text/javascript">
                (function() {{
                    var script = document.createElement('script');
                    script.textContent = {js_json};
                    (document.head || document.documentElement).appendChild(script);
                }})();
            </script>"""

        if inject_html:
            report.extra.insert(0, pytest_html.extras.html(inject_html))
            _css_js_injected = True
    except Exception as e:
        print(f"[CSS/JS INJECTION ERROR] Failed to inject CSS/JS: {e}")


def append_report_section(item, report, title, body, *, as_preformatted=False):
    """Append a titled HTML section to the pytest HTML report."""
    try:
        pytest_html = item.config.pluginmanager.getplugin("html")
        if pytest_html is None:
            return

        if not hasattr(report, "extra"):
            report.extra = []
        if not isinstance(report.extra, list):
            report.extra = list(report.extra)

        body_escaped = html.escape(str(body))
        if as_preformatted:
            content = f"<pre>{body_escaped}</pre>"
        else:
            content = body_escaped

        report.extra.append(
            pytest_html.extras.html(f"<div><h4>{html.escape(str(title))}</h4>{content}</div>")
        )
    except Exception as e:
        print(f"[REPORT ERROR] Failed to append section '{title}': {e}")


def add_screenshot_to_report(item, report, screenshot_base64, screenshot_path=None, label="Screenshot"):
    """Add screenshot to report extra."""
    try:
        pytest_html = item.config.pluginmanager.getplugin("html")
        if pytest_html is None:
            return

        if not hasattr(report, "extra"):
            report.extra = []
        if not isinstance(report.extra, list):
            report.extra = list(report.extra)

        html_content = (
            f'<div><h4>{label}</h4>'
            f'<img src="data:image/png;base64,{screenshot_base64}" '
            f'alt="{label}" style="max-width:100%;height:auto;"/></div>'
        )
        report.extra.append(pytest_html.extras.html(html_content))

        try:
            report.extra.append(pytest_html.extras.image(screenshot_base64))
        except Exception:
            pass

        if screenshot_path:
            print(f"[SCREENSHOT] Attached to report: {screenshot_path}")
    except Exception as e:
        print(f"[SCREENSHOT ERROR] Failed to attach screenshot: {e}")


def add_collapsible_steps_to_report(item, report):
    """Add collapsible test steps section to HTML report."""
    try:
        pytest_html = item.config.pluginmanager.getplugin("html")
        if pytest_html is None:
            return

        inject_css_js_once(item, report)

        if not hasattr(item, "_test_steps") or not item._test_steps:
            return

        if not hasattr(report, "extra"):
            report.extra = []
        if not isinstance(report.extra, list):
            report.extra = list(report.extra)

        report.extra.append(pytest_html.extras.html(generate_steps_html(item._test_steps)))
    except Exception as e:
        print(f"[STEPS ERROR] Failed to add steps to report: {e}")


def generate_steps_html(steps):
    """Generate HTML for collapsible test steps section using CSS classes."""
    step_count = len(steps)
    passed_count = sum(1 for s in steps if s["status"] == "passed")
    failed_count = sum(1 for s in steps if s["status"] == "failed")

    status_icons = {
        "passed": "✓",
        "failed": "✗",
        "skipped": "⊘",
    }

    steps_html = f"""
    <div class="test-steps-container">
        <button class="steps-toggle-btn" type="button" onclick="if(window.toggleSteps){{window.toggleSteps(this);}}else{{var c=this.nextElementSibling;var i=this.querySelector('.toggle-icon');if(c&&i){{if(c.classList.contains('expanded')){{c.classList.remove('expanded');i.textContent='▼';}}else{{c.classList.add('expanded');i.textContent='▲';}}}}}}">
            <span>📋 Test Steps ({step_count} total, {passed_count} passed, {failed_count} failed)</span>
            <span class="toggle-icon">▼</span>
        </button>
        <div class="steps-content">
            <ol class="steps-list">
    """

    for idx, step in enumerate(steps, 1):
        status_icon = status_icons.get(step["status"], "•")
        status_class = step.get("status", "passed")

        screenshot_html = ""
        if step.get("screenshot"):
            screenshot_html = f"""
                <div class="step-screenshot-container">
                    <button class="step-screenshot-btn" type="button" onclick="if(window.toggleScreenshot){{window.toggleScreenshot(this);}}else{{var s=this.nextElementSibling;if(s&&s.classList.contains('step-screenshot')){{if(s.classList.contains('visible')){{s.classList.remove('visible');this.textContent='Show Screenshot';}}else{{s.classList.add('visible');this.textContent='Hide Screenshot';}}}}}}">Show Screenshot</button>
                    <div class="step-screenshot">
                        <img src="data:image/png;base64,{step['screenshot']}"
                             alt="Step {idx} Screenshot" />
                    </div>
                </div>
            """

        details_html = ""
        if step.get("details"):
            details_escaped = html.escape(str(step["details"]))
            details_html = f'<div class="step-details">{details_escaped}</div>'

        additional_info_html = ""
        if step.get("additional_info"):
            additional_info = step["additional_info"]
            additional_info_html = '<div class="step-additional-info">'
            additional_info_html += (
                "<div class=\"step-additional-info-header\" onclick=\""
                "if(window.toggleAdditionalInfo){window.toggleAdditionalInfo(this);}"
                "else{var c=this.nextElementSibling;var t=this.querySelector('.step-additional-info-toggle');"
                "if(c&&t){if(c.classList.contains('expanded')){c.classList.remove('expanded');"
                "t.textContent='▶';}else{c.classList.add('expanded');t.textContent='▼';}}}}\">"
            )
            additional_info_html += '<div class="step-additional-info-title">Additional Information</div>'
            additional_info_html += '<span class="step-additional-info-toggle">▶</span>'
            additional_info_html += "</div>"
            additional_info_html += '<div class="step-additional-info-content">'

            if isinstance(additional_info, dict):
                for key, value in additional_info.items():
                    key_escaped = html.escape(str(key))
                    value_escaped = html.escape(str(value))
                    additional_info_html += (
                        f'<div class="step-info-item">'
                        f'<span class="step-info-key">{key_escaped}:</span> '
                        f'<span class="step-info-value">{value_escaped}</span></div>'
                    )
            elif isinstance(additional_info, (list, tuple)):
                for info_item in additional_info:
                    if isinstance(info_item, (list, tuple)) and len(info_item) >= 2:
                        key_escaped = html.escape(str(info_item[0]))
                        value_escaped = html.escape(str(info_item[1]))
                        additional_info_html += (
                            f'<div class="step-info-item">'
                            f'<span class="step-info-key">{key_escaped}:</span> '
                            f'<span class="step-info-value">{value_escaped}</span></div>'
                        )
                    else:
                        value_escaped = html.escape(str(info_item))
                        additional_info_html += (
                            f'<div class="step-info-item">'
                            f'<span class="step-info-value">{value_escaped}</span></div>'
                        )
            else:
                value_escaped = html.escape(str(additional_info))
                additional_info_html += (
                    f'<div class="step-info-item">'
                    f'<span class="step-info-value">{value_escaped}</span></div>'
                )

            additional_info_html += "</div></div>"

        description_escaped = html.escape(str(step["description"]))

        steps_html += f"""
                <li class="step-item {status_class}">
                    <div class="step-header">
                        <span class="step-icon {status_class}">{status_icon}</span>
                        <span class="step-description">{description_escaped}</span>
                        <span class="step-timestamp">{html.escape(str(step['timestamp']))}</span>
                    </div>
                    {details_html}
                    {additional_info_html}
                    {screenshot_html}
                </li>
        """

    steps_html += """
            </ol>
        </div>
    </div>
    """

    return steps_html
