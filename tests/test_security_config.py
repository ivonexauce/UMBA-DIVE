"""Security configuration validation for PR #7 remediation.

Covers: Dependabot alerts/security updates (config file preserved), Hostinger-compatible
.htaccess with ErrorDocument 404 + security headers, release workflow using the
deterministic per-platform SBOM generator (not the broken dependency-graph API),
mandatory artifact validation, draft-only gating, and behavioral coverage of the
CodeQL path-traversal/URL-substring fixes.
"""

from __future__ import annotations

import http.client
import importlib.util
import json
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
WORKFLOWS = ROOT / ".github" / "workflows"


def test_dependabot_yml_preserved_weekly():
    """The weekly Dependabot config must be preserved (not rewritten to a cadence we can't verify)."""
    cfg = ROOT / ".github" / "dependabot.yml"
    assert cfg.is_file(), ".github/dependabot.yml missing"
    text = cfg.read_text(encoding="utf-8")
    assert "package-ecosystem: github-actions" in text
    assert "package-ecosystem: pip" in text
    assert "package-ecosystem: cargo" in text
    assert "interval: weekly" in text


def test_htaccess_exists_with_error_document_and_headers():
    ht = DOCS / ".htaccess"
    assert ht.is_file(), "docs/.htaccess missing"
    text = ht.read_text(encoding="utf-8")
    assert "ErrorDocument 404 /404.html" in text
    assert "Strict-Transport-Security" in text
    assert "X-Content-Type-Options" in text
    assert "X-Frame-Options" in text
    assert "Referrer-Policy" in text
    assert "Permissions-Policy" in text
    assert "Content-Security-Policy" in text
    assert "frame-ancestors" in text
    # Inline styles must remain compatible under the CSP.
    assert "style-src 'self' 'unsafe-inline'" in text
    assert "script-src 'self'" in text
    # HTML revalidates so versioned asset URLs are picked up immediately.
    assert 'Header set Cache-Control "no-cache, must-revalidate"' in text


def test_404_html_uses_root_absolute_urls():
    """404.html must resolve from nested missing paths: root-absolute assets/links."""
    t = (DOCS / "404.html").read_text(encoding="utf-8")
    for root_abs in (
        'href="/style.css?v=',
        'src="/site.js?v=',
        'href="/download/"',
        'href="/docs/"',
        'href="/favicon.svg"',
    ):
        assert root_abs in t, root_abs
    # No relative ./ assets that break from nested paths.
    assert 'href="./' not in t
    assert 'src="./' not in t


def test_release_uses_sbom_generator_not_dependency_graph_api():
    wf = (WORKFLOWS / "release.yml").read_text(encoding="utf-8")
    # The broken gh api dependency-graph/sbom call must be gone.
    assert "dependency-graph/sbom" not in wf
    assert "generate_sbom.py" in wf
    assert "python3 scripts/ci/generate_sbom.py" in wf
    # One explicitly versioned SPDX document per platform, all generated before
    # release_files.py validates and the draft is created.
    for platform in ("macos", "linux", "windows"):
        sbom = f"dist/umbadive-sbom-{platform}.spdx.json"
        line = f'python3 scripts/ci/generate_sbom.py {platform} {sbom} --version "$version"'
        assert line in wf, line
        assert wf.index(line) < wf.index("python3 scripts/ci/release_files.py dist")
    assert 'version="${TAG#v}"' in wf


def test_release_validates_artifacts_before_draft():
    wf = (WORKFLOWS / "release.yml").read_text(encoding="utf-8")
    job = wf.split("\n  release:\n", 1)[1]
    assert "python3 scripts/ci/release_files.py dist" in job
    # release_files check must come before provenance attestation and draft upload.
    check = job.index("python3 scripts/ci/release_files.py dist")
    assert check < job.index("subject-path: dist/*")
    assert check < job.index('gh release upload "$TAG" dist/*')
    assert check < job.index('gh release create "$TAG" dist/*')
    # Draft only: never publishes.
    assert "--draft" in job
    assert "already published; not uploading" in job


def test_release_has_distribution_readiness_gate():
    wf = (WORKFLOWS / "release.yml").read_text(encoding="utf-8")
    assert "Signing / notarization / distribution readiness gate" in wf
    assert "DRAFT ONLY" in wf
    assert "not published" in wf
    for platform in ("macos", "linux", "windows"):
        assert f"umbadive-sbom-{platform}.spdx.json" in wf


def test_scorecard_aims_at_default_branch_only():
    wf = (WORKFLOWS / "scorecard.yml").read_text(encoding="utf-8")
    assert "branches: [main]" in wf
    # workflow_dispatch allows on-demand re-runs for the default branch.
    assert "workflow_dispatch:" in wf
    # Must not target rebrand/umba-dive or attempt to change the default branch.
    assert "rebrand/umba-dive" not in wf


def _http_get(gh, path: str) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", gh.port, timeout=5)
    try:
        conn.request("GET", path)
        response = conn.getresponse()
        return response.status, response.read()
    finally:
        conn.close()


