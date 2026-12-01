#!/usr/bin/env python3
"""Remove only the optional Dashboard tab and landing-page cards.

SBI Workspace: Control Tower becomes the initial tab. Reports, Database
Update, session/CSRF, API routes, Excel exports and financial locks stay intact.

Usage:
  python3 scripts/sbi_remove_dashboard_tab.py input.html output.html
  python3 scripts/sbi_remove_dashboard_tab.py --verify patched.html
No server, Caddy, database or API operations are performed.
"""
from __future__ import annotations

import sys
from pathlib import Path


class UnsafeLayout(RuntimeError):
    pass


def require_once(text: str, needle: str, purpose: str) -> None:
    found = text.count(needle)
    if found != 1:
        raise UnsafeLayout(f"STOP_LAYOUT_CHANGED_{purpose}=COUNT_{found}")


def replace_once(text: str, old: str, new: str, purpose: str) -> str:
    require_once(text, old, purpose)
    return text.replace(old, new, 1)


def verify(html: str) -> None:
    for term in (
        'id="dil-tower-button" aria-controls="dil-tower" aria-pressed="true"',
        '<main id="dil-tower">',
        'id="dil-reports-button"',
        '<main id="dil-reports" hidden>',
        'id="dil-imports-button"',
        '<main id="dil-imports" hidden>',
        'id="bulk-selected-form"',
        'id="bulk-report-form"',
        'id="dil-tower-frame"',
        'button.click(); // default to Control Tower after listeners initialize',
        'const siblingNames = ["reports", "imports"];',
        'for (const name of ["reports", "imports"])',
        'for (const name of ["reports"])',
        'const APPLY_RELEASED = false;',
    ):
        require_once(html, term, "MISSING_REQUIRED_VIEW_OR_LOCK")

    for term in (
        'dil-home',
        'homeButton',
        'id="open-control-tower"',
        'PROJECT COMMAND CENTER',
        'Plan, monitor and deliver with confidence.',
        '>Dashboard</button>',
    ):
        if term in html:
            raise UnsafeLayout("STOP_DASHBOARD_REFERENCES_REMAIN")

    if html.count('id="dil-reports"') != 1:
        raise UnsafeLayout("STOP_REPORTS_TAB_COUNT")
    if html.count('id="dil-imports"') != 1:
        raise UnsafeLayout("STOP_DATABASE_UPDATE_TAB_COUNT")
    if html.count('id="dil-tower"') != 1:
        raise UnsafeLayout("STOP_CONTROL_TOWER_TAB_COUNT")
    if html.count('fetch("/api/bulk-report/select-invoices-excel"') != 1:
        raise UnsafeLayout("STOP_SELECTED_INVOICE_EXPORT_CHANGED")
    if html.count('fetch("/api/bulk-report/generate-excel"') != 1:
        raise UnsafeLayout("STOP_COMBINED_INVOICE_EXPORT_CHANGED")
    print("DASHBOARD_TAB_REMOVED=PASS")
    print("CONTROL_TOWER_DEFAULT=PASS")
    print("REPORTS_AND_DATABASE_UPDATE_PRESERVED=PASS")
    print("FINANCIAL_APPLY_LOCK_PRESERVED=PASS")


