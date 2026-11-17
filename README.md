# MAINER SPECIAL

NHL research dashboard with verified daily player history, observed previous-game line combinations and PP/PK usage, sourced coaching interpretation, prospectively frozen shortlists, and historical result auditing.

**Important:** A successful GitHub Actions data run does *not* mean the existing Sites website has refreshed. The approved v2.6 interface is currently on the development branch and has been visually reviewed by the user. Production rollout and unattended Sites refresh have **not** been approved or verified.

## Working with ChatGPT

The full, version-controlled instructions for every new MAINER SPECIAL development conversation are in **[AI Project Operating Instructions](docs/AI_PROJECT_INSTRUCTIONS.md)**. The short ChatGPT Project Instructions must direct new chats to retrieve this exact file from GitHub and reconcile live repo state before development. These rules are independent of the current commit; review changes to them like any other project governance change.

## Start here

1. [Current project state](PROJECT_STATE.md) — branch, release, evidence, and authorization status.
2. [Protected dashboard features](docs/PROTECTED_FEATURES.md) — UI/data behavior that must remain intact.
3. [Release history](docs/RELEASE_HISTORY.md) — distinguishes GitHub commits, previews and actual published versions.
4. [Production consolidation plan](docs/PRODUCTION_CONSOLIDATION_PLAN.md)
5. [Verified live-feed delivery prototype](docs/LIVE_FEED_DELIVERY.md) — JSON contract, data-driven shell, Sites hosting prerequisites and failure modes. — inventory, safe cleanup, release blockers and future Performance Lab data foundation.

## Repository layout

| Location | Purpose |
| --- | --- |
| `src/collect.py`, `src/matchups.py` | Historical data collection and NHL slate screening |
| `src/official_player_history.py`, `src/fetch_official_rosters.py`, `src/observed_lineups.py` | Independent NHL gamecenter / roster / observed-deployment checks |
| `src/verified_coaches.py`, `data/verified_coaching_library.json` | Dated source-reviewed coaching notes (not confirmed game-day plans) |
| `src/daily_readiness.py` | **Fail-closed release gate**; verifies team coverage, roster identity, PP/PK source attribution and coaching |
| `src/render_matchups.py`, `scripts/prepare_pr_preview.py` | Approved Sites dashboard rendering and source-enriched browser previews |
| `src/backtest.py`, `data/pregame_archive/` | Immutable first pregame shortlist, independently checked historic outcomes |
| `src/briefing_evidence.py`, `data/research_evidence/` | Immutable first verified pregame research evidence with integrity digest (future performance comparison) |
| `tests/`, `scripts/smoke_matchups.cjs` | Offline Python and generated HTML/JavaScript regression coverage |
| `.github/workflows/` | Daily data collection (currently production on `main`) and development PR regression |
| `data/*2026-11-15.json`, `reference/` | Dated historical references. Do not reuse as current-team sources |
| `docs/` | Project decisions, release governance and operational contracts |

`data/research_evidence/` is **research evidence**, not user-entered wagers. Future wager/parlay entry must use appropriately authenticated private storage, not GitHub or a public static Sites asset.

## Verification and release boundaries

The development daily workflow collects and independently reconciles NHL gamecenter player history, current roster names by NHL ID, sourced previous-game lines and PP/PK units, and source-reviewed coaching. `src.daily_readiness --require-complete` then blocks incomplete records **before** prospective archive, HTML rendering and snapshot commit.

Failed attempts upload source diagnostics; they must not replace a last-good briefing or be represented as a successfully refreshed public page.

The development PR regression runs Python tests, HTML/JavaScript smoke, live source-compatibility checks, and creates an **unpublished** preview artifact. To see its exact commit SHA, pass/fail result, and artifact, read GitHub Actions; do not infer the live Sites version.

### Offline regression

```bash
python -m unittest discover -s tests -v
# After a compatible, source-enriched preview has been prepared:
node scripts/smoke_matchups.cjs dist/Mainer_Special_Matchups.html
```

The collector requires network access and supported NHL/MoneyPuck source schemas. MoneyPuck data is used subject to its noncommercial data terms, for personal research.

## Work still outstanding

- Reconcile the diverged `main` and development branches with an auditable, non-destructive release.
- Verify whether the private existing Sites website can receive fresh data unattended without re-publishing HTML.
- Handle no-game dates, missing source reviews, timezone/DST drift, retries and operational monitoring.
- Verify updated site content externally *before* claiming refresh success or sending notifications.
- Later: build an authenticated wager/parlay journal and compare recorded pregame reasoning with independent NHL results. Historical hit rates are not betting probabilities or proof of an edge.

**No automatic publishing, merging, private data entry or notification delivery is enabled by this documentation.**
