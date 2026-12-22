# Hostinger deployment — UMBA DIVE website

Production domain: **https://dive.umbaconsulting.com**  
GitHub repository: **https://github.com/ivonexauce/UMBA-DIVE**  
Canonical development branch: **rebrand/umba-dive** (all website/docs changes land here first)  
Default branch: **main** (stale mirror — never changed, never a deployment source)

## Branch status (verified)

- `rebrand/umba-dive` is the canonical, actively developed branch. It is **33 commits ahead** of `main` and **0 behind**; 70 files differ (README, docs/index.html, docs/style.css, and the docs/ pages).
- `main` is the GitHub default branch but is a stale mirror. It is **not** the production source after PR #4 was merged into `rebrand/umba-dive`. Do not treat `main` as production.
- Do not merge `rebrand/umba-dive` into `main`, do not change the default branch, and do not delete branches. Branch changes are out of scope for this deployment runbook.
- No branch protection or rulesets exist on either branch.

## Deployment source

Deploy the **`docs/` directory** of **`rebrand/umba-dive`** as the website document root. The live host may lag the merged `rebrand/umba-dive` assets, so do not assume an exact match: prior live audits can describe an older deployment. The public site is intended to serve the same `docs/` files that live in this repository branch, but verify the deployed pages against the branch after each deployment.

**2026-12-22 note:** PR #12 was squash-merged into `rebrand/umba-dive` as `f37dfc5` at `2026-12-22T13:11:42Z`, and production was uploaded at `13:18:22 GMT`; the live HTML/CSS/JS matched that tree exactly. The cache-busting fix for the resulting stale-stylesheet incident is PR #13 (`fix/stale-css-cache-busting`) and is documented in `docs/PRODUCTION_VISUAL_REGRESSION_REPORT.md`. It must be merged, deployed and the CDN purged before the old `style.css` cache expires.

```
GitHub: ivonexauce/UMBA-DIVE  (branch rebrand/umba-dive)
  |
  | Source directory: docs/
Hostinger hPanel (Git integration / Deploy from Git)
  |
  | Deployment directory: public_html (or the dive subdomain root)
  |
https://dive.umbaconsulting.com
```

## Before you deploy

- Work on `rebrand/umba-dive` only. Do not push directly to `main`.
- Do not change `umbaconsulting.com` DNS records or email configuration. Configure only the `dive` subdomain.
- Do not invent a DNS target or IP address; use the actual value provided by Hostinger.
- Review the website on a preview/staging deployment before production.
- Do not alter production hosting (no hPanel branch/root changes, no DNS/SSL changes) unless a deployment has been reviewed and approved.
- Keep application releases (GitHub Releases, installers) independent of website deployment.

## Deployment steps (Hostinger hPanel)

1. Open **Hostinger hPanel**.
2. Select the relevant hosting website / subdomain for `dive.umbaconsulting.com`.
3. Find **Git integration** or **Deploy from Git**.
4. Connect GitHub and authorize Hostinger to access the repository.
5. Select repository **ivonexauce/UMBA-DIVE**.
6. Select branch **rebrand/umba-dive** (canonical). Do not select `main`.
7. Set **source directory** to `docs`.
8. Set **deployment directory** to `public_html` (or the `dive` subdomain root as provided by Hostinger).
9. Configure manual deployment, or automatic deployment on push to `rebrand/umba-dive` if supported.
10. **Deploy the website.**
11. Configure the `dive` subdomain in DNS (use the Hostinger-provided target/IP).
12. **Enable SSL** and verify HTTPS is active.
13. **Test the live website** at https://dive.umbaconsulting.com/.

## Custom 404 (Hostinger-compatible)

- The live host returns a generic Hostinger 404 ("This Page Does Not Exist", ~4.5 KB) for unknown paths, not `docs/404.html`. Hostinger serves its own default 404 unless the hosting plan lets you set `ErrorDocument`.
- `docs/404.html` is the site's custom 404 page and is included in the deployed `docs/` tree. All of its asset and navigation URLs are root-absolute (`/favicon.svg`, `/style.css`, `/download/`, `/docs/`, `/assets/...`, `/site.js`) so they resolve from any nested missing path.
- To make Hostinger serve `docs/404.html` instead of its generic page, add `docs/.htaccess` (included in this repo) with:

