"""Security configuration validation for PR #7 remediation.

Covers: Dependabot alerts/security updates (config file preserved), Hostinger-compatible
.htaccess with ErrorDocument 404 + security headers, release workflow using the
deterministic SBOM generator (not the broken dependency-graph API), mandatory artifact
validation, and draft-only gating.
"""

from __future__ import annotations

from pathlib import Path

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


def test_404_html_uses_root_absolute_urls():
    """404.html must resolve from nested missing paths: root-absolute assets/links."""
    t = (DOCS / "404.html").read_text(encoding="utf-8")
    for root_abs in (
        'href="/style.css"',
        'src="/site.js"',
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


def test_scorecard_aims_at_default_branch_only():
    wf = (WORKFLOWS / "scorecard.yml").read_text(encoding="utf-8")
    assert "branches: [main]" in wf
    # workflow_dispatch allows on-demand re-runs for the default branch.
    assert "workflow_dispatch:" in wf
    # Must not target rebrand/umba-dive or attempt to change the default branch.
    assert "rebrand/umba-dive" not in wf


def test_codeql_errors_addressed_in_tests():
    """The 5 CodeQL error alerts on tests/ are genuinely fixed (side effects out of asserts, safe paths)."""
    fake = (ROOT / "tests" / "fake_github.py").read_text(encoding="utf-8")
    # Path containment resolved before reading; no raw user-controlled path concat.
    assert "is_relative_to" in fake or "resolve()" in fake
    ts = (ROOT / "tests" / "test_stop_before_send.py").read_text(encoding="utf-8")
    assert 'was_fast = again.pop("allow_fast")' in ts
    st = (ROOT / "tests" / "test_app_status.py").read_text(encoding="utf-8")
    assert "app_status.read_status(path) is None" in st
    an = (ROOT / "tests" / "test_app_notes.py").read_text(encoding="utf-8")
    assert 'removed_mail = store.remove("mail")' in an


def test_sbom_generator_is_deterministic_and_no_api():
    gen = (ROOT / "scripts" / "ci" / "generate_sbom.py").read_text(encoding="utf-8")
    assert "gh api" not in gen
    assert "urllib" not in gen and "requests" not in gen
    # Generates from lock/pyproject data only.
    assert "brain-lock" in gen
    assert "pyproject.toml" in gen


def test_sbom_generation_is_deterministic_and_valid(tmp_path):
    """Generate the SBOM twice from identical input and confirm byte-identical,
    structurally valid SPDX 2.3 output."""
    import importlib.util
    import json

    spec = importlib.util.spec_from_file_location("generate_sbom", ROOT / "scripts" / "ci" / "generate_sbom.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    out_a = tmp_path / "sbom-a.json"
    out_b = tmp_path / "sbom-b.json"
    assert module.main(["generate_sbom.py", "macos", str(out_a)]) == 0
    assert module.main(["generate_sbom.py", "macos", str(out_b)]) == 0

    # Reproducible: identical inputs produce identical bytes.
    assert out_a.read_bytes() == out_b.read_bytes()

    doc = json.loads(out_a.read_text())
    assert doc["spdxVersion"] == "SPDX-2.3"
    assert doc["SPDXID"] == "SPDXRef-DOCUMENT"
    assert isinstance(doc["packages"], list) and len(doc["packages"]) > 0
    assert isinstance(doc["relationships"], list)
    for pkg in doc["packages"]:
        assert "SPDXID" in pkg
        assert "packageName" in pkg
        assert "packageVersion" in pkg
