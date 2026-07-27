#!/usr/bin/env python3
"""
Privacy Policy Analyzer - CLI Entry Point

Reads privacy policies and agreements, flags hidden meanings,
disadvantages, and suspicious clauses.

Usage:
    python3 analyzer.py <url> [options]

Options:
    --verbose, -v      Show detailed analysis output
    --output, -o FILE  Save report to file
    --ai               Enable AI-enhanced analysis
    --api-key KEY      API key for AI analysis (supports OpenRouter, OpenAI)
    --api-base URL     Custom API base URL
    --model MODEL      AI model to use
"""

import argparse
import sys
import os

# Add script directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fetcher import fetch_content, extract_text_from_pdf_response
from parser import split_into_sections, categorize_sections, get_full_text, get_word_count
from engine import analyze_text, get_top_findings, generate_summary
from reporter import (
    print_header,
    print_url_info,
    print_full_report,
    print_section_overview,
    print_risk_score,
    print_summary,
    print_red_flags,
    save_report_to_file,
)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Privacy Policy Analyzer - Read the fine print, so you don't have to.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 analyzer.py https://example.com/privacy-policy
  python3 analyzer.py https://example.com/privacy --output report.txt
  python3 analyzer.py https://example.com/privacy --ai --api-key YOUR_KEY
  python3 analyzer.py https://example.com/privacy -v --output report.txt
        """,
    )
    parser.add_argument("url", help="URL of the privacy policy to analyze")
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show verbose/detailed output",
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="Save the report to a text file",
    )
    parser.add_argument(
        "--ai",
        action="store_true",
        help="Enable AI-enhanced analysis (requires --api-key)",
    )
    parser.add_argument(
        "--api-key",
        type=str,
        default=None,
        help="API key for AI analysis (OpenRouter, OpenAI, etc.)",
    )
    parser.add_argument(
        "--api-base",
        type=str,
        default="https://openrouter.ai/api/v1",
        help="Custom API base URL (default: OpenRouter)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="AI model to use (default: meta-llama/llama-3.1-8b-instruct:free on OpenRouter)",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    url = args.url

    # --- Step 1: Fetch the policy ---
    print_header()
    print(f"  Fetching policy from: {url}\n")

    text, html, final_url, is_pdf = fetch_content(url)

    if is_pdf:
        print("  PDF detected. Attempting to extract text...")
        if html is not None:
            # html contains the raw PDF bytes in this case (from fetch_content)
            text = extract_text_from_pdf_response(html)
        if not text:
            print(
                "\n  [ERROR] Could not extract text from PDF.\n"
                "  Please download the PDF and paste the text into a file,\n"
                "  then run: python3 analyzer.py --file <path_to_text_file>\n"
                "  (or copy the text and pipe it in via stdin)\n"
            )
            sys.exit(1)

    if not text or len(text.strip()) < 50:
        print("  [ERROR] Could not extract meaningful text from the page.")
        print("  The page may require JavaScript, login, or have anti-scraping measures.")
        print("  Try copying the policy text and saving it to a file, then use:")
        print("  python3 analyzer.py --file <path>\n")
        sys.exit(1)

    print(f"  Successfully fetched policy text ({len(text.split()):,} words)")

    # --- Step 2: Parse sections ---
    print("  Parsing sections...\n")
    sections = split_into_sections(text)
    categorized = categorize_sections(sections)

    if args.verbose:
        print_url_info(url, final_url, get_word_count(sections))
        print_section_overview(categorized)

    # --- Step 3: Analyze ---
    print("  Analyzing for red flags, hidden meanings, and suspicious clauses...\n")
    results = analyze_text(text, categorized)

    # Add summary
    results["summary"] = generate_summary(results)

    # --- Step 4: Report ---
    print_full_report(results, categorized)

    # --- Step 5: Optional AI analysis ---
    if args.ai:
        if not args.api_key:
            api_key = os.environ.get("OPENROUTER_API_KEY") or os.environ.get("OPENAI_API_KEY")
            if not api_key:
                print("  [ERROR] AI analysis requires --api-key or OPENROUTER_API_KEY env var.")
                print("  Sign up at https://openrouter.ai for free credits.\n")
            else:
                args.api_key = api_key

        if args.api_key:
            from ai_optional import analyze_with_ai, print_ai_analysis

            print("  Running AI-enhanced analysis...")
            ai_result = analyze_with_ai(
                text,
                api_key=args.api_key,
                api_base=args.api_base,
                model=args.model,
            )
            print_ai_analysis(ai_result)

    # --- Step 6: Save to file ---
    if args.output:
        save_report_to_file(results, args.output)


if __name__ == "__main__":
    main()
