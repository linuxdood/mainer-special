# MAINER SPECIAL — Repository consolidation plan

**Status:** planning and non-destructive hardening only · **Date:** 2026-11-16  
**Production branch:** `main` · **development:** `audit/sites-consolidation-v2` · **draft integration request:** [PR #1](https://github.com/linuxdood/mainer-special/pull/1)

## Owner-approved first working hobby release — November 17, 2026

**Immediate priority supersedes the old all-or-nothing release order.** Deliver a usable daily briefing automatically at the existing MAINER SPECIAL Site before further optional PP/PK, coach, and research enhancements. The separate `mainer-hobby-briefing-v1` feed requires only exact NHL slate identity/date, source-backed facts, visible unavailable states, and no older or wrong-day replacement. Preserve `mainer-verified-briefing-v1` as a higher-assurance optional path; its comprehensive gate must not block the hobby feed.

The GitHub development implementation now includes `scripts/build_hobby_briefing.py`, optional existing player/5v5 collector enrichment, `sites/staging/briefing-api.mjs` hobby routes, isolated `0002_hobby_briefing.sql`, date-aware live `src/render_matchups.py --hobby-mode`, `scripts/push_hobby_feed.py`, `scripts/verify_hobby_site.py` and a default-branch-only scheduled `.github/workflows/hobby-daily.yml`. `docs/HOBBY_GO_LIVE.md` covers the necessary **one-time** Sites routing/storage and protected credential setup. Do not blindly merge the entire diverged draft PR into main.

**Launch gating:** (1) publish currently sourced hobby data via a working, authorized Sites endpoint; (2) real readback digest and page verify; (3) enable schedule from the default branch after isolated release integration; (4) verify first unattended run actually updated the same published URL. Then return to advanced source checking, reliability and analytics improvements. Neither an Actions artifact nor a staging editor preview proves the web URL was refreshed.

## Evidence-led inventory

The development branch is **91 commits ahead and 1 behind** `main` at this review. This is not a simple fast-forward; do not use a blind merge, overwrite `main`, or delete historical artifacts.

| Group | Current files and roles | Proposed long-term treatment |
| --- | --- | --- |
| Production application | `src/collect.py`, `src/matchups.py`, `src/render_matchups.py`, `src/rolling_pressure.py` and other `src/` modules | Retain and split acquisition, validation, rendering and deployment cleanly; preserve behavior |
| Independent verification | `src/official_player_history.py`, `src/fetch_official_rosters.py`, `src/observed_lineups.py`, `src/daily_readiness.py` | Required stage before marking a slate release-ready |
| Research coaching library | `data/verified_coaching_library.json` and `src/verified_coaches.py` | Source-reviewed and time-limited; require ongoing coach change monitoring |
| Prospective research | `src/backtest.py`, `data/pregame_archive/`, new `src/briefing_evidence.py`, `data/research_evidence/` | Preserve immutable pregame observations with integrity hashes; do not retroactively rewrite |
| Regression coverage | `tests/`, `scripts/smoke_matchups.cjs`, GitHub Actions workflows | Preserve; remove hard-coded reference slate assumptions when replaced by reusable fixtures |
| Frozen historical reference | `data/lineups_2026-11-15.json`, `data/coaching_sources_2026-11-15.json`, `reference/sites_preview_2026-11-15.html` | Keep as immutable reference until historical comparisons and protections are extracted; never treat as live sources |
| Output/cache | `dist/`, operational `data/latest.json`, `data/matchups.json`, `data/audit.json`, daily readiness report | Delineate generated versus reviewed source data. Never remove a last-good snapshot without a rollback plan |
| Governance | `PROJECT_STATE.md`, `docs/PROTECTED_FEATURES.md`, `docs/RELEASE_HISTORY.md`, `docs/SITES_CONSOLIDATION_AUDIT.md` | Keep canonical roles; remove stale statements through reviewed updates, not wholesale deletion |
| Hosting and notifications | Live ChatGPT Sites page; no verified unattended data deployment | Build and test a data refresh channel separately from application releases; notifications only after externally verified refresh |

## Target logical flow

```text
NHL and approved supplemental sources
   → collection (raw source URLs, timestamps, observed dates)
   → independent roster / stats / gamecenter / units / coaching verification
   → completeness report (fail closed)
   → immutable first-verified pregame research evidence
   → prospective shortlist freeze and historical outcomes
   → generated verified briefing package
   → [future, approval required] stable read-only data delivery to Sites
   → [future] site confirms visible slate date, version and freshness
   → [future] success/failure notification, perhaps Telegram or email
```

Research and user-entered wagers must be separate datasets. Candidate selection, odds, stakes, notes, and parlay legs should eventually use authenticated storage and immutable entry timestamps. Do **not** store private user wager information in the GitHub data branch, the public HTML, or an unprotected static JSON feed.

## Release blockers to resolve before merge

1. **Diverged branches:** `main` contains a newer production snapshot, so use a conflict-aware integration plan. Test the complete merged tree against **fresh actual slate data** without altering the approved v2.6 UI.
2. **Collection ≠ site update:** successful GitHub Actions is not proof that the public link contains today's slate. The existing Sites delivery/update mechanism must be verified separately.
3. **Current collector edge cases:** no-game days, seasonal transitions, stale sources, late execution, and post-puck-drop reruns need explicit behavior and tests. Avoid treating a valid empty slate as a failed collector forever.
4. **Site validation:** confirm source revision, date, complete team coverage and visible page data after refresh before signalling success.
5. **Scheduler:** existing daily cron is 13:00 UTC (08:00 EST / 09:00 EDT), not a constant local 08:00. GitHub scheduled runs may be delayed or omitted; introduce a retry/check mechanism and identify reliable local-time scheduling before relying on it.
6. **Data retention:** GitHub Actions artifacts expire; evidence worth retaining for prospective review must live in a durable archive with manageable size and known retention.
7. **Data correctness:** if source verification fails, keep last verified version, attach diagnostics, and never claim a fresh briefing is available.
8. **Coaching provenance:** a seven-day review expiry is a guardrail, not proof a coach hasn't changed in that period. Automated identity checks remain a work item.
9. **Approval boundary:** do not merge PR #1, publish Sites, trigger recurring external notifications, rotate credentials or remove files without explicit user approval.

## Immediate cleanup sequence

1. Maintain a reviewed file inventory, mark **generated / protected / reference / potential obsolete**; do not delete yet.
2. Make completeness verification a required workflow gate; retain failed-run audit artifacts.
3. Add immutable prospective evidence records and offline regression.
4. Plan a **staging dry run** using the production-merge candidate rather than overwriting the branch or the published website.
5. Reconcile README/protection/release history with evidence and an actual Sites version report.
6. After visual and operational approval, merge through a reviewed PR with rollback reference; then separately authorize live site update.

## Future Performance Lab foundation

- `data/pregame_archive/`: first screened shortlist only, historical source method.
- `data/research_evidence/`: first **verified** pregame evidence including candidates screened for each matchup, team context, coach reviewed date, observed PP/PK units, date, source details and a content SHA-256.
- **Future authenticated wager database**: bet entry ID, immutable entry timestamp, event/market/threshold, odds at placement, stake if user chooses, parlay relationship, manually reported result where needed; no such data is collected today.
- **Future outcomes reconciliation**: independently verified official boxscores, market grading including pushes/voids and any book-specific settlement rules, plus explicit unverified status.
- **Future methodology**: evaluate *all* pre-specified screened opportunities, not merely placed bets; avoid selection bias and hindsight. Observed hit rate is not a calibrated probability or positive expected value.

This document is a plan and does not claim any production or Sites automation has been activated.
