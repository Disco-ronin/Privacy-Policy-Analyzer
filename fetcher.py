"""
Fetches privacy policy content from URLs and extracts clean text.
"""

import re
import sys

import requests
from bs4 import BeautifulSoup


def is_pdf_url(url):
    return url.lower().endswith(".pdf") or "pdf" in url.lower().split(".")[-1]


def fetch_content(url, timeout=30):
    """Fetch URL content. Returns (text, html, url_final, is_pdf)."""
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }

    try:
        resp = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
        resp.raise_for_status()
    except requests.exceptions.MissingSchema:
        print(f"[ERROR] Invalid URL: {url}")
        sys.exit(1)
    except requests.exceptions.ConnectionError:
        print(f"[ERROR] Could not connect to: {url}")
        sys.exit(1)
    except requests.exceptions.Timeout:
        print(f"[ERROR] Request timed out for: {url}")
        sys.exit(1)
    except requests.exceptions.HTTPError as e:
        print(f"[ERROR] HTTP error {resp.status_code} for: {url}")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        print(f"[ERROR] Failed to fetch URL: {e}")
        sys.exit(1)

    content_type = resp.headers.get("Content-Type", "")
    is_pdf = "pdf" in content_type or is_pdf_url(resp.url)

    if is_pdf:
        return None, None, resp.url, True

    html = resp.text
    text = extract_text_from_html(html)
    return text, html, resp.url, False


def extract_text_from_html(html):
    """Extract clean, readable text from HTML."""
    soup = BeautifulSoup(html, "lxml")

    # Remove non-content elements
    for tag in soup.find_all(
        [
            "script", "style", "noscript", "iframe", "svg",
            "nav", "header", "footer", "aside",
        ]
    ):
        tag.decompose()

    # Remove elements with common non-content class/id patterns
    noise_patterns = re.compile(
        r"(sidebar|menu|navigation|cookie.?banner|popup|modal|overlay|"
        r"social.?share|related.?article|comment|advertisement|ad.?slot|"
        r"signup.?form|newsletter|footer.?link|breadcrumb)",
        re.IGNORECASE,
    )
    for tag in soup.find_all(
        attrs={"class": noise_patterns}
    ):
        tag.decompose()
    for tag in soup.find_all(
        attrs={"id": noise_patterns}
    ):
        tag.decompose()

    # Try to find the main content area
    main_content = (
        soup.find("main")
        or soup.find("article")
        or soup.find(attrs={"role": "main"})
        or soup.find("div", class_=re.compile(r"(content|article|policy|privacy)", re.I))
    )

    if main_content:
        target = main_content
    else:
        target = soup.body or soup

    # Extract text with some structure preservation
    lines = []
    for element in target.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "div", "span", "td"]):
        text = element.get_text(separator=" ", strip=True)
        if text and len(text) > 10:
            # Add heading markers
            if element.name in ("h1", "h2", "h3"):
                lines.append(f"\n## {text}")
            elif element.name in ("h4", "h5", "h6"):
                lines.append(f"\n### {text}")
            elif element.name == "li":
                lines.append(f"- {text}")
            else:
                lines.append(text)

    raw = "\n".join(lines)

    # Clean up whitespace
    raw = re.sub(r"\n{3,}", "\n\n", raw)
    raw = re.sub(r"[ \t]+", " ", raw)
    raw = raw.strip()

    return raw


def extract_text_from_pdf_response(pdf_bytes):
    """Extract text from PDF bytes. Requires pdfminer (optional)."""
    try:
        from pdfminer.high_level import extract_text as pdf_extract
        import tempfile
        import os

        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            f.write(pdf_bytes)
            tmp_path = f.name

        text = pdf_extract(tmp_path)
        os.unlink(tmp_path)
        return text
    except ImportError:
        return None


def find_privacy_links(html, base_url):
    """Try to find privacy policy links on a given page."""
    soup = BeautifulSoup(html, "lxml")
    links = []

    privacy_patterns = re.compile(
        r"(privacy|policy|terms|legal|agreement|data.?protection|cookie.?policy)",
        re.IGNORECASE,
    )

    for a in soup.find_all("a", href=True):
        text = a.get_text(strip=True)
        href = a["href"]

        if privacy_patterns.search(text) or privacy_patterns.search(href):
            # Resolve relative URLs
            if href.startswith("/"):
                from urllib.parse import urljoin
                href = urljoin(base_url, href)
            elif not href.startswith("http"):
                from urllib.parse import urljoin
                href = urljoin(base_url + "/", href)

            links.append({"text": text, "url": href})

    return links[:10]
