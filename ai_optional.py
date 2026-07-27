"""
Optional AI-enhanced analysis using OpenAI-compatible APIs (OpenRouter, etc).
Only used when the user provides an API key.
"""

import json
import sys


ANALYSIS_PROMPT = """You are a privacy policy analyst. Analyze the following privacy policy text and provide:

1. **Plain English Summary** (3-5 sentences): What does this company do with your data?
2. **Key Concerns**: List the top 5 things a user should worry about, with specific quotes from the policy.
3. **Hidden Meanings**: Identify any clauses that seem innocent but have concerning implications. Explain the real meaning.
4. **Disadvantages**: What are the biggest disadvantages for the user?
5. **What They're Not Telling You**: Note anything suspiciously absent or vague.
6. **Verdict**: Would you recommend a privacy-conscious person use this service? (Yes/No/Maybe with reasoning)

Be direct, specific, and quote the actual policy text. Don't sugarcoat things.

PRIVACY POLICY TEXT:
---
{policy_text}
---"""


def analyze_with_ai(policy_text, api_key, api_base="https://openrouter.ai/api/v1", model=None):
    """Send policy to an AI API for enhanced analysis."""
    import requests

    if not model:
        model = "meta-llama/llama-3.1-8b-instruct:free"

    # Truncate if too long (most models have context limits)
    max_chars = 30000
    if len(policy_text) > max_chars:
        policy_text = policy_text[:max_chars] + "\n\n[... truncated ...]"

    prompt = ANALYSIS_PROMPT.format(policy_text=policy_text)

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/privacy-analyzer",
        "X-Title": "Privacy Policy Analyzer",
    }

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are an expert privacy analyst who helps people understand "
                    "privacy policies in plain English. Be direct, honest, and specific."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.3,
        "max_tokens": 2000,
    }

    try:
        resp = requests.post(
            f"{api_base}/chat/completions",
            headers=headers,
            json=payload,
            timeout=120,
        )
        resp.raise_for_status()
        data = resp.json()

        if "choices" in data and data["choices"]:
            return data["choices"][0]["message"]["content"]
        else:
            return None

    except requests.exceptions.ConnectionError:
        print("  [AI] Could not connect to AI API. Using rule-based analysis only.")
        return None
    except requests.exceptions.Timeout:
        print("  [AI] AI API request timed out. Using rule-based analysis only.")
        return None
    except requests.exceptions.HTTPError as e:
        status = resp.status_code if resp else "unknown"
        if status == 401:
            print("  [AI] Invalid API key. Using rule-based analysis only.")
        elif status == 429:
            print("  [AI] Rate limited by API. Try again in a moment.")
        else:
            print(f"  [AI] API error ({status}). Using rule-based analysis only.")
        return None
    except (json.JSONDecodeError, KeyError, IndexError):
        print("  [AI] Unexpected API response. Using rule-based analysis only.")
        return None


def print_ai_analysis(analysis_text):
    """Print the AI-generated analysis."""
    if not analysis_text:
        return

    print()
    print("\033[1;35m" + "=" * 60 + "\033[0m")
    print("\033[1;35m       AI-ENHANCED ANALYSIS\033[0m")
    print("\033[1;35m" + "=" * 60 + "\033[0m")
    print()
    print(analysis_text)
    print()
    print("\033[1;35m" + "=" * 60 + "\033[0m")
    print("\033[2m  AI analysis is supplementary. Not legal advice.\033[0m")
    print("\033[1;35m" + "=" * 60 + "\033[0m")
    print()
