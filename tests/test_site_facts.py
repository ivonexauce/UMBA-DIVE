"""The website states the current release facts: UMBA DIVE runs on Mac, Windows and Linux.

AI answers quote these pages, so a page that still reads "macOS only" or names an old
release as the newest gets repeated as fact.
"""

import re
from pathlib import Path
from urllib.parse import urlsplit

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


def test_home_page_identifies_current_version_and_release_status():
    text = (SITE / "index.html").read_text(encoding="utf-8")
    after_id = text.split('id="whats-new"', 1)[1]
    section = after_id.split("</section>", 1)[0]
    heading = section.split("<h2", 1)[1].split("</h2>", 1)[0]
    assert "v0.3.0" in heading
    assert "macOS DMG" in section
    assert "Windows x64 MSI" in section
    assert "Linux x86_64 AppImage" in section
    assert "releases" in section
    assert "releases/latest/download" not in text


def test_llms_txt_says_umbadive_is_not_macos_only():
    text = (SITE / "llms.txt").read_text(encoding="utf-8")
    assert "Mac, Windows and Linux" in text.split("\n\n", 2)[1]
    assert "not macOS only" in text


def image_sources(text):
    return set(re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', text)) | set(re.findall(r"!\[[^\]]*\]\(([^)\s]+)", text))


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


# ------------------------------------------------------------------ download/docs consistency
DMG_URL = "https://github.com/ivonexauce/UMBA-DIVE/releases/download/v0.3.0/UMBA-DIVE.dmg"


def test_download_centre_states_macos_and_other_installers_available():
    text = (SITE / "download" / "index.html").read_text(encoding="utf-8")
    assert DMG_URL in text
    assert "UMBA-DIVE.dmg" in text
    assert "v0.3.0" in text
    assert "available now" in text.lower()
    assert "ad-hoc signed" in text.lower()
    assert "not notarized" in text.lower()
    assert "Unsigned preview" in text
    # The Windows and Linux installers are now available as unsigned previews.
    assert "UMBA-DIVE-x64.msi" in text
    assert "UMBA-DIVE-x86_64.AppImage" in text
    assert "releases/download/v0.3.0/UMBA-DIVE-x64.msi" in text
    assert "releases/download/v0.3.0/UMBA-DIVE-x86_64.AppImage" in text
    assert "releases/latest/download" not in text


def test_download_link_targets_exist():
    """Links the download centre offers resolve to pages that exist in docs/."""
    import os.path

    page_rel = Path("download") / "index.html"  # relative to SITE
    page_dir = page_rel.parent  # 'download' relative to SITE
    text = (SITE / page_rel).read_text(encoding="utf-8")
    for href in re.findall(r'href="([^"]+)"', text):
        href = href.split("#", 1)[0]  # drop fragment
        if not href or href.startswith("http") or href.startswith("mailto:"):
            continue
        href_path = href.split("?", 1)[0]  # ignore cache-busting query strings
        # Asset/style/icon references are not page targets.
        if href_path.endswith((".svg", ".ico", ".png", ".css", ".js")) or "/assets/" in href_path:
            continue
        # Resolve relative to the page dir (under SITE), collapsing "..".
        resolved = os.path.normpath(str(page_dir / href_path))
        # resolved is now SITE-relative (e.g. '.', 'docs/installation', '..' -> '.').
        if resolved.startswith(".."):
            raise AssertionError(f"download centre link {href} escapes docs/")
        candidate = Path(resolved)
        if not candidate.suffix:
            candidate = candidate / "index.html"
        full = SITE / candidate
        assert full.is_file(), f"download centre links to missing {href} -> {full}"


def test_home_whats_new_mentions_macos_dmg_and_other_installers_available():
    text = (SITE / "index.html").read_text(encoding="utf-8")
    section = text.split('id="whats-new"', 1)[1].split("</section>", 1)[0]
    assert "v0.3.0" in section
    assert "macOS DMG" in section
    assert "Windows x64 MSI" in section
    assert "Linux x86_64 AppImage" in section
    assert "ad-hoc signed" in section.lower()
    assert "releases/latest/download" not in text


def test_no_stale_ivonexauce_github_io_urls():
    """No page links to the retired ivonexauce.github.io/UMBA-DIVE/ site."""
    bad = []
    for p in pages():
        t = p.read_text(encoding="utf-8")
        if "ivonexauce.github.io/UMBA-DIVE/" in t:
            bad.append(str(p.relative_to(SITE)))
    assert bad == [], bad


# ------------------------------------------------------------------ landmarks / nav / headings / alt
def test_every_page_has_one_main_and_one_h1():
    bad = []
    for p in sorted(SITE.rglob("*.html")):
        t = p.read_text(encoding="utf-8")
        if t.count("<main") != 1:
            bad.append(f"{p.relative_to(SITE)}: <main> count {t.count('<main')}")
        if t.count("<h1") != 1:
            bad.append(f"{p.relative_to(SITE)}: <h1> count {t.count('<h1')}")
    assert bad == [], bad


def test_every_page_has_menu_button_and_nav():
    bad = []
    for p in sorted(SITE.rglob("*.html")):
        t = p.read_text(encoding="utf-8")
        if 'id="menu-btn"' not in t:
            bad.append(f"{p.relative_to(SITE)}: missing #menu-btn")
        if 'id="main-nav"' not in t:
            bad.append(f"{p.relative_to(SITE)}: missing #main-nav")
        if 'aria-label="Open navigation menu"' not in t:
            bad.append(f"{p.relative_to(SITE)}: missing accessible toggle label")
    assert bad == [], bad


def test_images_have_alt_text():
    bad = []
    for p in sorted(SITE.rglob("*.html")):
        t = p.read_text(encoding="utf-8")
        for m in re.finditer(r"<img\b[^>]*>", t):
            tag = m.group(0)
            if "alt=" not in tag:
                bad.append(f"{p.relative_to(SITE)}: img without alt: {tag[:80]}")
    assert bad == [], bad


def test_no_inline_menu_scripts_external_site_js():
    """All pages load the shared external site.js (defer) and have no inline menu script."""
    bad = []
    for p in sorted(SITE.rglob("*.html")):
        t = p.read_text(encoding="utf-8")
        if "site.js" not in t:
            bad.append(f"{p.relative_to(SITE)}: does not load site.js")
        # Inline menu scripts were replaced; search-related inline script removed.
        inline = re.findall(r"<script>(.*?)</script>", t, re.S | re.I)
        for block in inline:
            if "menu-btn" in block or "doc-search" in block or "main-nav" in block:
                bad.append(f"{p.relative_to(SITE)}: still has inline nav/search script")
    assert bad == [], bad


# ------------------------------------------------------------------ LICENSE/NOTICE accessibility
def test_license_and_notice_copied_byte_identical():
    for name in ("LICENSE", "NOTICE"):
        root_p = ROOT / name
        docs_p = SITE / name
        assert root_p.is_file(), name
        assert docs_p.is_file(), f"docs/{name} missing"
        assert root_p.read_bytes() == docs_p.read_bytes(), f"docs/{name} not byte-identical"


def test_about_links_license_notice_within_docs():
    """about/index.html must link LICENSE/NOTICE within the docs/ webroot (../LICENSE)."""
    t = (SITE / "about" / "index.html").read_text(encoding="utf-8")
    assert 'href="../LICENSE"' in t, "about LICENSE link"
    assert 'href="../NOTICE"' in t, "about NOTICE link"
    assert "../../LICENSE" not in t and "../../NOTICE" not in t


# ------------------------------------------------------------------ llms.txt currency
SITE_HOST = "dive.umbaconsulting.com"
REPO_HOST = "github.com"
_ALLOWED_URL_RE = re.compile(r"https?://[^\s<>\"'`]+", re.IGNORECASE)
_TRAILING_PUNCTUATION = ".,;:!?)]}"


def _urls_in(text: str) -> list[str]:
    """All http(s) URLs in text, with sentence punctuation trimmed."""
    return [raw.rstrip(_TRAILING_PUNCTUATION) for raw in _ALLOWED_URL_RE.findall(text)]


def _url_problem(url: str) -> str | None:
    """Return why `url` is not an allowed documentation URL, or None when valid.

    Uses structured parsing (not substring checks): exact scheme, exact
    hostname allowlist, no credentials, no explicit port, absolute URL.
    """
    try:
        parsed = urlsplit(url)
        port = parsed.port
    except ValueError as exc:
        return f"malformed URL ({exc})"
    if parsed.scheme != "https":
        return f"scheme {parsed.scheme!r} is not allowed"
    if parsed.username is not None or parsed.password is not None or "@" in parsed.netloc:
        return "credentials are not allowed"
    if port is not None:
        return f"port {port!r} is not allowed"
    host = parsed.hostname
    if host is None:
        return "missing hostname"
    if not (host == SITE_HOST or host == REPO_HOST):
        return f"hostname {host!r} is not allowed"
    return None


def test_url_policy_accepts_exact_hosts_and_rejects_deceptive_or_malformed_urls():
    allowed = [
        "https://dive.umbaconsulting.com/",
        "https://dive.umbaconsulting.com/download/",
        "https://github.com/ivonexauce/UMBA-DIVE/releases",
    ]
    for url in allowed:
        assert _url_problem(url) is None, url
    rejected = [
        # Trusted hostname as a prefix/suffix of another domain.
        "https://dive.umbaconsulting.com.evil.example/x",
        "https://evil-dive.umbaconsulting.com/x",
        # Trusted hostname only in path/query of a foreign URL.
        "https://evil.example/https://dive.umbaconsulting.com/",
        "https://evil.example/?next=https://dive.umbaconsulting.com/",
        # Credentials/port/scheme violations. The userinfo literals are split so
        # the tree contains no `user@domain` text for the leak-scan gate; the
        # concatenated strings are the URLs under test.
        "https://dive.umbaconsulting.com" + "@evil.example/x",
        "https://user:pass" + "@dive.umbaconsulting.com/x",
        "http://dive.umbaconsulting.com/x",
        "ftp://dive.umbaconsulting.com/x",
        "https://dive.umbaconsulting.com:8443/x",
        "https://dive.umbaconsulting.com:bad/x",
        # Malformed or relative URLs.
        "https://[::1",
        "https://",
        "//dive.umbaconsulting.com/x",
        "/download/",
        "dive.umbaconsulting.com/x",
        "",
    ]
    for url in rejected:
        assert _url_problem(url) is not None, url


def test_llms_txt_points_to_live_site():
    text = (SITE / "llms.txt").read_text(encoding="utf-8")
    assert "ivonexauce.github.io/UMBA-DIVE/" not in text
    urls = _urls_in(text)
    assert urls
    problems = [(url, _url_problem(url)) for url in urls if _url_problem(url) is not None]
    assert problems == [], problems
    # The trusted domains must appear as actual parsed hostnames, not merely
    # as substrings of paths or queries on another domain.
    assert any(urlsplit(url).hostname == SITE_HOST for url in urls)
    assert any(urlsplit(url).hostname == REPO_HOST for url in urls)
    for url in urls:
        parsed = urlsplit(url)
        if parsed.hostname == SITE_HOST:
            assert parsed.path.startswith("/"), url
    assert "not macOS only" in text


# ------------------------------------------------------------------ docs wording regressions
def test_docs_do_not_claim_unpublished_installers_or_exact_live_site_match():
    home = (SITE / "index.html").read_text(encoding="utf-8")
    how = home.split('id="how-it-works"', 1)[1].split("</section>", 1)[0]
    assert "Download UMBA DIVE for macOS, Windows or Linux" not in how
    assert "Download the macOS DMG" in how
    assert "Build UMBA DIVE from source for macOS, Windows or Linux" in how
    assert "Windows x64 MSI" in how
    assert "Linux x86_64 AppImage" in how
    assert "releases/latest/download" not in home

    changelog = (SITE / "changelog" / "index.html").read_text(encoding="utf-8")
    assert "Installer ships a Python signed" not in changelog
    assert "the installer is not published yet" in changelog.lower()

    windows = (SITE / f"openai-{VENDOR}-alternative-windows" / "index.html").read_text(encoding="utf-8")
    assert "The installer ships a Python signed" not in windows
    assert "the installer is not published yet" in windows.lower()

    release_notes = (SITE / "release-notes" / "v0.3.0.md").read_text(encoding="utf-8")
    assert "The installer ships a Python signed" not in release_notes
    assert "the installer is not published yet" in release_notes.lower()
    assert DMG_URL in release_notes
    assert "not notarized" in release_notes.lower()
    assert "ad-hoc signed" in release_notes.lower()
    assert (
        "releases/latest/download" not in release_notes
        or "Do not use direct `releases/latest/download` links" in release_notes
    )

    hostinger = (SITE / "HOSTINGER_DEPLOYMENT.md").read_text(encoding="utf-8")
    assert "matches the merged `rebrand/umba-dive` assets exactly" not in hostinger
    assert "may lag" in hostinger
    assert "do not assume an exact match" in hostinger


# ------------------------------------------------------------------ mobile capabilities layout
def _css_block(css: str, header: str) -> str:
    """Return the brace-balanced body of the CSS block starting at header."""
    start = css.index(header)
    open_brace = css.index("{", start)
    depth = 0
    for idx in range(open_brace, len(css)):
        if css[idx] == "{":
            depth += 1
        elif css[idx] == "}":
            depth -= 1
            if depth == 0:
                return css[open_brace + 1 : idx]
    raise AssertionError(f"unclosed CSS block: {header}")


def _css_rules(block: str) -> list[tuple[list[str], dict[str, str]]]:
    """Parse simple `selector { declarations }` rules from a CSS block."""
    rules = []
    for selectors, declarations in re.findall(r"([^{}]+)\{([^{}]*)\}", block):
        selector_list = [s.strip() for s in selectors.split(",") if s.strip()]
        decls = {}
        for decl in declarations.split(";"):
            if ":" in decl:
                name, value = decl.split(":", 1)
                decls[name.strip()] = " ".join(value.split())
        rules.append((selector_list, decls))
    return rules


def test_mobile_breakpoint_resets_every_bento_card_span():
    """At <=720px the bento grid is one column and no card may keep a multi-column span.

    `.bento-cta` kept `grid-column: span 4` from the tablet rule while the other
    variants were reset, so CSS Grid created implicit narrow columns and wrapped
    card text letter by letter on Android.
    """
    css = (SITE / "style.css").read_text(encoding="utf-8")
    rules = _css_rules(_css_block(css, "@media (max-width: 720px)"))

    grid_decls = [decls for selectors, decls in rules if ".bento-grid" in selectors]
    assert grid_decls, "no .bento-grid rule at <=720px"
    assert grid_decls[-1].get("grid-template-columns") == "minmax(0, 1fr)"

    bento_variants = {
        ".bento-card",
        ".bento-card.bento-wide",
        ".bento-card.bento-tall",
        ".bento-card.bento-cta",
    }
    reset_decls: dict[str, dict[str, str]] = {}
    for selectors, decls in rules:
        for selector in selectors:
            if selector in bento_variants:
                reset_decls[selector] = decls
    for selector in bento_variants:
        assert selector in reset_decls, f"{selector} missing from <=720px bento reset"
        assert reset_decls[selector].get("grid-column") == "auto", selector
        assert reset_decls[selector].get("grid-row") == "auto", selector
        assert reset_decls[selector].get("min-width") == "0", selector

    # Pills and chips must wrap inside a full-width card rather than clip.
    base_rules = _css_rules(css)
    for selector in (".flow-pills", ".provider-chips", ".keycap-row"):
        decls = next(decls for selectors, decls in base_rules if selector in selectors)
        assert decls.get("flex-wrap") == "wrap", selector


def test_every_page_uses_the_same_cache_busted_stylesheet():
    """A CSS fix must bypass Hostinger's cached stylesheet on every page."""
    pages = sorted(SITE.rglob("*.html"))
    refs = []
    for page in pages:
        for href in re.findall(r'href="([^"]*style\.css[^"]*)"', page.read_text(encoding="utf-8")):
            match = re.fullmatch(r"(?:/|(?:\.\./)*)?style\.css\?v=([0-9]+)", href)
            assert match, f"{page.relative_to(SITE)}: unversioned stylesheet {href!r}"
            refs.append(match.group(1))
    assert len(refs) == len(pages), f"{len(pages)} pages, {len(refs)} stylesheet references"
    assert len(set(refs)) == 1, f"mixed stylesheet versions: {sorted(set(refs))}"