```
ErrorDocument 404 /404.html
```

  Deploy `.htaccess` together with `docs/` and confirm `mod_rewrite`/`mod_allowoverride` is enabled on the hosting plan. If Hostinger does not honor `ErrorDocument` on this plan, the generic 404 remains; do not alter production hosting to work around it — document the limitation instead.

## Security headers (Hostinger-compatible)

Live audit (prior) found **no HSTS / X-Frame-Options / Referrer-Policy / Permissions-Policy / CSP** on the live host (only `upgrade-insecure-requests`). Deploy `docs/.htaccess` (included in this repo) which sets, via `<IfModule mod_headers.c>`:

- `Strict-Transport-Security: max-age=31536000; includeSubDomains`
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=()`
- `Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'; upgrade-insecure-requests`

`style-src 'self' 'unsafe-inline'` preserves inline styles used by the pages; `script-src 'self'` requires all JavaScript to be external (all 21 pages load the shared `/site.js` with `defer`, no inline scripts).

If Hostinger does not honor `<IfModule mod_headers.c>` on this plan, headers are not applied; verify after deployment and document any limitation. Do not alter production hosting to force headers.

## Asset cache busting and CDN purge (required after CSS/JS changes)

Hostinger's CDN serves static files with `Cache-Control: public, max-age=604800` (7 days). Because `style.css` and `site.js` keep the same URL across deployments, a returning visitor can keep an old stylesheet for up to a week after a redesign. The new HTML then renders with old CSS — exposed skip link, broken hero layout, concatenated metadata and oversized inline SVG icons. This exact failure happened after the 2026-12-22 deployment (see `docs/PRODUCTION_VISUAL_REGRESSION_REPORT.md`).

- Every page loads `style.css?v=<first 12 hex of SHA-256>` and `site.js?v=<first 12 hex of SHA-256>`.
- Hostinger CDN includes the query string in its cache key, so a new `?v=` value forces a fresh fetch from origin even while the old URL remains cached.
- `docs/.htaccess` also sets `Cache-Control: no-cache, must-revalidate` on HTML so pages revalidate and pick up the current asset versions.
- After changing `docs/style.css` or `docs/site.js`, recompute both hashes and update all HTML pages before deploying:

```
CSS_V=$(shasum -a 256 docs/style.css | cut -c1-12)
JS_V=$(shasum -a 256 docs/site.js | cut -c1-12)
python3 - <<PY
from pathlib import Path
import re
css_v, js_v = "$CSS_V", "$JS_V"
for p in Path("docs").rglob("*.html"):
    t = p.read_text(encoding="utf-8")
    t = re.sub(r'(href="(?:\.\./|\./|/)?style\.css)(?:\?v=[0-9a-f]+)?"', rf'\1?v={css_v}"', t)
    t = re.sub(r'(src="(?:\.\./|\./|/)?site\.js)(?:\?v=[0-9a-f]+)?"', rf'\1?v={js_v}"', t)
    p.write_text(t, encoding="utf-8")
PY
```

`tests/test_site_facts.py::test_static_asset_urls_are_cache_busted_to_current_content` fails if a page points at an outdated version, so run pytest before deploying. `.gitattributes` pins `docs/style.css` and `docs/site.js` to LF line endings so their raw-byte hashes are identical on Windows, macOS and Linux.

### After uploading to Hostinger

1. Upload the full contents of `docs/` to `public_html`, overwriting existing files (including `style.css`, `site.js`, `.htaccess`, all HTML pages, and `assets/`).
2. Purge Hostinger CDN cache in hPanel (Websites → Manage → Performance → CDN → Purge/Clear cache). If LiteSpeed Cache is enabled, purge that too.
3. Verify the live page references the new versions and serves the matching bytes:

