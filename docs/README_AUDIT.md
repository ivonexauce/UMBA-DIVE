# README Audit Report — UMBA DIVE

**Repository:** `ivonexauce/UMBA-DIVE`
**Branch audited:** `production/remediation-pr7`
**Commit audited:** `d51db8b4fa0f69ae40a97fa40e20176ca8a5f5d3` (and parent remediation commits `76c8d01`, `186655a`, `ee3e71c`)
**Production branch:** `main` (stale mirror, never a deployment source)
**Canonical docs branch:** `rebrand/umba-dive` (website/docs changes land here first)

## Summary

Every README file in the repository was reviewed. All reviewed READMEs consistently identify the project as **UMBA DIVE** (MIT license, UMBA Consulting Engineers). No outdated Freefall branding remains in user-facing READMEs; upstream Freefall attribution is preserved only where legally required (LICENSE, NOTICE, and the attribution paragraphs in README.md and the website footer). No features, completed integrations, production capabilities, or deployment statuses were invented. Technically accurate documentation was preserved.

## README files discovered

| # | File | Previous state | Changes made | Verification status |
|---|------|----------------|--------------|---------------------|
| 1 | `README.md` (root) | Already UMBA DIVE-branded. Describes v0.3.0, notes no public installers yet, links to `dive.umbaconsulting.com`. | None (no change needed) | Verified: project name, install, build, MCP tools, safety, license all accurate; all referenced assets exist |
| 2 | `CONTRIBUTING.md` | UMBA DIVE-branded; describes `make ci` merge gate, review process, rules. | None | Verified: accurate; security gate described matches `SECURITY.md` |
| 3 | `SECURITY.md` | UMBA DIVE-branded; disclosure, guarantees, consent, keys-on-disk, pinned deps. | None | Verified: accurate; matches code behavior |
| 4 | `clients/README.md` | UMBA DIVE-branded; Windows/Linux Rust clients, test commands, consent flow, owner proof. | None | Verified: accurate; references `clients/MONOREPO.md` (exists) |
| 5 | `clients/windows/README.md` | UMBA DIVE-branded; MSI packaging, Smart App Control, signed Python, hash-locked deps. | None | Verified: accurate; references `packaging/build-msi.ps1` (exists) |
| 6 | `protocol/README.md` | Titled "Freefall protocol" with `urn:freefall:protocol:v1` identifier. | Re-titled to "UMBA DIVE client-brain protocol"; added note that the file name/namespace keep the upstream Freefall namespace for wire compatibility while the product is UMBA DIVE | Verified: schema file `clients/protocol/freefall-protocol.v1.json` exists; all 4 implementations listed exist |
| 7 | `scripts/release/README.md` | Referenced `../RELEASE.md` (a path that does not exist). | Fixed to `../../RELEASE.md` (repository-root runbook, which `verify.sh` copies into `dist/`) | Verified: `RELEASE.md` exists at repository root |

Files NOT present (correctly absent — no action): `scripts/RELEASE.md` does not exist and is not referenced after the fix above.

## Other documentation files reviewed

| File | State | Notes |
|------|-------|-------|
| `LICENSE` | Present (MIT) | Preserved byte-identically into `docs/` |
| `NOTICE` | Present | Upstream Freefall attribution preserved |
| `BENCHMARKS.md` | Present | Referenced from README latency section |
| `RELEASE.md` | Present | Release runbook |
| `INSTALL.md` | Present | Installation steps |
| `LIMITATIONS.md` | Present | Known limits of unsigned local build |
| `.env.example` | Present | Key env var examples |
| `clients/MONOREPO.md` | Present | Rust client layout |
| `.github/CODEOWNERS` | Present | Maintainer review |

## Environment-variable / tool-name consistency

- MCP tool names in README.md (`freefall_observe`, `freefall_run_task`, `freefall_task_status`, `freefall_tasks`, `freefall_act`, `freefall_point`, `freefall_decide`, `freefall_stop`, `freefall_set_mode`) match `src/umbadive/mcp/__init__.py` exactly.
- Env var names (`FREEFALL_*`) are accurate in code and docs; no `UMBA_*` env vars exist in code.
- Branding is consistent: UMBA DIVE everywhere in READMEs; Freefall only in legally-required attribution.

## Verdict

**README audit: PASS.** All READMEs are consistent, UMBA DIVE-branded, technically accurate, and free of obsolete references. Two minor doc-path fixes were applied (`protocol/README.md` title/branding note, `scripts/release/README.md` link target).