def patch(html: str) -> str:
    html = replace_once(
        html,
        '<nav class="dil-nav" aria-label="Dashboard sections">',
        '<nav class="dil-nav" aria-label="Workspace sections">',
        "NAV_LABEL",
    )
    html = replace_once(
        html,
        '<button type="button" id="dil-home-button"\n'
        ' aria-controls="dil-home" aria-pressed="true">Dashboard</button>\n',
        "",
        "HOME_BUTTON",
    )
    html = replace_once(
        html,
        'id="dil-tower-button" aria-controls="dil-tower" aria-pressed="false"',
        'id="dil-tower-button" aria-controls="dil-tower" aria-pressed="true"',
        "TOWER_DEFAULT_BUTTON",
    )
    html = replace_once(
        html,
        '<main id="dil-tower" hidden>',
        '<main id="dil-tower">',
        "TOWER_DEFAULT_PANEL",
    )
    home_start = html.find('<main id="dil-home">')
    next_main = '\n<main id="dil-reports" hidden>'
    home_end = html.find(next_main, home_start)
    if home_start < 0 or home_end < 0:
        raise UnsafeLayout("STOP_HOME_SECTION_BOUNDARY")
    fragment = html[home_start:home_end]
    if fragment.count("</main>") != 1 or fragment.count('<section class="dash-hero"') != 1:
        raise UnsafeLayout("STOP_HOME_SECTION_CONTENT_CHANGED")
    html = html[:home_start] + html[home_end + 1:]

    html = replace_once(
        html, '  const home = document.getElementById("dil-home");\n',
        "", "REPORT_HOME_REFERENCE",
    )
    html = replace_once(
        html, '  const homeButton = document.getElementById("dil-home-button");\n',
        "", "REPORT_HOME_BUTTON_REFERENCE",
    )
    html = replace_once(
        html,
        '  homeButton.addEventListener("click", () => {\n'
        '    home.hidden = false;\n'
        '    reports.hidden = true;\n'
        '    homeButton.setAttribute("aria-pressed", "true");\n'
        '    reportsButton.setAttribute("aria-pressed", "false");\n'
        '  });\n\n',
        "", "HOME_CLICK_HANDLER",
    )
    html = replace_once(
        html,
        '  reportsButton.addEventListener("click", () => {\n'
        '    home.hidden = true;\n'
        '    reports.hidden = false;\n'
        '    homeButton.setAttribute("aria-pressed", "false");\n'
        '    reportsButton.setAttribute("aria-pressed", "true");\n'
        '    loadReports();\n'
        '  });',
        '  reportsButton.addEventListener("click", () => {\n'
        '    reports.hidden = false;\n'
        '    reportsButton.setAttribute("aria-pressed", "true");\n'
        '    loadReports();\n'
        '  });',
        "REPORT_CLICK_HANDLER",
    )
    html = replace_once(
        html,
        'for (const name of ["home", "reports", "imports"])',
        'for (const name of ["reports", "imports"])',
        "IMPORT_TAB_SWITCH",
    )
    html = replace_once(
        html,
        'for (const name of ["home", "reports"])',
        'for (const name of ["reports"])',
        "IMPORT_TAB_LISTENER",
    )
    html = replace_once(
        html,
        'const siblingNames = ["home", "reports", "imports"];',
        'const siblingNames = ["reports", "imports"];',
        "TOWER_TAB_SWITCH",
    )
    marker = (
        '  frame.addEventListener("load", () => {\n'
        '    if (resized) return;'
    )
    require_once(html, marker, "TOWER_LISTENER")
    tower_script_end = (
        '    } catch { /* Keep a usable fixed-height fallback. */ }\n'
        '  });\n'
        '})();\n'
        '</script>'
    )
    html = replace_once(
        html, tower_script_end,
        '    } catch { /* Keep a usable fixed-height fallback. */ }\n'
        '  });\n'
        '  button.click(); // default to Control Tower after listeners initialize\n'
        '})();\n'
        '</script>',
        "TOWER_INITIAL_ACTIVATION",
    )
    verify(html)
    return html


def main() -> None:
    if len(sys.argv) == 3 and sys.argv[1] == "--verify":
        verify(Path(sys.argv[2]).read_text(encoding="utf-8"))
        return
    if len(sys.argv) != 3:
        raise UnsafeLayout("STOP_USAGE_EXPECTED_INPUT_AND_OUTPUT")
    src = Path(sys.argv[1])
    dst = Path(sys.argv[2])
    if src.resolve() == dst.resolve():
        raise UnsafeLayout("STOP_INPUT_OUTPUT_MUST_DIFFER")
    original = src.read_text(encoding="utf-8")
    new_content = patch(original)
    dst.write_text(new_content, encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except UnsafeLayout as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