```
curl -s https://dive.umbaconsulting.com/ | grep -o 'style.css?v=[0-9a-f]*'
curl -s https://dive.umbaconsulting.com/style.css?v=$(shasum -a 256 docs/style.css | cut -c1-12) | shasum -a 256
shasum -a 256 docs/style.css
```

4. Open the site in a private window, or hard-refresh once (`Cmd+Shift+R` / `Ctrl+Shift+R`) to clear any pre-deploy HTML cached in the owner's browser. New HTML automatically bypasses old CSS/JS caches via the versioned URLs.
5. Confirm the live pages match the approved local build at 390, 430, 768, 1440 and 1920px.

## Verification checklist

- [ ] Homepage loads at https://dive.umbaconsulting.com/
- [ ] Download centre loads at https://dive.umbaconsulting.com/download/
- [ ] Documentation portal loads at https://dive.umbaconsulting.com/docs/
- [ ] Changelog, security, support and about pages load
- [ ] Custom 404 (`docs/404.html`) served for unknown paths (or generic Hostinger 404 documented)
- [ ] Security headers present (HSTS, X-Content-Type-Options, X-Frame-Options, Referrer-Policy, Permissions-Policy, CSP) — if `.htaccess` is honored
- [ ] Mobile navigation opens and closes
- [ ] All internal links resolve (no 404s)
- [ ] External links (GitHub, upstream Freefall) open correctly
- [ ] Images and GIFs load (logo, hero, screenshots)
- [ ] HTTPS is active and the certificate is valid
- [ ] `robots.txt` and `sitemap.xml` are accessible

## Keeping application releases independent

Website deployment (from `docs/`) is separate from application releases (GitHub Releases). Publishing a new website does not publish a new UMBA DIVE application version, and vice versa.

## Safe sync proposal for `main`

`main` is 33 commits behind `rebrand/umba-dive` and 0 ahead, with 70 differing files. To bring `main` in line with the canonical branch without changing the default branch:

1. Review the diff: `git diff main..rebrand/umba-dive --stat` (70 files).
2. On a throwaway branch (not `main`), merge `rebrand/umba-dive` and run the full test suite plus the local preview server.
3. Only after review, fast-forward `main` to `rebrand/umba-dive` **via a maintainer-approved merge**, not by force-push.
4. Never force-push `main`, never delete `main`, never change the default branch.
5. After sync, redeploy `docs/` from whichever branch is the verified production source.

This sync is optional; deployment from `rebrand/umba-dive` works without syncing `main`.

## Troubleshooting

- **Site shows old content:** confirm the deployed branch is `rebrand/umba-dive` (not `main`) and the source directory is `docs`. If production was deployed from a reviewed PR branch before merge, record the deployed commit and merge the PR so the branch is traceable.
- **New HTML looks unstyled or shows a giant shield/icon:** the visitor's browser or CDN edge is serving an old cached `style.css`. Confirm the live HTML references `style.css?v=<current hash>` and purge Hostinger CDN cache. The versioned URL bypasses the old 7-day cache; see "Asset cache busting and CDN purge" above.
- **Images broken:** confirm `docs/assets/` files deployed; paths are root-relative/root-absolute as in the page.
- **HTTPS not active:** enable SSL in hPanel and wait for DNS propagation.
- **404 on subpages:** confirm source directory is `docs` (not the repository root) and `.htaccess`/`ErrorDocument` is honored.
- **Generic Hostinger 404 instead of docs/404.html:** Hostinger may not honor `ErrorDocument` on this plan; deploy `docs/404.html` anyway and document the limitation. Do not alter production hosting.

## License and attribution

The website preserves all original Freefall attribution:
- MIT LICENSE and original Freefall copyright are preserved (see `LICENSE` and `NOTICE`, copied byte-identically into `docs/`).
- Upstream repository reference: https://github.com/walidboulanouar/freefall
- UMBA DIVE does not claim original authorship of upstream Freefall code.
