## November 17 — production corrections after first delivery attempt

- User verified **existing Sites version 7** was redeployed unchanged with **environment revision 2**, making the previously saved protected `MAINER_INGEST_TOKEN` active on the published Worker. No token exposed, D1 or UI altered. This is a user-confirmed Sites deployment, not independently browsed here.
- First production manual GitHub run [#44205334935](https://github.com/linuxdood/mainer-special/actions/runs/44205334935) failed at upload with **HTTP 401**. Sites Worker log identified a stale deployed environment revision 1 at that time, after successful SIWC bypass. Hence no upload or SHA-256 readback then.
- The same run's collector used `as_of=2026-11-18` (UTC) while its NHL slate was `2026-11-17` (Eastern); the matchup builder correctly rejected the snapshot with **`Snapshot claims future data relative to slate`**, yielding zero enriched matchups. The production workflow also omitted the optional Lineups collection step.
- [Scoped PR #3](https://github.com/linuxdood/mainer-special/pull/3) exact head `79cc633913f6bf7d113da552358e255a924bd86a` passed [Hobby Release Check #44207746051](https://github.com/linuxdood/mainer-special/actions/runs/44207746051), then was **squash merged to `main` at `1ecaee3ad957c2c26ccd5d24ec50aff444a47251`**. Fixes one `America/Toronto` slate day for `src.collect --as-of`, `src.matchups --date`, and `build_hobby_briefing --day`; restores best-effort `fetch_official_rosters` + `observed_lineups` with `--lineups` feed assembly. A nonempty game slate with 0 source-matched research is prevented from publication to preserve a richer live briefing. A successful CI test is not yet proof of a successful Sites POST/GET.
- **Next:** Manually start a **new** `MAINER SPECIAL — Daily Hobby Briefing` GitHub Actions run on `main` with `MAINER_HOBBY_AUTOPUBLISH=true`, then inspect `Deliver to existing Sites automatically once securely connected` for accepted SHA-256 receipt and matching `/api/hobby/current` readback. Verify the live version 7 UI displays source-dated Lineups; do not assert fully operational until the delivery and display pass. If a new 401 occurs, independently confirm GitHub's write secret matches Sites' revision 2 value without exposing either in chat.

## Production delivery activation — November 17, 2026

**Code shipped to production `main`:** [isolated PR #2](https://github.com/linuxdood/mainer-special/pull/2), squash commit `37517957a7338322dc0d4aef23eb963bbeed1495`. Exact PR code HEAD `8bbe6070554086c9fe329da25ccc45654c8395f0` passed [Hobby Release Check #44195695527](https://github.com/linuxdood/mainer-special/actions/runs/44195695527) before merge. This was NOT a merge of divergent draft PR #1 and NOT a Sites version deployment.

**Owner reports** all four GitHub settings saved: protected secrets `MAINER_SITES_WRITE_TOKEN` and `MAINER_SITES_BYPASS_TOKEN`, repository variables `MAINER_ALLOWED_SITE_HOST=mainer-special.linuxdood.chatgpt.site` and `MAINER_HOBBY_AUTOPUBLISH=false`. GitHub tool cannot inspect protected secret values; no authenticated production delivery has been completed or claimed at this stage.

**To complete:** owner changes `MAINER_HOBBY_AUTOPUBLISH=true` in GitHub repo Actions variables, triggers **Actions > MAINER SPECIAL — Daily Hobby Briefing > Run workflow** on `main`, and inspects workflow delivery + actual digest readback before treating the Site as refreshed. The Site's existing published v7 interface is unchanged until it receives the new feed. Nov17 current research collectors sourced 12/22 teams' previous-game lineups and 22/22 rosters in passing development CI [#44186647057](https://github.com/linuxdood/mainer-special/actions/runs/44186647057). No token should be pasted into chat; never disable POST auth. After successful manual verification, the 12/16/19 UTC schedule will deliver while variable remains true.

# MAINER SPECIAL — Usable-first daily hobby briefing go-live

**Status:** Existing Sites version 7 is published and the November 17 hobby upload/readback succeeded. Recurring GitHub collection and delivery remain pending the protected settings and default-branch workflow release described below.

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


## Hobby briefing installed on existing Sites — November 17, 2026

- User authorized publication of the usable-first hobby release with optional PP/PK/coaching gaps visibly retained. Existing project `appgprj_6afa262079e48191b96ddf05ae453ec9` remains owner-private at https://mainer-special.linuxdood.chatgpt.site.
- Sites version 7 `appgprj_6afa262079e48191b96ddf05ae453ec9~appgver_3bc5823e69248191a84b6aa2e43aa706`, source `b412ddd22178f57860fafcbae12ecec74637793b`, deployment `appgdep_6afcc8517b8c8191ad21f85ab0a4ef19`, succeeded at 2026-11-17 16:34:17 EST. Archive SHA-256 `5276af9b9f8b4ca5931afd93b6a49b3a083d9297c147b373dfc0d40eff36f9be`.
- Installed supplied `Mainer_Special_Hobby_Live_Shell.html`, retaining v2.6 major sections, nested expanders, filters, existing historical ledger, and Research Coverage route. Package identifies source `8cccec93f2ac80414c155ac719be6ba8f374be73` with successful GitHub PR regression `44173403864`, independently checked. Sites adaptations have their own local checks.
- Mounted POST `/api/hobby/ingest` and GET `/api/hobby/current` in the existing Fetch Worker, mapping its `DB` to the reference handler's `MAINER_BRIEFINGS_DB`. Applied journaled `0002_hobby_briefing.sql` through the Sites deployment. Production overview now includes `hobby_current`, `hobby_snapshots`, and existing `picks`, `settlements`, `snapshots`. No strict verified briefing tables existed in this production binding.
- Set protected server-only `MAINER_INGEST_TOKEN`, omitted historical-fixture mode, and reused the existing Site bypass credential. No credential values were written into documentation or source. POST requires the independent write token. GET accepts authenticated visitors or the authorized service credential, behind the private Sites gate.
- Delivery of supplied real November 17 hobby JSON succeeded, 11 games. Authenticated GET returned the exact submitted bytes and SHA-256 `025bf4ebddc4b204022dae906b0f9f860386a44f94896e677c325411b88ee468`. Root HTML returned HTTP 200 and contains the same-origin hobby feed URL. Browser visual verification of live dashboard is pending because the cloud browser reached the ChatGPT sign-in screen.
- Local tests passed actual dashboard JavaScript/11-game rendering and disk-backed SQLite ingestion, authorization, exact digest readback, optional research omissions, invalid-update last-good preservation, persistence after database reopen, and existing ledger access. D1 payload cap was reduced to 1.9 MB, received JSON bytes are retained for exact-digest readback, and equal-timestamp conflicting content cannot replace current.
- **Recurring GitHub delivery remains inactive/unverified.** GitHub connector returned 404 for `.github/workflows/hobby-daily.yml` on `main`. No connected tool for GitHub Actions secret/variable settings was available. Configure protected `MAINER_SITES_BYPASS_TOKEN`, `MAINER_SITES_WRITE_TOKEN` matching Sites secret, and variable `MAINER_ALLOWED_SITE_HOST=mainer-special.linuxdood.chatgpt.site`. Carefully release the workflow and dependencies to default branch, enable `MAINER_HOBBY_AUTOPUBLISH=true`, and verify a manual GitHub dispatch completes collection, delivery and readback before calling the schedule operational.
- **Rollback** — previously published Sites version 4 `appgprj_6afa262079e48191b96ddf05ae453ec9~appgver_8fcbabe1098c81918932e9f7c57f783c`, source `b11ea59d29c5ab28adca4f6ae0e8936414c131d4`, remains saved. Code rollback leaves additive D1 tables intact. Draft PR #1 and GitHub main were not merged by this Sites integration.
