# MAINER SPECIAL — Data-driven website delivery prototype

**Status:** Unpublished development prototype, 2026-11-17 · **User goal:** open one link each morning and see today's independently verified NHL research.

## What changed (no deployment)

- **Read-only feed package:** `src/briefing_feed.py` exports `mainer-verified-briefing-v1` with the full briefing, slate date, generation time and a validated readiness summary; it refuses stale/incomplete/contradictory records.
- **Approved v2.6 renderer preserved:** `src/render_matchups.py` has a separate optional `--live-feed-url` mode. Its default remains fully offline, source-embedded HTML for reproducible visual QA and recovery.
- **Live shell:** explicit same-origin `/api/briefing/current` or allowed `https://` read-only JSON URL (no credentials in HTML) is requested on page open with `fetch(..., {cache:'no-store'})`. The shell verifies the envelope, readiness, same-day Eastern slate, generation time and team/game coverage before replacing its in-memory data and rerendering the original interactive UI.
- **Fail-closed interface:** In live mode, embedded historical research is hidden until the current validated feed is loaded. When the endpoint is absent, unreachable, incomplete, malformed or stale, a clear warning displays and the old research is **not** presented as today's briefing. Offline mode remains unchanged.
- **Development artifacts:** PR regression uploads `Mainer_Special_Live_Feed_Prototype.html` separately from `Mainer_Special_Matchups.html`. The first points to a **planned endpoint that does not exist yet**. A warning is expected until the route is provisioned; it is not a functioning daily Sites refresh.
- **Daily data workflow:** after its existing strict `daily_readiness --require-complete` gate, it also builds `dist/verified_briefing.json` as a downloadable artifact. This does **not** upload the artifact to the Sites website or create a public API.
- **Historical QA:** Historical November 16 screenshots must be tested against their original slate and pregame cutoff; rerunning current-date game discovery while using November 16 roster fixtures mixes dates. The archived daily.hockey lines pages are not reliable forever. Current source compatibility must be evaluated separately from reproducible offline baseline tests.

## Confirmed Sites platform capabilities (documentation reviewed 2026-11-17)

Official OpenAI documentation now describes Sites D1 relational storage, R2 object storage, same-site server identity handling, and service calls to a private Site using a **Sign in with ChatGPT bypass token**. These are platform features, **not proof that the existing MAINER SPECIAL Site has D1 provisioned or any API route deployed**.

