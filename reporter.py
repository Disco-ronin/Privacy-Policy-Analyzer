"""
Pretty CLI output with colors and formatting.
"""

import sys

try:
    from colorama import Fore, Style, init
    init(autoreset=True)
    HAS_COLOR = True
except ImportError:
    HAS_COLOR = False


def _c(color_code, text):
    if HAS_COLOR:
        return f"{color_code}{text}{Style.RESET_ALL}"
    return text


def _bold(text):
    return _c(Style.BRIGHT, text)


def _red(text):
    return _c(Fore.RED, text)


def _yellow(text):
    return _c(Fore.YELLOW, text)


def _green(text):
    return _c(Fore.GREEN, text)


def _cyan(text):
    return _c(Fore.CYAN, text)


def _magenta(text):
    return _c(Fore.MAGENTA, text)


def _dim(text):
    return _c(Fore.LIGHTBLACK_EX, text)


def print_header():
    print()
    print(_bold(_cyan("=" * 60)))
    print(_bold(_cyan("       PRIVACY POLICY ANALYZER")))
    print(_bold(_cyan("       Read the fine print, so you don't have to")))
    print(_bold(_cyan("=" * 60)))
    print()


def print_url_info(url, final_url, word_count):
    print(_bold("  URL:       ") + url)
    if final_url != url:
        print(_bold("  Resolved:  ") + final_url)
    print(_bold("  Words:     ") + f"{word_count:,}")
    print()


def print_risk_score(score):
    bar_len = 40
    filled = int(bar_len * score / 100)

    if score >= 70:
        label = "HIGH RISK"
        color = _red
        bar_color = _red
    elif score >= 40:
        label = "MODERATE RISK"
        color = _yellow
        bar_color = _yellow
    elif score >= 15:
        label = "LOW-MODERATE RISK"
        color = _yellow
        bar_color = _green
    else:
        label = "LOW RISK"
        color = _green
        bar_color = _green

    bar = bar_color("=" * filled) + _dim("-" * (bar_len - filled))
    print(_bold("  RISK SCORE"))
    print(f"  [{bar}] {color(str(score))}/100 - {color(_bold(label))}")
    print()


def print_summary(summary):
    print(_bold("  SUMMARY"))
    print(f"  {summary}")
    print()


def print_red_flags(flags):
    if not flags:
        print(_bold("  RED FLAGS"))
        print(_green("  No red flags detected!"))
        print()
        return

    print(_bold(_red("  RED FLAGS")))
    print()

    for i, flag in enumerate(flags, 1):
        sev = flag["severity"]
        if sev == "CRITICAL":
            sev_str = _bold(_red(f"[{sev}]"))
        elif sev == "HIGH":
            sev_str = _bold(_yellow(f"[{sev}]"))
        elif sev == "MEDIUM":
            sev_str = _yellow(f"[{sev}]")
        else:
            sev_str = _cyan(f"[{sev}]")

        print(f"  {_bold(str(i) + '.')} {sev_str} {flag['explanation']}")
        if flag.get("context"):
            ctx = flag["context"]
            if len(ctx) > 200:
                ctx = ctx[:200] + "..."
            print(f"     {_dim('Context:')} {_dim('\"' + ctx + '\"')}")
        print()


def print_missing_sections(missing):
    if not missing:
        return

    print(_bold(_yellow("  MISSING PROTECTIONS")))
    print()
    for item in missing:
        print(f"  {_yellow('!')} {item['warning']}")
    print()


def print_silent_collection(silent):
    if not silent:
        return

    print(_bold(_yellow("  SILENT DATA COLLECTION")))
    print()
    for item in silent:
        print(f"  {_yellow('*')} Detected: '{item['pattern']}'")
        if item.get("context"):
            ctx = item["context"]
            if len(ctx) > 150:
                ctx = ctx[:150] + "..."
            print(f"    {_dim(ctx)}")
    print()


def print_positive_findings(findings):
    if not findings:
        return

    print(_bold(_green("  GOOD NEWS")))
    print()
    for item in findings:
        print(f"  {_green('+')} {item['message']}")
    print()


def print_vague_language(vague):
    if not vague:
        return

    print(_bold("  VAGUE LANGUAGE PATTERNS"))
    print()

    # Show top 10 most frequent
    sorted_vague = sorted(vague, key=lambda x: x["count"], reverse=True)[:10]
    for item in sorted_vague:
        pattern = item["pattern"]
        count = item["count"]
        explanation = item["explanation"]
        print(
            f"  {_magenta('~')} \"{pattern}\" "
            f"{_dim(f'(used {count}x)')} - {explanation}"
        )
    print()