def test_codeql_path_traversal_finding_is_fixed_behaviorally(tmp_path):
    """The py/path-injection alerts in tests/fake_github.py are fixed.

    The handler serves only exact (tag, name) keys discovered by scanning the
    feed root. Traversal/encoded/absolute request paths return 404 while the
    exact fixture file (written after server startup) is served normally.
    """
    spec = importlib.util.spec_from_file_location("fake_github", ROOT / "tests" / "fake_github.py")
    fake = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fake)

    feed = tmp_path / "feed"
    feed.mkdir()
    prefix = f"/{fake.REPO}/releases/download/"
    with fake.FakeGitHub(feed) as gh:
        # The release is written after the server starts, as test_update.py does.
        fake.write_release(feed, "0.3.0", {"macos-arm64": b"payload"}, None)
        exact = prefix + "v0.3.0/" + fake.NAMES["macos-arm64"]
        assert _http_get(gh, exact) == (200, b"payload")
        for suffix in (
            "v0.3.0/../UMBA-DIVE.dmg",
            "v0.3.0/%2e%2e/UMBA-DIVE.dmg",
            "v0.3.0/..%2f..%2fetc%2fpasswd",
            "v0.3.0/a%2fb",
            "v0.3.0/a\\b",
            "v0.3.0//etc/passwd",
            "%2e%2e/%2e%2e/etc/passwd",
            "v9.9.9/UMBA-DIVE.dmg",
        ):
            status, _ = _http_get(gh, prefix + suffix)
            assert status == 404, suffix


def test_codeql_url_substring_finding_is_fixed_behaviorally():
    """The py/incomplete-url-substring-sanitization alert is fixed.

    URLs are extracted and parsed, and hostnames are compared by exact
    equality against the allowlist. Trusted hostnames embedded in a path or as
    a prefix/suffix of another domain are rejected.
    """
    spec = importlib.util.spec_from_file_location("site_facts_tests", ROOT / "tests" / "test_site_facts.py")
    site_facts = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(site_facts)

    text = (DOCS / "llms.txt").read_text(encoding="utf-8")
    urls = site_facts._urls_in(text)
    assert urls
    assert [(url, site_facts._url_problem(url)) for url in urls if site_facts._url_problem(url) is not None] == []
    parsed = [urlsplit(url) for url in urls]
    assert any(parsed_url.hostname == site_facts.SITE_HOST for parsed_url in parsed)
    assert any(parsed_url.hostname == site_facts.REPO_HOST for parsed_url in parsed)
    for deceptive in (
        "https://dive.umbaconsulting.com.evil.example/x",
        "https://evil-dive.umbaconsulting.com/x",
        "https://evil.example/?next=https://dive.umbaconsulting.com/",
        "https://dive.umbaconsulting.com" + "@evil.example/x",  # split: leak-scan gate
        "https://dive.umbaconsulting.com:8443/x",
        "http://dive.umbaconsulting.com/x",
    ):
        assert site_facts._url_problem(deceptive) is not None, deceptive


def test_sbom_generator_is_offline_stdlib_only():
    import ast

    source = (ROOT / "scripts" / "ci" / "generate_sbom.py").read_text(encoding="utf-8")
    modules: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module.split(".")[0])
    assert not modules & {"urllib", "http", "socket", "requests", "httpx"}
    assert {"json", "re", "sys", "tomllib", "pathlib"} <= modules


def test_sbom_generation_is_deterministic_and_valid(tmp_path):
    """Generate the SBOM twice from identical input and confirm byte-identical,
    structurally valid SPDX 2.3 output with the corrected envelope/package keys."""
    spec = importlib.util.spec_from_file_location("generate_sbom", ROOT / "scripts" / "ci" / "generate_sbom.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    out_a = tmp_path / "a" / "umbadive-sbom-macos.spdx.json"
    out_b = tmp_path / "b" / "umbadive-sbom-macos.spdx.json"
    assert module.main(["generate_sbom.py", "macos", str(out_a), "--version", "0.3.0"]) == 0
    assert module.main(["generate_sbom.py", "macos", str(out_b), "--version", "0.3.0"]) == 0

    # Reproducible: identical inputs produce identical bytes.
    assert out_a.read_bytes() == out_b.read_bytes()

    doc = json.loads(out_a.read_text())
    assert doc["spdxVersion"] == "SPDX-2.3"
    assert doc["dataLicense"] == "CC0-1.0"
    assert doc["SPDXID"] == "SPDXRef-DOCUMENT"
    assert doc["name"] == "umbadive-macos-sbom"
    assert doc["documentNamespace"].endswith("/macos/v0.3.0")
    assert "documentName" not in doc
    assert doc["creationInfo"]["created"] == "1970-01-01T00:00:00Z"
    assert doc["creationInfo"]["creators"]
    assert isinstance(doc["packages"], list) and len(doc["packages"]) > 0
    assert isinstance(doc["relationships"], list) and doc["relationships"]
    for pkg in doc["packages"]:
        assert pkg["SPDXID"].startswith("SPDXRef-Package-")
        assert pkg["name"] and pkg["versionInfo"]
        assert pkg["filesAnalyzed"] is False
        assert "licenseInfoFromFiles" not in pkg
        assert pkg["licenseConcluded"] and pkg["licenseDeclared"]
        assert pkg["downloadLocation"]
        assert pkg["copyrightText"] == "NOASSERTION"
        assert "packageName" not in pkg and "packageVersion" not in pkg