- [Sites data and connections](https://learn.chatgpt.com/docs/sites/data-and-connections): D1 for structured data; private Site service calls use `OAI-Sites-Authorization: Bearer <token>`. The bypass token is only for the sign-in gate; the ingestion route **must require its own server-side API write token** via the separate `Authorization` header.
- [Sites management and deployments](https://learn.chatgpt.com/docs/sites/managing-a-site): storage bindings may be recorded in `.openai/hosting.json`; Sites saves a preview version before deploying a version. Never assume a saved version is live.
- `scripts/push_verified_feed.py` is a **manual-only**, dry-run-by-default transport adapter for a future authorized `/api/briefing/ingest` route. It demands explicit `--send`, the exact allowlisted host (`MAINER_ALLOWED_SITE_HOST`), bypass token (`MAINER_SITES_BYPASS_TOKEN`), separate server write token (`MAINER_SITES_WRITE_TOKEN`), and a receipt with matching SHA-256 digest and slate day.
- **Do not generate bypass tokens, obtain credentials, deploy ingestion handlers, change site storage or activate the upload workflow without user authorization.** Never paste tokens in chats, source files, PR descriptions, or public logs. All secrets belong in protected GitHub Actions/Sites secret settings when activation is eventually approved.

**Proposed server side:** authorized POST `/api/briefing/ingest` validates body and audit independently, stores a versioned transaction in D1 (or another verified storage binding), and atomically updates a last-good pointer. Authenticated GET `/api/briefing/current` returns only the verified latest record. The site's built-in access gate and application authorization are distinct, and D1 must be provisioned in the existing Site first.

## Staging backend implementation prepared — November 17, 2026

**GitHub-only reference implementation, not installed or configured in Sites:**

- `sites/staging/migrations/0001_verified_briefing.sql` provides D1 tables for immutable content-addressed payload records and an atomic pointer to the most recent accepted briefing. Apply to an **unpublished staging database** only after checking the existing Sites runtime and obtaining approval.
- `sites/staging/briefing-api.mjs` exports a Fetch-style `handleBriefingRequest(request, env)`. It implements `POST /api/briefing/ingest` and `GET /api/briefing/current`. Sites' actual server framework/router is **not known** in this GitHub context, so these handlers are not yet mounted into the real Site.
- The ingest endpoint requires a distinct 32+ character server-only write token, compares SHA-256 of the received bytes with the client header, validates complete independently sourced NHL team, PP/PK and coaching evidence, enforces Eastern slate date and pregame timestamp boundaries, stores with D1 `batch`, rejects stale/replayed data and returns a receipt echoing the content digest/date.
- The GET endpoint returns the last successfully accepted JSON, with `Cache-Control: no-store`; the browser already rejects stale records rather than presenting old research as today's briefing.
- `scripts/test_sites_staging.mjs` mocks the storage binding and exercises success, duplicate delivery, authentication failure, missing source coverage, stale records and retained last-good behavior. PR CI runs this separately from the existing 104 Python tests and UI smoke tests.
- The optional `MAINER_ENABLE_HISTORICAL_FIXTURES=true` flag is restricted to unpublished staging for testing an old verified fixture. Production must omit/disable it.
- The external GitHub sender already exists at `scripts/push_verified_feed.py` with `--send` opt-in and distinct Sites bypass and API credentials. No tokens or routes have been created.

**Important:** The handler is a framework-neutral **reference**. It must be adapted to the real Sites application structure and actual `env` D1 binding, then exercised end-to-end. Documentation of Sites capabilities is not proof of an accessible deployment or successful external POST.

### Handoff for Sites editor

Inspect the existing MAINER SPECIAL Sites project in the Sites editor before changing anything. Identify the actual routing framework and current data bindings. Implement the two routes using the reviewed `sites/staging/briefing-api.mjs` contract in an unpublished version only. Apply the migration to a staging D1 binding; never touch existing production data. Test a historical full ready payload in staging and compare the server acknowledgement digest with the original payload SHA-256; GET must return the same data. Test unauthorized POST, missing PP/PK, stale date, and duplicate resend. Preserve approved v2.6 collapsible interface and the live November 15 production page. **Do not publish or provision production credentials, enable cron or send notifications without approval.**

## The missing hosting decision

The existing ChatGPT Sites project is user-managed and not accessible via a publishing/hosting connector in this GitHub development conversation. GitHub Actions artifacts are temporary and are **not** browser-fetchable permanent feeds. A static page hosted on Sites cannot fetch a private GitHub repository directly without an authorization service; embedding a GitHub token in client JavaScript is prohibited.

**Preferred architecture:** a first-party, same-origin, access-controlled Sites data resource serving a JSON response at `/api/briefing/current` (or equivalent documented route) with independent write/update capability. The website must return the latest **successfully verified** briefing without republishing the entire UI. Confirm actual Sites support before choosing this route; it is not proven.

**Alternative if Sites cannot receive background updates:** host a standalone application / verified JSON endpoint under an approved hosting account, then connect or redirect the existing link only after the user approves migration, privacy/attribution review and visual equivalence testing. Do not claim this is already configured.

Required future host behavior:
1. Receive the transport JSON only after independent verification, without accepting a bad/incomplete run.
2. Commit/update a last-good record atomically, preserve previous versions and timestamp, and restrict writing to an authorized job.
3. Serve current record over HTTPS to the browser; if cross-origin, allow CORS for the approved Sites origin, not unrestricted private operations. Never put secrets into HTML.
4. Check page-visible slate date and source revision separately from GitHub Actions. A green collection run is not proof of delivery.
5. Expose readable status when there is no NHL slate, data is late, or a source is temporarily unavailable.
6. Only after end-to-end success, optionally notify via Telegram/email that the **site itself** is refreshed.

## Commands (development only)

```bash
# After the verified daily collector has produced all inputs:
python -m src.briefing_feed \
  --slate data/matchups.json \
  --readiness data/daily_readiness.json \
  --backtest data/backtest_results.json \
  --output dist/verified_briefing.json

# Generate a preview shell expecting a same-origin endpoint, NOT yet created:
python -m src.render_matchups \
  --input data/matchups.json \
  --backtest data/backtest_results.json \
  --live-feed-url /api/briefing/current \
  --output dist/Mainer_Special_Live_Feed_Prototype.html

python -m unittest discover -s tests -v
node scripts/smoke_matchups.cjs dist/Mainer_Special_Live_Feed_Prototype.html
```

## Known release blockers and next decisions

- New live feed needs a verified hosting/storage implementation and actual Sites endpoint support.
- Data pipeline still needs daily-scale, all-teams verification and source maintenance. The current coaching library covers only the previously reviewed clubs; historical daily.hockey lineup pages may become unavailable. Do not fabricate missing lineups or claim a complete slate.
- New full-slate readiness must be evaluated separately from frozen historical PR smoke fixtures.
- No-game days, late first collection, DST, player-team roster changes, source API outages, pregame data cutoffs and duplicate/partial updates require explicit automated behavior.
- Security and information licensing must be checked before exposing research data outside private Sites.
- Website user-approval, production merge and recurring publishing remain prohibited until separately authorized.

**Next actionable engineering milestone:** verify whether the existing ChatGPT Sites can expose/update a same-origin, private JSON resource without manually republishing HTML; implement a staged delivery adapter only after confirming the mechanism. In parallel, repair fresh-slate roster/coaching/lineup coverage so the independent daily readiness check can actually pass.