def print_opt_out_analysis(opt_out, opt_in):
    if not opt_out and not opt_in:
        return

    print(_bold("  CONSENT MODEL"))
    print()

    if opt_in:
        print(_green(f"  + Opt-in signals found: {len(opt_in)} (good)"))
    if opt_out:
        print(_yellow(f"  - Opt-out signals found: {len(opt_out)} (less protective)"))

    if opt_out and not opt_in:
        print(
            _yellow(
                "  WARNING: This policy uses opt-out consent. "
                "You are included by default and must actively leave."
            )
        )
    elif opt_in:
        print(
            _green(
                "  This policy appears to use opt-in consent "
                "(they ask before collecting data)."
            )
        )
    print()


def print_policy_date(date_str):
    if date_str:
        print(f"  {_dim('Policy last updated:')} {date_str}")
    else:
        print(
            f"  {_yellow('!')} {_dim('No update date found - policy may be outdated')}"
        )
    print()


def print_full_report(results, categorized_sections):
    """Print the complete analysis report."""
    print_header()
    print_risk_score(results["risk_score"])
    print_summary(results.get("summary", ""))
    print_red_flags(results["red_flags"])
    print_missing_sections(results["missing_sections"])
    print_silent_collection(results["silent_collection"])
    print_positive_findings(results.get("positive_findings", []))
    print_vague_language(results["vague_language"])
    print_opt_out_analysis(results["opt_out_signals"], results["opt_in_signals"])
    print_policy_date(results["policy_date"])
    print(_bold(_cyan("=" * 60)))
    print(_dim("  Analysis complete. This is not legal advice."))
    print(_dim("  Always consult a professional for important decisions."))
    print(_bold(_cyan("=" * 60)))
    print()


def print_section_overview(categorized_sections):
    """Print a brief overview of what the policy covers."""
    print(_bold("  SECTION OVERVIEW"))
    print()
    for cat_key, cat_data in categorized_sections.items():
        if not cat_data["sections"]:
            continue
        total_words = sum(s["word_count"] for s in cat_data["sections"])
        print(
            f"  {_cyan(cat_data['name'])}: "
            f"{len(cat_data['sections'])} section(s), ~{total_words} words"
        )
    print()


def save_report_to_file(results, filepath):
    """Save a plain-text version of the report to a file."""
    import re as _re

    # Strip ANSI codes for file output
    ansi_escape = _re.compile(r"\x1b\[[0-9;]*m")

    def strip_ansi(text):
        return ansi_escape.sub("", text)

    lines = []
    lines.append("=" * 60)
    lines.append("  PRIVACY POLICY ANALYSIS REPORT")
    lines.append("=" * 60)
    lines.append("")

    score = results["risk_score"]
    if score >= 70:
        label = "HIGH RISK"
    elif score >= 40:
        label = "MODERATE RISK"
    elif score >= 15:
        label = "LOW-MODERATE RISK"
    else:
        label = "LOW RISK"

    lines.append(f"RISK SCORE: {score}/100 - {label}")
    lines.append("")

    if results.get("summary"):
        lines.append("SUMMARY:")
        lines.append(f"  {results['summary']}")
        lines.append("")

    if results["red_flags"]:
        lines.append("RED FLAGS:")
        for i, flag in enumerate(results["red_flags"], 1):
            lines.append(f"  {i}. [{flag['severity']}] {flag['explanation']}")
            if flag.get("context"):
                lines.append(f"     Context: \"{flag['context']}\"")
        lines.append("")

    if results["missing_sections"]:
        lines.append("MISSING PROTECTIONS:")
        for item in results["missing_sections"]:
            lines.append(f"  ! {item['warning']}")
        lines.append("")

    if results["silent_collection"]:
        lines.append("SILENT DATA COLLECTION:")
        for item in results["silent_collection"]:
            lines.append(f"  * {item['pattern']}")
        lines.append("")

    if results.get("positive_findings"):
        lines.append("GOOD NEWS:")
        for item in results["positive_findings"]:
            lines.append(f"  + {item['message']}")
        lines.append("")

    if results["vague_language"]:
        lines.append("VAGUE LANGUAGE:")
        for item in sorted(results["vague_language"], key=lambda x: x["count"], reverse=True)[:15]:
            lines.append(f"  ~ \"{item['pattern']}\" (used {item['count']}x)")
        lines.append("")

    if results["policy_date"]:
        lines.append(f"Policy last updated: {results['policy_date']}")
    else:
        lines.append("No update date found in policy.")
    lines.append("")
    lines.append("=" * 60)
    lines.append("This is not legal advice. Consult a professional.")
    lines.append("=" * 60)

    with open(filepath, "w") as f:
        f.write("\n".join(lines))

    print(f"\n  Report saved to: {filepath}\n")
