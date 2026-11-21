# MAINER SPECIAL — Repository consolidation plan

> **November 20 operations update:** PR #5 is merged, and the existing Sites URL serves v9. PR #8 released the off-hour GitHub schedule and accepted disclosed coaching gaps. The November 20 one-time recovery verified the official no-game feed. Confirm a scheduled delivery and digest readback before calling unattended refresh reliable. See [current handoff](../PROJECT_STATE.md).

**Status:** planning and non-destructive hardening only · **Date:** 2026-11-16  
**Production branch:** `main` · **development:** `audit/sites-consolidation-v2` · **draft integration request:** [PR #1](https://github.com/linuxdood/mainer-special/pull/1)

## ACTIVE DEVELOPMENT PRIORITY — source completeness repair after verified v7 feed (November 17 evening)

**Verified:** GitHub POST to live Sites v7 succeeded and exact GET readback matched SHA-256 in [#44210704289](https://github.com/linuxdood/mainer-special/actions/runs/44210704289); user observed the live November 17 briefing. **Not verified:** healthy complete analytics, current coaching, all-team prior-game Lineups, and first unattended scheduled delivery. The live snapshot had 11 games, 4 source-enriched matchups, 5 teams with dated previous-game Lineups. User screenshots showed LAK–BOS 5v5 analysis, player screening, Lineups and coaching missing. No new Sites UI/version/credential changes required for planned source repair.

**Agreed focused plan (repair branch/PR on up-to-date `main`, no blind development merge or automatic live promotion):**
1. Decouple full **official Eastern-day matchup research** from FUT/PRE-only game filtering. Source data for each game's pregame assessment must remain strictly bounded by *that game's* puck-drop; preserve the existing pregame shortlist status labels, and distinguish data observed after start from predictive pregame evidence. Same-day late runs must not erase earlier collected valid pregame metrics for started games.
2. Collect official rosters and source-dated previous-game observed 5v5 forward/defense lines, PP1/PP2/PK1/PK2 for all clubs in the complete official slate regardless of current game state. Maintain strict source identity/date and partial-side visibility; never assert today's projected/confirmed lines or invent unit membership.
3. Integrate pre-existing reviewed dated coaching intelligence where correct current team and coach identity, revision date and source URL match. Unknown/expired coaching must remain unavailable. Do not modify approved coaching display.
4. Enforce monotonic same-day coverage: later deliveries cannot silently degrade source-verified research/Lineups compared with the current accepted snapshot; retain last-good or clearly annotate safe patch strategy, without making optional source gaps veto an initial valid daily hobby slate. Read before write where useful; preserve SHA-256 and source/date guards.
5. Add focused fixtures and end-to-end smoke for staggered starts, late-night, same Eastern date across UTC rollover, DST/no-games, fully started slate, and incomplete coaching/PP/PK; verify all teams retained, candidate evidence still strictly sourced, current published v2.6 UI collapsibles unchanged. Capture generated dated data audits before approval.
6. Keep `MAINER_HOBBY_AUTOPUBLISH` **false during testing if confirmed**; previous request to disable was made but current value has not been independently established. Do not change production schedule, merge into `main`, or publish Sites without the approved release gate; confirm actual site separately after authorized release.

**Next conversation:** reconcile latest GitHub refs/CI/PR and existing site, implement this scoped patch, run exact-SHA regression and prepare an unpublished preview. Canonical living handoff is top of `PROJECT_STATE.md`. Historical plan paragraphs below reflect earlier pre-launch expectations and are not current deployment status.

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
