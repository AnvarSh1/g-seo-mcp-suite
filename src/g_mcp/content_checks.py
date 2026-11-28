"""Content and SEO validation checks."""

import re

AI_CLICHES = [
    "Discover ",
    "In the world of ",
    "Whether you ",
    "Dive into ",
    "Let's take a look",
    "It's important to know that",
    "seamless",
    "game changer",
    "In conclusion,",
    "In today's ",
    "Look no further",
    "Take your .* to the next level",
    "Without further ado",
    "It goes without saying",
    "At the end of the day",
    "Revolutionize",
    "Unlock the ",
    "Elevate your ",
    "Harness the power",
]


def check_seo_title(title: str, max_length: int = 60) -> list[dict]:
    issues = []
    if not title:
        issues.append({"severity": "error", "message": "Missing SEO title"})
        return issues
    if len(title) > max_length:
        issues.append({
            "severity": "warning",
            "message": f"SEO title is {len(title)} chars (max {max_length}): '{title}'"
        })
    if len(title) < 30:
        issues.append({
            "severity": "warning",
            "message": f"SEO title very short ({len(title)} chars): '{title}'"
        })
    return issues


def check_meta_description(desc: str, min_length: int = 120, max_length: int = 155) -> list[dict]:
    issues = []
    if not desc:
        issues.append({"severity": "error", "message": "Missing meta description"})
        return issues
    if len(desc) > max_length:
        issues.append({
            "severity": "warning",
            "message": f"Meta description is {len(desc)} chars (max {max_length})"
        })
    if len(desc) < min_length:
        issues.append({
            "severity": "warning",
            "message": f"Meta description is {len(desc)} chars (min {min_length})"
        })
    return issues


def check_headings(html: str) -> list[dict]:
    """Check heading hierarchy: one H1, no skipped levels."""
    issues = []
    headings = re.findall(r"<(h[1-6])[^>]*>", html, re.IGNORECASE)
    levels = [int(h[1]) for h in headings]

    h1_count = levels.count(1)
    if h1_count == 0:
        issues.append({"severity": "info", "message": "No H1 found (OK if CMS adds it)"})
    elif h1_count > 1:
        issues.append({"severity": "error", "message": f"Multiple H1 tags found: {h1_count}"})

    for i in range(1, len(levels)):
        if levels[i] > levels[i - 1] + 1:
            issues.append({
                "severity": "warning",
                "message": f"Heading level skipped: H{levels[i-1]} -> H{levels[i]}"
            })

    return issues


def check_ai_cliches(text: str) -> list[dict]:
    """Flag AI-typical phrases that hurt credibility."""
    found = []
    for phrase in AI_CLICHES:
        if re.search(phrase, text, re.IGNORECASE):
            found.append({"severity": "warning", "message": f"AI cliché detected: '{phrase.strip()}'"})

    if "—" in text:
        found.append({
            "severity": "warning",
            "message": "Em dash found. Often signals AI-generated text."
        })

    if text.count("!") > 2:
        found.append({
            "severity": "warning",
            "message": f"Excessive exclamation marks ({text.count('!')})"
        })

    return found


def check_affiliate_links(html: str, domains: list[str] | None = None) -> list[dict]:
    """Check that affiliate links have correct rel attributes.

    Args:
        html: Page HTML
        domains: Affiliate domains to check. Must be provided explicitly.
    """
    if not domains:
        return []

    issues = []
    for domain in domains:
        pattern = re.compile(
            rf'<a\s[^>]*href=["\']([^"\']*{re.escape(domain)}[^"\']*)["\'][^>]*>',
            re.IGNORECASE,
        )
        for match in pattern.finditer(html):
            tag = match.group(0)
            href = match.group(1)
            rel = re.search(r'rel=["\']([^"\']*)["\']', tag)
            rel_values = set(rel.group(1).split()) if rel else set()

            required = {"sponsored", "nofollow", "noopener"}
            missing = required - rel_values
            if missing:
                issues.append({
                    "severity": "error",
                    "message": f"Affiliate link missing rel attributes {missing}: {href[:80]}"
                })

            if 'target="_blank"' not in tag and "target='_blank'" not in tag:
                issues.append({
                    "severity": "warning",
                    "message": f"Affiliate link missing target=\"_blank\": {href[:80]}"
                })

    return issues


def check_duplicate_phrases(texts: dict[str, str], min_words: int = 7) -> list[dict]:
    """Find duplicate phrases across pages (n-gram overlap)."""
    issues = []

    def get_ngrams(text: str, n: int) -> set[str]:
        words = re.findall(r'\b\w+\b', text.lower())
        return {" ".join(words[i:i+n]) for i in range(len(words) - n + 1)}

    pages = list(texts.items())
    for i in range(len(pages)):
        for j in range(i + 1, len(pages)):
            slug_a, text_a = pages[i]
            slug_b, text_b = pages[j]
            ngrams_a = get_ngrams(text_a, min_words)
            ngrams_b = get_ngrams(text_b, min_words)
            shared = ngrams_a & ngrams_b
            if shared:
                sample = list(shared)[:3]
                issues.append({
                    "severity": "warning",
                    "message": f"Duplicate {min_words}-word phrases between '{slug_a}' and '{slug_b}': {sample}"
                })

    return issues


def run_all_checks(
    html: str,
    seo_title: str = "",
    meta_description: str = "",
    affiliate_domains: list[str] | None = None,
) -> list[dict]:
    """Run full content quality and SEO check suite on a page."""
    text = re.sub(r"<[^>]+>", " ", html)
    all_issues = []
    all_issues.extend(check_seo_title(seo_title))
    all_issues.extend(check_meta_description(meta_description))
    all_issues.extend(check_headings(html))
    all_issues.extend(check_ai_cliches(text))
    all_issues.extend(check_affiliate_links(html, affiliate_domains))
    return all_issues
