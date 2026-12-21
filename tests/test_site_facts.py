"""The website states the current release facts: UMBA DIVE runs on Mac, Windows and Linux.

AI answers quote these pages, so a page that still reads "macOS only" or names an old
release as the newest gets repeated as fact.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# The site source; the public repo has no scripts/, it serves the same pages from docs/
# with {{REPO_URL}} filled in.
SITE = ROOT / "scripts" / "public" / "site"
if not SITE.is_dir():
    SITE = ROOT / "docs"
# The vendor app's name in page paths, split so the public export's renames leave it as is.
VENDOR = "sky" + "dive"

# Pages that compare UMBA DIVE with other products: their first paragraph answers
# what UMBA DIVE is and where it runs.
ANSWER_FIRST = [
    f"best-openai-{VENDOR}-alternatives/index.html",
    "umbadive-vs-opensky/index.html",
    f"umbadive-vs-openai-{VENDOR}/index.html",
    f"openai-{VENDOR}-alternative-windows/index.html",
    f"openai-{VENDOR}-alternative-linux/index.html",
]

# Phrases from before v0.3.0 that would tell a reader UMBA DIVE is Mac-only or out of date.
STALE = [
    "UMBA DIVE runs on macOS today",
    "UMBA DIVE runs on macOS 14 or later, and Windows",
    "in preview from v0.2.0",
    "v0.2.0 adds",
    "1,200+",
    "190+ forks",
    "UMBA DIVE is built from source today",
]


def pages():
    return sorted(SITE.rglob("*.html")) + [SITE / "llms.txt"]


def test_no_page_repeats_pre_release_platform_facts():
    found = [
        f"{p.relative_to(SITE)}: {phrase}"
        for p in pages()
        for phrase in STALE
        if phrase in p.read_text(encoding="utf-8")
    ]
    assert found == []


def test_comparison_pages_answer_first_with_all_three_platforms():
    for rel in ANSWER_FIRST:
        text = (SITE / rel).read_text(encoding="utf-8")
        after_h1 = text.split("</h1>", 1)[1]
        first = re.search(r"<p[^>]*>(.*?)</p>", after_h1, re.S).group(1)
        assert "UMBA DIVE" in first, rel
        assert "Mac, Windows and Linux" in first, rel


def test_home_page_identifies_source_version_without_claiming_public_release():
    text = (SITE / "index.html").read_text(encoding="utf-8")
    section = text.split('id="whats-new"', 1)[1].split("<h2", 1)[0]
    assert "v0.3.0" in text.split('id="whats-new"', 1)[1][:100]
    assert "Installer publication is pending" in section
    assert "releases" in section
    assert "releases/latest/download" not in text


def test_llms_txt_says_umbadive_is_not_macos_only():
    text = (SITE / "llms.txt").read_text(encoding="utf-8")
    assert "Mac, Windows and Linux" in text.split("\n\n", 2)[1]
    assert "not macOS only" in text


def image_sources(text):
    return set(re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', text)) | set(
        re.findall(r"!\[[^\]]*\]\(([^)\s]+)", text)
    )


def test_site_and_readme_use_umbadive_brand_imagery():
    home = image_sources((SITE / "index.html").read_text(encoding="utf-8"))
    readme = image_sources((ROOT / "README.md").read_text(encoding="utf-8"))
    for source in ("assets/umbadive-hero.png", "assets/umbadive-demo.gif"):
        assert source in home
        assert source in readme
    assert (SITE / "assets" / "umbadive-hero.png").is_file()
    assert (SITE / "assets" / "umbadive-demo.gif").is_file()
    assert (ROOT / "assets" / "umbadive-hero.png").is_file()
    assert (ROOT / "assets" / "umbadive-demo.gif").is_file()
    for stale in ("umbadive-readme-hero-light.png", "umbadive-readme-hero-dark.png"):
        assert not any(stale in source for source in home | readme)
        assert not (SITE / "assets" / stale).exists()
        assert not (ROOT / "assets" / stale).exists()
