# Hostinger deployment — UMBA DIVE website

Production domain: **https://dive.umbaconsulting.com**  
GitHub repository: **https://github.com/ivonexauce/UMBA-DIVE**  
Development branch: **rebrand/umba-dive**  
Production branch: **main** (after PR #4 is reviewed and merged)

## Deployment architecture

```text
GitHub
  |
  | ivonexauce/UMBA-DIVE
  |
  | Development: rebrand/umba-dive
  | Production: main (after PR #4 review + merge)
  |
Hostinger hPanel (Git integration)
  |
  | Source directory: docs/
  | Deployment directory: public_html/
  |
https://dive.umbaconsulting.com
```

## Before you deploy

- Work on `rebrand/umba-dive` only. Do not push directly to `main`.
- Do not merge PR #4 yourself; the repository owner reviews and merges it.
- Review the website on a preview/staging deployment before production.
- Do not change `umbaconsulting.com` DNS records or email configuration. Configure only the `dive` subdomain.
- Do not invent a DNS target or IP address; use the actual value provided by Hostinger.

## Deployment steps (Hostinger hPanel)

1. Open **Hostinger hPanel**.
2. Select the relevant hosting website or subdomain for `dive.umbaconsulting.com`.
3. Find the **Git integration** or **Deploy from Git** section.
4. **Connect GitHub** and authorize Hostinger to access your repositories.
5. Select repository **ivonexauce/UMBA-DIVE**.
6. Select the production branch (**main** after PR #4 is merged; `rebrand/umba-dive` for preview).
7. Set the **source directory** to `docs`.
8. Set the **deployment directory** to `public_html`.
9. Configure the deployment process (manual or automatic on push).
10. **Deploy the website.**
11. Configure the `dive` subdomain in DNS (use the Hostinger-provided target/IP).
12. **Enable SSL** and verify HTTPS is active.
13. **Test the live website** at https://dive.umbaconsulting.com/.
14. Configure automatic deployment on push to `main` if supported.

## Verification checklist

- [ ] Homepage loads at https://dive.umbaconsulting.com/
- [ ] Download centre loads at https://dive.umbaconsulting.com/download/
- [ ] Documentation portal loads at https://dive.umbaconsulting.com/docs/
- [ ] Changelog, security, support and about pages load
- [ ] Mobile navigation opens and closes
- [ ] All internal links resolve (no 404s)
- [ ] External links (GitHub, upstream Freefall) open correctly
- [ ] Images and GIFs load (logo, hero, screenshots)
- [ ] HTTPS is active and the certificate is valid
- [ ] `robots.txt` and `sitemap.xml` are accessible

## Keeping application releases independent

Website deployment (from `docs/`) is separate from application releases (GitHub Releases). Publishing a new website does not publish a new UMBA DIVE application version, and vice versa.

## Troubleshooting

- **Site shows old content:** confirm the deployed branch is `main` (not `rebrand/umba-dive`) after PR #4 is merged.
- **Images broken:** confirm `docs/assets/` files were deployed and paths are relative (`assets/...`).
- **HTTPS not active:** enable SSL in hPanel and wait for DNS propagation.
- **404 on subpages:** confirm the source directory is `docs` (not the repository root).

## License and attribution

The website preserves all original Freefall attribution:
- MIT LICENSE and original Freefall copyright are preserved (see `LICENSE` and `NOTICE`).
- Upstream repository reference: https://github.com/walidboulanouar/freefall
- UMBA DIVE does not claim original authorship of upstream Freefall code.
