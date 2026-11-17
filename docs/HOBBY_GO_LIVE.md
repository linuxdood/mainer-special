# MAINER SPECIAL — Usable-first daily hobby briefing go-live

**Status:** Code prepared on `audit/sites-consolidation-v2`; the existing Sites app is NOT modified merely by these commits. Owner approved unattended publication for a hobby briefing, without requiring optional PP/PK, coaching or all-player completeness. Do not claim it is running until the existing Sites URL is inspected after a live upload.

## What is already implemented

- `scripts/build_hobby_briefing.py`: NHL official date/time/club identifiers, actual NHL form/logo assets, and same-day matchups from existing public team/player/5v5 collection whenever available. The feed is `mainer-hobby-briefing-v1`, explicitly separate from the stronger `mainer-verified-briefing-v1`.
- `src/render_matchups.py`: approved v2.6 collapsible sections unchanged; opt-in `--live-feed-url /api/hobby/current --hobby-mode` fetches same-day hobby data on opening the existing site.
- `sites/staging/briefing-api.mjs`: reference Fetch routing for `POST /api/hobby/ingest` and `GET /api/hobby/current`, with independent write authorization, date/identity gates, digest receipt and atomic last-good updates.
- `sites/staging/migrations/0002_hobby_briefing.sql`: new `hobby_snapshots` and `hobby_current` tables, isolated from strict verified briefing storage.
- `.github/workflows/hobby-daily.yml`: scheduled 12:00, 16:00 and 19:00 UTC plus manual dispatch; collection is independent of optional research source failures. An automatic upload occurs **only** if the production repository variable `MAINER_HOBBY_AUTOPUBLISH=true` and the Sites credentials/host are configured.
- `scripts/push_hobby_feed.py` and `scripts/verify_hobby_site.py`: digest-confirmed authenticated ingestion and real readback verification. A successful Actions build is not by itself website publication.

## One-time Sites setup (must be done in the user's actual existing Site)

1. Back up the currently published Sites version. Keep the approved v2.6 styling, all independent disclosures and nested lineup sections, coaching, shortlist, 5v5 profiles, historical validation and source evidence controls. No new blank website.
2. Confirm the actual server framework and mounted database binding; attach `sites/staging/briefing-api.mjs` to its supported server route handler with existing binding `MAINER_BRIEFINGS_DB`. This is a framework-neutral reference and **will not work as a route until properly mounted**.
3. Run `sites/staging/migrations/0002_hobby_briefing.sql` in the existing D1 binding. Do not remove strict `briefing_snapshots` or `briefing_current`.
4. Add an independent **server-only** 32+ character `MAINER_INGEST_TOKEN` using Sites' protected secret UI (never paste credentials in the chat). Require it for POST. GET can inherit the site's usual sign-in gate. Disable historical-fixture mode in production.
5. Install the approved dashboard's data-driven shell using `src.render_matchups --live-feed-url /api/hobby/current --hobby-mode`, or import the successful `Mainer_Special_Hobby_Live_Shell.html` release artifact. Confirm same-origin GET calls are actually routed to server, no stale embedded research is shown if the endpoint is unavailable, and presentation stays approved.
6. Save a private staging preview, inspect it, and **explicitly publish to the existing MAINER SPECIAL URL** when authorized. Confirm a genuine source-backed hobby feed is visible (not a source-coverage-only or offline-history artifact).

## GitHub automation handoff (one-time)

- Carefully integrate the tested hobby release commit range into `main`; do not blindly merge draft PR #1, whose long development history diverged from production.
- Set repository variable `MAINER_ALLOWED_SITE_HOST` to the *actual* published Sites hostname (no scheme or slash).
- Set two protected secrets: `MAINER_SITES_BYPASS_TOKEN` (private Sites service bypass authorization, if required) and `MAINER_SITES_WRITE_TOKEN` (must match the separate Sites-side `MAINER_INGEST_TOKEN`). Never use the same value for both.
- After Sites routes and live readback pass, set repository variable `MAINER_HOBBY_AUTOPUBLISH=true`. Until then, the Actions job produces a downloadable user-facing HTML/JSON artifact but does **not** touch Sites.
- Schedule behavior: GitHub Actions scheduled workflows only execute on **default branch**; schedule is not active simply because this workflow exists in the development branch. Runs can occasionally be delayed by GitHub, so check Actions on the first day.
- Manually dispatch `MAINER SPECIAL — Daily Hobby Briefing` once from `main`. It must collect, deliver a digest-acknowledged POST, and read back exactly the same JSON digest via GET. Open `https://mainer-special.linuxdood.chatgpt.site/` and confirm game date, logos, L10 form, 5v5/players when available, freshness and expected partial-evidence warnings.
- Future morning/midday/pregame updates require no human intervention, once the route/credentials/default-branch schedule are running. If refresh fails, the last stored snapshot remains; the UI visibly distinguishes a stale day.

## Boundaries

- Official date/game/club identity, actual source provenance and no fabricated numbers are non-negotiable.
- Optional game-level PP/PK, coaching, official skater reconciliation and all-team completeness are *enhancements*, not blockers for the hobby release.
- Do not present a successful CI run as successful publication. Validate the public URL itself.
