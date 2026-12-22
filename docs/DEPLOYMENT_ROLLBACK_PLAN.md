# Deployment Rollback Plan — UMBA DIVE Website

**Repository:** `ivonexauce/UMBA-DIVE`
**Production domain:** `https://dive.umbaconsulting.com`
**Platform:** Hostinger
**Source directory:** `docs/`
**Destination directory:** `public_html` (or the `dive` subdomain root)

## Purpose

Define a safe, tested rollback path if the production deployment of `docs/` to Hostinger introduces any defect. This plan is executed **only after explicit deployment approval**, and only if live verification (Phase H) detects an issue.

## When to roll back

Roll back if any of the following is detected on the live site after deployment:

- Homepage or any published page fails to load (non-200, blank, or server error)
- HTTPS not active / certificate invalid
- CSS or JavaScript fails to load
- Images/GIFs broken (logo, hero, screenshots)
- Navigation broken (links 404)
- Custom 404 not served where expected, or generic Hostinger 404 replacing `docs/404.html` in a way that breaks the user experience
- Security headers missing where `.htaccess` is expected to apply
- Mobile layout broken (overflow, clipped text, broken menu)
- Any console error or broken internal/external link
- Content mismatch vs. the approved `docs/` tree (stale or partially deployed files)

## Rollback steps (in order)

### 1. Stop further automatic deployments

If Hostinger is configured for automatic deployment on push to `rebrand/umba-dive`, disable it in hPanel immediately to prevent the defective build from being re-deployed.

### 2. Restore the previous production `public_html/` content

**Preferred method (Hostinger backup/restore):**
- Open Hostinger hPanel → the relevant hosting account → **Backups**.
- Select the most recent backup taken **before** this deployment (verify timestamp).
- Restore the `public_html/` directory (or the `dive` subdomain root) to that backup.
- Confirm the restore completed and the site serves the previous content.

**Fallback method (manual redeploy of previous `docs/`):**
- If no Hostinger backup exists, redeploy the previous known-good `docs/` tree from the repository:
  - Check out the previous production commit/tag of `rebrand/umba-dive` that was last verified live.
  - Deploy its `docs/` directory to `public_html` via Hostinger Git integration or manual SFTP upload.
- Do **not** force-push or rewrite git history; redeploy from an existing commit.

### 3. Verify the rollback

After restoring, confirm:
- Homepage loads at `https://dive.umbaconsulting.com/` (200)
- Download centre, docs portal, changelog, security, support, about pages load (200)
- `robots.txt` and `sitemap.xml` accessible (200)
- HTTPS active and certificate valid
- Custom 404 behavior (generic Hostinger 404 or `docs/404.html`, whichever was live before)
- No browser console errors
- No broken internal links
- Content matches the pre-deployment production state

Compare live pages against the pre-deployment local screenshots (if available) or against the repository `docs/` tree at the previous commit.

### 4. Re-disable automatic deployment (confirm)

Confirm Hostinger automatic deployment remains disabled until the defect is diagnosed and fixed in the repository.

### 5. Diagnose and fix in the repository

- Reproduce the defect locally using `python3 -m http.server 8877` serving `docs/` and the QA scripts in `qa/` (`qa/website-qa.js`, `qa/overflow-check.js`).
- Fix the defect on `rebrand/umba-dive` (via PR #7 flow or a follow-up PR), with CI green and 0 open CodeQL alerts.
- Re-run local QA: all 21 pages × 7 viewports, 0 broken links, 0 console errors, 0 overflow.
- Commit and push the fix to `rebrand/umba-dive`.

### 6. Re-deploy (after fix)

- Re-enable Hostinger automatic deployment (if desired) or trigger a manual deployment from the fixed `rebrand/umba-dive` branch.
- Run full Phase H live verification again before considering the deployment complete.

## Backup requirements (before ANY production change)

Before replacing any production `public_html/` files:

1. **Establish whether an existing website is present.** Browse `https://dive.umbaconsulting.com/` and confirm current content.
2. **Verify a recoverable backup.** Take a Hostinger hPanel backup of `public_html/` (or the `dive` subdomain root) and confirm it is restorable. Record the backup timestamp.
3. **Confirm the exact files that will be published.** All of `docs/` from `rebrand/umba-dive` — no secrets, no development files, no private configuration (verified by `make ci-leaks` and link/asset audit).
4. **Record current DNS/SSL state** so it can be confirmed unchanged after deployment.

If a backup cannot be created or verified, **do not proceed with the deployment.**

## What is NOT in scope for rollback

- Do **not** change DNS records or email configuration for `umbaconsulting.com`.
- Do **not** change the default branch (`main`) or merge branches.
- Do **not** force-push or delete any branch.
- Do **not** alter production hosting configuration beyond the deployment itself.
- Do **not** publish application installers or GitHub Releases as part of website rollback.

## Contact / approval

Deployment and rollback require explicit final approval. Report any rollback execution with: timestamp, trigger, steps taken, verification result, and current live state.
