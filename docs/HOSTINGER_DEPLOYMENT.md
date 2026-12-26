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

## Stylesheet update order (cache busting)

The HTML pages reference `style.css?v=20261226`. When deploying a CSS change:

1. Upload the updated `docs/style.css` **before** the HTML pages that reference `style.css?v=20261226`.
2. Verify `https://dive.umbaconsulting.com/style.css?v=20261226` serves the updated rules before publishing the HTML.
3. If that URL already cached the old content, use a fresh version query string or purge the cache, then verify the CSS URL again before uploading the HTML.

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

- **Site shows old content:** confirm the deployed branch is `rebrand/umba-dive` (not `main`) and the source directory is `docs`.
- **Images broken:** confirm `docs/assets/` files deployed; paths are root-relative/root-absolute as in the page.
- **HTTPS not active:** enable SSL in hPanel and wait for DNS propagation.
- **404 on subpages:** confirm source directory is `docs` (not the repository root) and `.htaccess`/`ErrorDocument` is honored.
- **Generic Hostinger 404 instead of docs/404.html:** Hostinger may not honor `ErrorDocument` on this plan; deploy `docs/404.html` anyway and document the limitation. Do not alter production hosting.

## License and attribution

The website preserves all original Freefall attribution:
- MIT LICENSE and original Freefall copyright are preserved (see `LICENSE` and `NOTICE`, copied byte-identically into `docs/`).
- Upstream repository reference: https://github.com/walidboulanouar/freefall
- UMBA DIVE does not claim original authorship of upstream Freefall code.
