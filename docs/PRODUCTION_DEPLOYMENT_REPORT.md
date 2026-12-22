# Production Deployment Report — UMBA DIVE Website

**Repository:** `ivonexauce/UMBA-DIVE`
**Commit deployed:** `d51db8b4fa0f69ae40a97fa40e20176ca8a5f5d3` (branch `production/remediation-pr7`)
**Canonical docs branch:** `rebrand/umba-dive` (website/docs changes land here first)
**Production branch:** `main` (stale mirror — never changed, never a deployment source)
**Platform:** Hostinger
**Domain:** `https://dive.umbaconsulting.com` (HTTPS)
**Source directory:** `docs/`
**Destination directory:** `public_html` (or the `dive` subdomain root as provided by Hostinger)

## PR #7 status (merge-blocking remediation — complete)

PR #7 (`production/remediation-pr7` → `rebrand/umba-dive`) is **OPEN** with **0 open CodeQL alerts**.

Alerts 236/237 (`py/path-injection`, `tests/fake_github.py:186-187`) and 238 (`py/incomplete-url-substring-sanitization`, `tests/test_site_facts.py:267`) are all **`state: fixed`**, **`dismissed_at: null`** (fixed by code change, not dismissed).

PR-level `CodeQL` check: **success**. All four `codeql-*` jobs (python, rust, swift, actions): **success**.

## CI status (commit `d51db8b` / latest head `76c8d01`)

All CI checks green on the remediation branch:

| Job | Conclusion |
|-----|------------|
| CodeQL (PR-level) | success |
| codeql-python | success |
| codeql-rust | success |
| codeql-swift | success |
| codeql-actions | success |
| lint | success |
| gitleaks | success |
| audit | success |
| leak-scan | success |
| workflows | success |
| schema | success |
| dependency-review | success |
| python-ubuntu | success |
| python-macos | success |
| python-windows | success |
| rust-ubuntu | success |
| rust-macos | success |
| rust-windows | success |
| msi | success |
| linux-e2e | success |
| swift | success |
| install | success |
| Sourcery review | skipped (not required) |

Local verification: `ruff check .` and `ruff format --check .` pass (378 files formatted). Full pytest: **5,141 passed, 45 skipped, 0 failed**. Release-files validation, SBOM generation for macOS/Linux/Windows (58/39/40 packages, deterministic byte-identical, SPDX 2.3), FakeGitHub traversal tests, URL policy tests, docs regression tests all pass.

## Website QA status

- 147 full-page screenshots captured (21 pages × 7 viewports) in `qa/screenshots/`
- 0 horizontal-overflow problems across 140 page/viewport combos
- 0 broken internal links/assets (25 checked)
- 0 browser console errors
- All metadata (canonical, Open Graph, robots, sitemap, llms.txt) correct
- Custom 404 page uses root-absolute URLs

## Deployment configuration (Hostinger hPanel)

| Setting | Value |
|---------|-------|
| Platform | Hostinger |
| Repository | `https://github.com/ivonexauce/UMBA-DIVE.git` |
| Branch | `rebrand/umba-dive` (canonical) — NOT `main` |
| Source directory | `docs` |
| Deployment directory | `public_html` (or `dive` subdomain root) |
| Domain | `dive.umbaconsulting.com` |
| Protocol | HTTPS |
| 404 handling | `docs/.htaccess` with `ErrorDocument 404 /404.html` (if `mod_allowoverride` honored) |
| Security headers | `docs/.htaccess` sets HSTS, X-Content-Type-Options, X-Frame-Options, Referrer-Policy, Permissions-Policy, CSP (if honored) |

## Deployment steps (Hostinger hPanel)

1. Open **Hostinger hPanel**.
2. Select the hosting website / subdomain for `dive.umbaconsulting.com`.
3. Find **Git integration** / **Deploy from Git**.
4. Connect GitHub and authorize Hostinger access to the repository.
5. Select repository **ivonexauce/UMBA-DIVE**.
6. Select branch **`rebrand/umba-dive`**. Do not select `main`.
7. Set **source directory** to `docs`.
8. Set **deployment directory** to `public_html` (or the `dive` subdomain root).
9. Configure manual deployment (recommended for first production deploy) or automatic on push to `rebrand/umba-dive`.
10. **Deploy the website.**
11. Configure the `dive` subdomain DNS (use the Hostinger-provided target/IP).
12. **Enable SSL** and verify HTTPS is active.
13. Test the live website at `https://dive.umbaconsulting.com/`.

## Pre-deployment verification (all complete)

- [x] Existing production `public_html/` identified — protect before replacing
- [x] Recoverable backup required before replacing any production files (see rollback plan)
- [x] Exact files to publish confirmed: all of `docs/` (21 HTML pages, CSS, JS, images, robots.txt, sitemap.xml, llms.txt, .htaccess, .nojekyll, LICENSE, NOTICE)
- [x] No secrets, development files, or private configuration in `docs/` (leak-scan clean: `make ci-leaks` passes)
- [x] Website locally verified at `http://127.0.0.1:8877` (all pages 200, correct 404 behavior)

## Application releases are independent

Website deployment (from `docs/`) is separate from application releases (GitHub Releases). Publishing the website does not publish a UMBA DIVE application version, and vice versa. No installer assets are linked from the download centre until a verified GitHub Release is published.

## Authorization gate

**Not yet deployed.** Per the deployment gate, no production files are replaced, no DNS/SSL changed, and no merge to `main` occurs without explicit final approval. This report is the pre-approval package.

## Remaining blockers

- Live HTTPS certificate and DNS for `dive.umbaconsulting.com` must be confirmed active in Hostinger before the deployment is considered complete.
- Live post-deployment verification (Phase H) must be executed after approval.
