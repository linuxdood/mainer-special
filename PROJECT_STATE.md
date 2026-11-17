## November 17 — source coverage integration into approved v2.6 dashboard (code only)

- User confirmed the **separate Research Coverage Sites staging preview** displays all 11 games, 12/22 limited source coverage and functioning filters. This is **user-reported visual verification**, not direct editor access or proof of production deployment.
- Added optional `--coverage-report` input to `src/render_matchups.py`. When rendering a conventional offline QA dashboard, the original protected UI is preserved; only if report date, **all game IDs** and both team sides match the embedded dashboard slate does the renderer add a small evidence banner and per-matchup team source-coverage badges. Badges distinguish **limited source checks** from missing PP/PK evidence and clearly say they are **not a full briefing readiness certificate**. The existing source/status semantics and readiness validators are unchanged. When there is no matching report (including dated historical QA) the banner and badges are absent. **Live-feed mode never embeds a possibly stale static source report**.
- Added `tests/test_dashboard_coverage.py` checking matched games, stale day, wrong opponent/game ID, preserved collapse layout, safe nonpublishing semantics, and live feed fallback. All current preview screens and daily ingestion behavior remain unchanged unless the opt-in report is supplied.
- Initial PR CI had one new overly broad assertion rejecting the existing frontend's `ready_for_auto_publish` validation *source code* rather than asserting the optional report was `publication_ready=false`; corrected the test only. Final exact-head regression must be confirmed.
- **Important operational boundary:** This is an **integration hook** for a future date-matched dashboard snapshot, **not a claim that the November 17 11-game coverage report can be grafted onto the older verified historical dashboard**. Neither live Sites nor staging is changed by these GitHub commits. Next milestone: produce a genuinely current, schema-valid matchup data snapshot independently of missing PP/PK, then test a *single* composite unpublished dashboard while retaining strict publication gate; do not invent player research.

## November 17 — Coverage review Sites staging handoff, editor access unavailable

- Reconciled GitHub development HEAD `16feb9731709bc9eae5938730ac0980c6bf4d450`, draft/unmerged PR #1 and successful exact-head [CI #44152796298](https://github.com/linuxdood/mainer-special/actions/runs/44152796298); production main still `f2c7f4c56d98b3fb9d29cb07fbff58ca9ece266f`. The current-slate HTML coverage artifact from this run is `mainer-current-slate-coverage-review` ID **14359317564**.
- Exported the exact HTML and supporting JSON source audit from the GitHub artifact. Independently examined extracted data: **November 17, 2026, 11 scheduled NHL games, 22 clubs, 12 clubs with limited source-complete observations, `publication_ready=false`**. Prepared a separate local staging-import ZIP including HTML, source JSON and instructions. These local files are not checked into GitHub.
- **CRITICAL actual Sites state:** No connected ChatGPT Sites editor/publishing tools are available in this chat. Could not inspect or modify the private staging project, create or open an unpublished staging version, or verify Site routing. Existing Sites staging/production are **unchanged/unverified**, not claimed deployed. Do not equate a GitHub artifact, local ZIP or optional HTML download with a Sites version.
- **Next authorized step:** In the **existing Sites editor** import HTML to a *separate unpublished coverage-review view*, preserving v2.6 dashboard/homepage, inspect visual filters/source labels, and save as an unpublished preview only. Do not import incomplete JSON to `briefing_current`, deploy feed or enable schedule. The ZIP's `STAGING_IMPORT_README.txt` documents explicit criteria.

## November 17 — current-slate research review HTML milestone (development only)

- Shifted delivery from repeated data diagnostics toward a **reviewable artifact**: `scripts/render_coverage_preview.py` generates a separate source-aware, read-only HTML page showing all current NHL scheduled games, ET start time, per-team verified source presence, coach name and source-linked commentary, observed prior-game date, missing-unit reasons, and official event-sample counts clearly labeled **not verified PP/PK units**. HTML escapes all untrusted sourced fields; source links require HTTPS; the page carries explicit **not publication-ready** warnings and user-visible filters for complete/incomplete *limited* evidence.
- `scripts/probe_current_slate.py` now preserves the official `matchups` array and limited sourced team coach/observation attributes for this read-only review without fabricating live player opportunities or changing the status/count/gates.
- Draft PR CI now runs the current live-source probe, renders `dist/Mainer_Special_Current_Slate_Coverage.html`, and uploads the HTML plus full JSON as an artifact named **`mainer-current-slate-coverage-review`**. It is separate from the protected approved v2.6 renderer and does not call the Sites backend.
- [PR Offline Regression #44152501378](https://github.com/linuxdood/mainer-special/actions/runs/44152501378) **passed** for code commit `d7138f63bcf5f72a601af0a6af4219622a80f40d`. New artifact ID **14360126097** (approx. 15.7 KB ZIP); created 2026-11-17 18:52 UTC, expires 2026-11-24. Source-probe artifact ID **14360390766** also created. An initial new-template CI run failed due to a Python f-string JavaScript brace escaping error; fixed and fully green at cited commit.
- This is **not** a fully verified daily briefing, not a Sites staging deployment, and not production. Strict delivery/ingest validation remains unchanged. The latest available **12/22** limited observed source coverage is insufficient for ingest; all matching game research may be *reviewed*, not presented as fully ready.
- **Near-term product action:** load/review this HTML from the Actions artifact or import it into the existing unpublished Sites staging editor if access is available and authorized, then iterate the user-facing research experience while independently improving only the remaining truly blocking source classes. Do not merge, publish, overwrite the approved dashboard or enable automated upload without approval. Exact documentation-head CI to be verified.

## November 17 — verified NHL player IDs, goalies and on-ice team-side sampling (development only)

- `src/official_manpower_events.py` now independently fetches the **previous completed game's official NHL boxscore**, verifies its exact game ID, team identities and unique NHL player IDs, and constructs separate away/home **skater** and **goaltender** maps from actual game participants. No current roster or surname-based historical assignment is used.
- Shift/event intersections are classified by the official previous-game club and **goalie IDs are explicitly excluded from skater unit counts**. The strict gamecenter manpower snapshot is compared with the instantaneous count of five versus four skaters and one goalie per team. Unknown players and discrepancies are reported rather than assigned/filled. A matching snapshot is **NOT a PP1/PP2/PK1/PK2 unit**, does not establish duration or ranking and cannot enter the readiness gate.
- Deterministic tests assert game mismatch/duplicate IDs fail closed, unknown shift identities stay unknown, momentary matched skaters and separate goalie counts, and *even exact-count observations* retain `units_verified=false`.
- Live NHL source probe at code commit `da73863e58b93722d780f1b50bffc37e536b05b9`, [PR Offline Regression #44147398592](https://github.com/linuxdood/mainer-special/actions/runs/44147398592): 11-game / 22-team slate, 9 distinct previous-game boxes/shifts; **281** sampled events and **260** exact instantaneous NHL skater/manpower/goalie reconciliations. The 21 remaining event instants were inconsistent, often around changes and shift boundaries, and remain diagnostically incomplete. Source-complete prior lineups still **12/22** and full readiness remains unverified; no lineup or official units were promoted.
- Subsequent diagnostic code commit `6a2c8cc2cf0960c6ecf4fbed762947e6d3f16ea0` adds per-sample manpower count distributions and test coverage, aiding analysis of shift boundaries and goalie recognition without publishing.
- Next: reconstruct **continuous**, cross-validated game-state intervals (penalty start/end, goals, period transitions); cluster team-verified on-ice skater groups by actual overlapping special-teams duration; independently justify PP1/PP2 / PK1/PK2 ranking or mark unavailable; only then revisit full 22-team readiness. Explicit unverified bench status for CBJ remains.
- Development branch and draft PR only. No staging ingest, production merge, scheduled delivery activation or Sites changes.

## Nov 17 official manpower snapshot feasibility proven, still diagnostic (development only)

- NHL gamecenter `/v1/gamecenter/{gameId}/play-by-play` provides sampled per-event `situationCode` and regulation event timestamps. `src/official_manpower_events.py` now cross-checks official 5v4/4v5 event instants against official individual shift intervals; game ID and period/time are verified. **Play snapshots do not provide continuous manpower intervals, actual line combinations, PP1/PP2/PK1/PK2 rankings or TOI.**
- The initial live run at code commit `2270fb18d50bb2f37c2c3715214e70d4011a55ee` / [CI #44145302737](https://github.com/linuxdood/mainer-special/actions/runs/44145302737) succeeded but all nine prior games were flagged unverified due to invalid or zero-length shift intervals. This was diagnosed from actual runner logs.
- Safe partial handling excludes those invalid shift rows, preserves reasons and counts, and always marks observations `sampled_partial` / `units_verified: false` without modifying published lineups or the readiness gate. A second live test at commit `b14399d5950076cc3b4a82aece0f4013c98398ae` / [CI #44145849488](https://github.com/linuxdood/mainer-special/actions/runs/44145849488) **passed**: 11 current NHL games, 22 clubs, 9 distinct previous games, 10/10 previously unresolved clubs had **partial official event/shift samples**, with invalid shift rows excluded (ANA 7, BOS 8, BUF 2, CBJ 7, CHI 49, DAL 26, FLA 26, STL 5, TBL 2, WSH 11). **Source-complete count remains 12/22.** Do not treat partial sampled events as recovered personnel.
- New regression tests reject mismatched game IDs, invalid clocks, invalid shift durations and empty source while verifying team fetch deduplication and that `publication_ready` never becomes true.
- **Next:** reconcile official stable player IDs with previous-game roster team sides; analyze the semantics of excluded shift rows and any actual 5-on-4/4-on-5 clock coverage. Only after independently validated continuous manpower periods, complete team on-ice counts, exact player identities and ranked unit evidence may verified PP1/PP2/PK1/PK2 be populated. Full L5/L10+readiness run remains required.
- No staging ingestion, production merge, Site publication or scheduling modifications. Verify final documentation HEAD CI separately.

## November 17 — NHL event-manpower and shift intersection diagnostics (development only)

- Added `src/official_manpower_events.py`: parses the *official* NHL gamecenter `/v1/gamecenter/{game_id}/play-by-play` feed, verifies exact game ID and individual regulation play event clocks, accepts only manpower snapshot situation codes `1541` and `1451` (5v4, 4v5 with goalies) and intersects event instants with independently retrieved NHL shift intervals. It deliberately does **not** infer continuous game-state intervals, individual PP/PK TOI, stable same-team five/four-player combinations, or PP1/PP2/PK1/PK2 unit rank. Individual event shift overlaps are exploratory evidence only.
- New deterministic `tests/test_official_manpower_events.py`: rejects wrong game IDs, malformed clocks, invalid shift intervals, empty/invalid sources and false positive unit completeness; supports multiple teams sharing one previous official game without duplicate fetches.
- `scripts/probe_current_slate.py` now adds official manpower-event diagnostics for the **previously unresolved** observed PP/PK clubs. Probe remains read-only with `publication_ready=false` and no lineup mutating path. Existing **12/22** coverage baseline only changes upon fresh source proof and a new fully independent readiness run.
- This is not the same as verified special-teams units. Next engineering step is exact team assignment of official NHL player IDs (from the previous completed game's official boxscore), validated chronological manpower intervals and overlap clustering with rigorously justified PP1/PP2 rank or an explicit `unverified` status. Do not relax missing source policy, do not publish, merge or ingest staging unless full release gate passes.
- GitHub PR regression run must be verified for the exact final doc HEAD; no Sites deployment was attempted.

## November 17 official NHL shiftchart fallback feasibility — development only

- New `src/official_shiftcharts.py` queries the NHL stats endpoint `https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=...` for each **independently verified previous completed game ID** associated with unresolved observed PP/PK evidence. Checks response shape, exact game ID, stable player IDs, repeated shift IDs and empty data; source errors are isolated per game. Read-only, no publishing or lineup mutation.
- `scripts/probe_current_slate.py` adds diagnostics for **only teams missing source-verified PP/PK units**, deduplicates shared official previous-game requests, and retains original coverage and `publication_ready: false`. New unit tests confirm no shift record is converted into PP1/PP2/PK1/PK2 assignment.
- [PR Offline Regression #44142994910](https://github.com/linuxdood/mainer-special/actions/runs/44142994910) **success**, code commit `c964c12de6cb1ab5afe2a09605279a62943a8b3a`; 11 games/22 participating teams, **12/22** limited previous source coverage unchanged. Official shifts queried for **9 distinct prior game IDs**, yielding shift evidence for all **10 unresolved teams**; published count `official_shiftchart_available: 10` is by *team*, not distinct game.
- Crucial constraint: NHL shift charts identify player shift intervals but **do not themselves prove a power-play/penalty-kill game state**, whether a unit played together or how PP1 vs PP2 ranking should be interpreted. They cannot fill missing PP/PK records in a readiness package without cross-reconciled gamecenter play-by-play manpower and interval overlap. Existing source gaps remain unresolved, and no staging ingest is authorized or attempted.
- **Next:** implement official gamecenter/play-by-play manpower-state intersection with validated shift intervals, stable NHL IDs from the last completed game, strict conflict checks and explicit unknowns for absent PP2 or three-skater penalty kills. Re-run all current-slate sources and `daily_readiness` before any delivery.

## Nov 17 source-gap classification and acting-bench readiness hardening — development only

- The previous read-only full-slate source probe reported **11 games / 22 clubs**, with **12 clubs** passing limited roster/previous-game/lineup source checks. Ten clubs remain incomplete: ANA, BOS, BUF, CBJ, CHI, DAL, FLA, STL, TBL, WSH. This is the verified *prior* probe count, not proof of a fully ready briefing.
- `src/observed_lineups.py` now categorizes unresolved evidence in `issue_types` without fabricating personnel: missing 5v5 line, source PP/PK unit not observed, atypical penalty-kill count, unresolved official last-game surname/role, roster identity, source-page structure and observed date. These statuses are diagnostic and **do not convert missing PP2/PK2 into verified units**. Duplicate-team evidence is permanently excluded even if a club appears three or more times in malformed slate data.
- The prior-game date parser handles genuine **December-to-January** year rollover, rejects observations from the slate date or later and observations older than 31 days; official last-game date matching remains mandatory when available.
- `scripts/probe_current_slate.py` and `src/research_coverage.py` propagate typed source blockers per club, facilitating targeted source remediation.
- `src/daily_readiness.py` now explicitly blocks a **reported acting coach with `game_day_bench_status=unconfirmed`**, including Columbus / Don Granato until confirmed, even when a dated coaching research profile is present.
- Offline regression tests cover issue classification, season-year rollover, threefold duplicate club appearance and unconfirmed acting-bench blocking. Final matching GitHub Actions run must be confirmed after docs commits.
- No staging submission, merge, production-site publication, or schedule activation. Data-quality rules remain fail-closed; verified current-slate PP/PK for all 22 clubs and full L5/L10 collection are still outstanding.
- **Next:** investigate each distinct source class (missing PP2 row, 3-skater PK, absent L4 and absent previous-game skater). Develop verifiable alternate **official gamecenter/shift-report** evidence where available, while preserving missing states; rerun full slate and full readiness before any staging ingest.

## November 17 full 11-game source probe — actual GitHub runner evidence (development only)

- Exact live-source probe code commit `be0e1502d02045322f6a4085e170a5de5d6de878`; [PR regression #44140521996](https://github.com/linuxdood/mainer-special/actions/runs/44140521996) **success**. `scripts/probe_current_slate.py` and `tests/test_current_slate_probe.py` run and test a **read-only, never-publishing** audit; an extra nonblocking step in `.github/workflows/pr-offline-regression.yml` uploads artifact `mainer-current-slate-source-probe`, **artifact ID 14354431571**. This is diagnostics, not the full `daily-data.yml` run.
- Official NHL date scoreboard returned **11 games / 22 teams**. The probe accessed all teams' official current rosters and independently reconciled official previous-game skaters/dates. **12/22** had enough lineup/PP1/PP2/PK1/PK2 evidence to pass *this limited source probe*; **10/22** failed. Full official L10/L5 re-screen, other team metrics and complete readiness were **not executed for this slate**. Thus `publication_ready: false` by design, no staging ingest.
- Missing-team diagnosis from real Nov 17 runner: **ANA** missing L4 5v5 source row; **BOS** PK2 expected four explicit roles; **BUF** PP2 surname/role Kulich/C unresolved; **CBJ** no observed PP2 row plus acting bench unconfirmed; **CHI** no PP2 observed row; **DAL** no PP2 observed row; **FLA** PP1 Tkachuk/L surname unresolved; **STL** PK1 expected four explicit roles; **TBL** missing L4 5v5 source row; **WSH** PP2 Protas/L surname unresolved. Missing observed rows are not filled from projections and roster ambiguities are not guessed. Valid 12 teams remain independently traced.
- CBJ coaching library now contains source-linked **Don Granato acting** with `game_day_bench_status=unconfirmed`, and preserved Bowness absence/return uncertainty (NHL https://www.nhl.com/news/columbus-blue-jackets-coach-rick-bowness-planning-to-return-during-road-trip). Coaching library contains **26 records**, with 22 clubs' research profiles available for today's slate, **but CBJ bench unconfirmed**, so do not claim full game-day coaching readiness. Regression test changed to assert this status explicitly.
- One initial PR test run failed due to an outdated CBJ expectation; corrected at commit `20593d49a06f0703d6af16d73245c3a3b97b87db`. The second source probe (commit `be0e1502d...`) passed PR CI and produced precise per-team failure reasons.
- Do not represent this as a complete verified 11-game briefing or refresh staging/production, and do not relax strict PP/PK data quality to achieve a misleading green state. **Next engineering task:** investigate optional 5v5 L4 omissions, three-skater penalty-kill situations and absent PP2 as source semantics; improve per-unit evidence/availability statuses and roster identity reconciliation with official gamecenter. Preserve missing/observed distinctions and approved v2.6 sections. After fixing and running the real end-to-end pipeline, only submit to staging if strict readiness genuinely passes.

## Live-slate coaching evidence expansion — November 17, 2026 (development only)

- Public Nov 17 NHL schedule cross-check identified 11 games / 22 participating clubs: LAK-BOS, CBJ-NYI, EDM-FLA, BUF-PHI, OTT-WPG, WSH-TBL, TOR-CHI, NSH-MIN, ANA-STL, DAL-VGK, CGY-SJS. This research is **not** an executed all-club data pipeline or official second-fetch completeness certification.
- Expanded `data/verified_coaching_library.json` by **21 source-linked, individually reviewed club profiles**: LAK, BOS, EDM, FLA, NYI, BUF, PHI, OTT, WPG, WSH, TBL, TOR, CHI, NSH, MIN, ANA, STL, DAL, VGK, CGY, SJS. Retained historical MTL/NYR/VAN/UTA entries unchanged, for **25 total club records**. New records include dated article provenance, separately dated November 17 research review, coaching statements and bounded interpretation; they do not assert confirmed game-day lineup, coach-specific tactical execution or PP1/PP2/PK deployment.
- Added per-article source publication chronology validation to `src/verified_coaches.py` and unit tests to verify all 21 new coaching profiles. Corrected the Toronto article's published date.
- **CBJ unresolved:** head coach Rick Bowness missed games for medical testing and Nov 17 opponent reporting says he would be absent; acting bench responsibility / tactical commentary must not be inferred as a confirmed profile. Treat CBJ as missing, so **21 of 22** current-slate clubs have coaching profile evidence. See https://www.nhl.com/islanders/news/game-preview-islanders-vs-blue-jackets-nov-17-2026 and https://www.nhl.com/news/columbus-blue-jackets-coach-rick-bowness-planning-to-return-during-road-trip .
- This is coaching research collection only, **not** a complete independently verified 11-game briefing. Independent skater histories, dated prior-game PP/PK and complete lineup data remain unproven. Strict readiness stays fail-closed. No Sites or staging payload changes, no main merge and no production schedule activation.
- **Next:** independently verify CBJ's actual Nov 17 bench leadership using official team/game reporting, produce observed prior-game line/PP1/PP2/PK1/PK2 source coverage for all 22 teams, and run full slate against strict readiness before considering a staging ingest. Recheck exact SHA GitHub regression after source and documentation changes.

## First live-slate coaching research expansion — 2026-11-17 (development only)

- Two external published schedule sources agree on **11 games / 22 participating teams** for November 17, 2026 (reference: https://www.cbssports.com/nhl/schedule/20261117/ and https://www.nhl-schedules.com/season/2026-2027/11/17/). This is *external schedule research*, **not** a successful complete pipeline run or same-day NHL API fixture reconciliation.
- Added **7 new source-reviewed individual coaching profiles** in `data/verified_coaching_library.json`: LAK / Peter Laviolette, BOS / Marco Sturm, EDM / Mike Babcock, FLA / Paul Maurice, NYI / Pete DeBoer, BUF / Lindy Ruff, PHI / Rick Tocchet. Each has an NHL/club article URL, article publication date, individual research `reviewed_on: 2026-11-17`, a sourced coaching priority and an explicitly limited interpretation. Library now holds 11 total teams (prior MTL, NYR, VAN, UTA retained).
- Code validates optional `source_published_on` chronology: a source date after its review date or a malformed date prevents coaching acceptance. Regression coverage added for new team evidence and future-dated article provenance. Original four reviewed profiles remain unchanged.
- **Important exception:** Columbus head coach Rick Bowness was reported absent for two games on health grounds, with no confirmed Nov 17 game-day return in NHL's Nov 16 report: https://www.nhl.com/news/columbus-blue-jackets-coach-rick-bowness-planning-to-return-during-road-trip . No CBJ coaching research was marked ready and no bench presence is invented.
- For Nov 17, **7/22 participating clubs now have a reviewed coaching profile**, but this is neither sufficient for full-slate readiness nor proof of actual player histories, lineups or PP/PK. Some source articles describe earlier-season coaching priorities and are reviewed on Nov 17; the distinction must remain visible.
- No changes to protected dashboard, production site, staging database or scheduled automation. The development branch PR CI must be independently checked at exact final SHA.
- **Next milestone:** cover remaining 15 participants with properly attributed club research (including coaching availability rather than just nominal coach identity), validate independent official roster/last-game and observed PP/PK sources on a real entire current slate, then perform the first strictly gated staging ingest only after complete readiness.

## Incremental source-reviewed coaching and deployment-date hardening — November 17, 2026 (dev only)

- `src/verified_coaches.py`: coaching profiles can carry an individual `reviewed_on`, overriding the legacy library-wide review date; a separately expired, future-dated or malformed team is never reused. Full-slate coaching remains all-or-nothing for readiness; mixed review dates are emitted explicitly per team rather than mislabeled as one shared date.
- `src/research_coverage.py`: evaluates each club directly via `coach_for_team` rather than manufacturing a same-team matchup for verification.
- `src/daily_readiness.py`: observed PP/PK source dates must precede the slate and match the official previous-game date when supplied. Explicit individual coaching review dates, if present, must be within seven days.
- Added regression cases for incremental review, per-team expiry, future/broken source, observed PP/PK date mismatch and stale team coaching evidence.
- **Still unverified:** only four reviewed coaching profiles currently exist; live identity verification, new sourced coverage for the remaining clubs, and reliable live full-slate PP/PK observations remain outstanding. None was guessed or represented as complete.
- Development branch only. Exact current-HEAD regression must be checked; no Sites/prod changes, staging ingestion or schedules were activated.
- **Next:** independently source/review coaches for additional participating teams and obtain full current-slate lineup/PP/PK coverage, using coverage diagnostics to track gaps. Ensure no historical fixture is presented as a current briefing.

## Full-team research coverage diagnostics and partial lineup recovery — November 17, 2026 (development only)

- `src/observed_lineups.py` now validates each side of a two-team source page independently. One team's bad jersey, outdated observed date or unresolved PP/PK unit no longer discards a separately verified opponent. Unresolved teams remain absent from trusted lineup profiles, and the strict publication readiness gate still blocks incomplete data.
- Observed lineup audit now records `expected_teams`, `verified_teams`, `missing_teams` and per-team failures. Cross-game duplicate team evidence is rejected.
- New `src/research_coverage.py` emits **non-publishing** per-team diagnostics covering official roster presence, official skater history status, sourced observed lines/PP/PK and the time-bounded source-reviewed coaching library.
- New offline regression tests check partial lineup recovery and independent per-club source deficiencies. Daily development workflow saves `dist/research_coverage.json` in both success and failure diagnostics, before readiness.
- **Important limitation:** `data/verified_coaching_library.json` currently covers only MTL, NYR, VAN and UTA, reviewed November 16. It is not full 32-club researched coverage. Historical third-party lineup URLs may no longer provide source text. We did not fabricate additional coach narratives, personnel or deployment.
- No production merge, Sites publish, staging upload or automatic schedule change. Code commit `ba4582d186fe8b5a1dfef517a7f676ee37e02062` passed [PR Offline Regression #44128658534](https://github.com/linuxdood/mainer-special/actions/runs/44128658534) after fixing two initial test failures; documentation-only commits require exact-HEAD confirmation.
- **Next:** use the coverage inventory against an actual entire current slate, prioritize source gaps, develop a durable per-club coaching review workflow and a backup independently sourceable observed PP/PK collection path. Only then seek a genuinely ready package for staging.

## Independent date-scoped NHL scoreboard reconciliation — November 17, 2026 (development only)

- New `src/official_slate_verify.py` **re-fetches the NHL web scoreboard** for the generated Eastern date and compares every regular-season game ID, both teams, exact scheduled UTC starts and game state, with duplicate/missing detection.
- A scoreboard containing started games cannot authorize a complete pregame package; legitimate zero-game days report `verified_empty` without falsely declaring a full playable briefing ready. An absent/malformed upstream source fails closed.
- `src.daily_readiness` now requires the independent schedule reconciliation report in addition to official player-history, lineup/units and coaching audits. CI workflow `.github/workflows/daily-data.yml` collects this report immediately before readiness; includes it in successful/failed-run diagnostics.
- This is a **separate acquisition from the same NHL-operated feed**, not verification against a wholly independent third-party schedule. The source's authenticity and availability remain external dependencies; full same-day club research is still not proven.
- New deterministic offline tests cover exact agreement, missing matchup, wrong team/start, started game, empty day, malformed feed and cross-UTC Eastern-day boundary.
- Exact commit/run verification must be inspected after all documentation edits. No merge, production schedule activation, Sites deployment or staging payload ingestion was performed.
- **Next:** handle zero-game dates with a dedicated safe non-briefing state in downstream workflow, add official schedule second-source checks if feasible, and execute real all-team research verification before staging delivery.

## Full-slate verification hardening — November 17, 2026 (development only)

- Tightened `src/daily_readiness.py` so missing official player-history audit always blocks readiness; each participating club must have `official_verified` history status.
- Added `game_checks` diagnostics for individual matchup structure, duplicate/missing game IDs, repeated clubs, incomplete matchup data, missing player-screening keys and inconsistent declared game counts.
- Added regression fixtures for a complete independent official-history record, missing history and duplicate game/club coverage.
- This is **structural per-game verification**, not yet an independently retrieved second NHL schedule reconciliation. No current-day verified staging upload, production publication, branch merge or unattended schedule change.
- The existing empty-slate behavior remains fail-closed; distinguishing officially confirmed no-game days is a follow-on change requiring a separate schedule source.
- First commits: `8c08176580bf14b030dbf8f89e694bc70a85d6f1`, `0f752652a501272ad6cb39824e58a0de733a331d`. Check CI on the latest resulting HEAD before accepting.
- **Next:** independently re-fetch the official NHL date-scoped schedule and reconcile exact game IDs/teams/start times with the generated slate, then expand the coaching/observed units coverage and test on the actual entire slate.

# MAINER SPECIAL — Project State and Operating Contract

**Last governance review:** 2026-11-16 (America/Toronto)  
**Repository:** `linuxdood/mainer-special` (private)  
**Development branch:** `audit/sites-consolidation-v2`  
**PR:** [#1](https://github.com/linuxdood/mainer-special/pull/1) — draft / unmerged at review  
**Last validated application baseline (not a permanent HEAD pointer):** `1b66d3e1ced528d04220cc7f44c5f77199aa6c02` (historical v2.5); **approved unpublished UX baseline:** `1ee5c634ddad89976bfc14d4a6487879d785ee60` (v2.6).  
**Last verified production-hardening code:** `9464d16fb1dda816dcfce3bd6149adc60d949b82` — [PR regression #43944933400](https://github.com/linuxdood/mainer-special/actions/runs/43944933400), 88 tests, source-enriched daily readiness 0 issues. Later documentation-only commits require their own exact-HEAD CI check.  
**Published-site URL:** https://mainer-special.linuxdood.chatgpt.site/ (private)

## Hosted staging integration verified — November 17, 2026

- User authorized an isolated hosted staging database and private staging deployment. Sites project `appgprj_6afc785046e08191bbd951dcc57fec9d` serves https://mainer-special-staging.linuxdood.chatgpt.site.
- Deployed Sites version 2, version ID `appgprj_6afc785046e08191bbd951dcc57fec9d~appgver_ac96b3ccd44c8191a00bbd7782ff5e9a`, source SHA `b38ee96ba8de056e7ed899b1809c5b3939df0bc0`, deployment `appgdep_6afc78b26c4881919fe0c396b6b4e02f` succeeded at 2026-11-17 10:54:32 EST. Sites deployment status was independently rechecked before this documentation update.
- Existing application architecture is a Fetch-style Worker with D1 binding `DB`. Production database overview exposed `picks`, `settlements`, and `snapshots`. Isolated staging also has `briefing_snapshots` and `briefing_current`. Production records were not copied into staging.
- Mounted `POST /api/briefing/ingest` and `GET /api/briefing/current` in the staging Worker. The server renders the stored briefing into the preserved v2.6 dashboard at page load. The independent major-section controls and existing ledger route are retained.
- Reference backend came from GitHub `097e92211aa7ae836076fded82c41b4fc6ae3736`, passing PR regression run `44107847244`. Sites routing adaptations were tested locally and over hosted HTTP. That GitHub run does not certify the separate adapted Sites source.
- Local disk-backed SQLite tests covered two updates without rebuilding, restart persistence, exact byte/digest retrieval, authentication failures, older/equal-time conflicting updates, invalid payload rejection, and ledger access.
- Hosted HTTP tests passed authenticated ingestion, duplicate resend, rejection of unauthorized POST/GET, exact response digest, incomplete-update rejection with last-good retention, and HTML containing the stored historical briefing and stale warning.
- Hosted fixture is the November 16 historical dashboard with **synthetic readiness evidence for transport QA**. Stored payload digest `cc76d68006e40ff95d0cfac772f414452882358fd5c96b725d58771dc0b60e54`. This test establishes delivery and storage behavior. Current-slate independent verification and browser visual QA of hosted staging remain pending.
- Staging-only service and write credentials were created and kept out of repository content. Historical-fixture mode is enabled only on the isolated staging project. No production credentials, production publication, schedule activation, or PR merge occurred.
- Earlier staging deployment used source `9cde0f8e1070f44a6e08f5ef9c95f6edea4744ef`, version 1, deployment `appgdep_6afc788857e08191879382f44a6be13e`. This is the staging code rollback reference. Its schema migrations persist across code rollback.
- **Next milestone** — submit a genuinely independently verified current briefing to staging, verify its digest/date and visible dashboard, then seek separate production rollout approval. Production MAINER SPECIAL remains a separate project `appgprj_6afa262079e48191b96ddf05ae453ec9`.

## Current state: keep evidence categories separate

| State | What we know | Evidence level |
| --- | --- | --- |
| GitHub development | Draft PR #1 continues on `audit/sites-consolidation-v2` with user-approved v2.6 and subsequent production-hardening changes; latest HEAD must be fetched anew | Direct GitHub evidence on November 16, 2026 |
| Automated regression | Last recorded hardening code `9464d16` passed 88 Python tests, HTML smoke and verified Nov 16 slate; docs handoff updates require another exact-HEAD run | Direct GitHub evidence |
| User-approved UI | v2.6 independently collapsible major sections, including repaired Montreal opportunities, previous-game Lineups, coaching and preserved v2.5 research features | User visually reviewed and approved the unpublished preview in this project conversation |
| Sites v2.6 preview | User confirmed the v2.6 unpublished Sites preview loaded, worked nicely and approved collapsible sections | User-reported; independent Sites version inspection not available from GitHub |
| Sites v2.5 publication | User reports v2.5 was published November 15, 2026 | **User-reported, NOT independently verified in this session** |
| Live Sites release SHA | Not independently observed via Sites version history | **Unverified — do not infer from PR or HTML artifact** |
| Daily GitHub collection | `.github/workflows/daily-data.yml` schedules 13:00 UTC (08:00 EST, 09:00 EDT), and also supports manual runs | Schedule configured; today's scheduled execution not verified |
| Daily Sites refresh | Not confirmed configured or active | **Not implemented/verified** |

A reported publication is important project context, but **does not authorize claiming the remote deployment has been inspected**. Never automatically downgrade to a previously discussed v2.4 state. The latest **visually user-approved preview is v2.6**, while live Sites publication remains unverified and must not be assumed to match.

## Permanent ChatGPT operating-instruction authority

**Canonical version-controlled instructions:** [docs/AI_PROJECT_INSTRUCTIONS.md](docs/AI_PROJECT_INSTRUCTIONS.md). ChatGPT Project Instructions are intentionally a short bootstrap that directs new development conversations to fetch this file and then reconcile the live PR, code, test results, protected features and separate Sites version. A cached chat summary or remembered SHA is never a substitute for actual GitHub state. Follow the most recent approved instructions and higher-priority user/system requirements.

**Document addition:** November 16, 2026; introduced on the development branch only, no Sites release or production merge.

## Non-negotiable startup reconciliation (every new chat and before edits)

1. **Fetch live GitHub state**: PR #1 (state, draft, base, head SHA), development branch and relevant files. Do not treat this document's baseline SHA as current HEAD.
2. **Read this file, `docs/PROTECTED_FEATURES.md`, and `docs/RELEASE_HISTORY.md`** before planning modifications.
3. **Match an exact commit to CI** (successful run ID, status, artifact). Success on an older commit does not validate a newer one.
4. **Check Sites separately** using actual Sites editor/version history where accessible. If inaccessible, report the last user confirmation and its verification status clearly.
5. **Reconcile differences** between GitHub branch, tests, preview and live publication. If inconsistent, pause publishing/destructive edits and report discrepancy.
6. **Inspect changed components and test contracts**; preserve approved layout and behavior, not only section headings.
7. **Run regression before recommending a Sites preview**. Use actual source SHA + exact workflow run/artifact; never guess a release number.
8. **No merges, published-site changes, schedules, connector permissions or destructive actions without user approval**.

## Protected design and integrity

See [docs/PROTECTED_FEATURES.md](docs/PROTECTED_FEATURES.md). The protected set includes Matchup Interpretation and sourced coaching intelligence; Recent Tactical Pressure; Team Profile; compact matchup tiles and L5/L10 form; Daily Shortlist; player opportunity cards and cross-market; centered expandable Lineups with PP1/PP2/PK1/PK2 and observation/projection labels; historical prospective audits; traceable sources and conservative missing-data handling.

No unsupported coach/system assertions, bookmaker value/odds, lineups, starting goalies, PP/PK deployment, probabilities or returns may be invented. All-situations and 5v5 statistics must remain clearly distinguished.

## Daily briefing repair milestone — 2026-11-16

- **Verified dev-only build:** exact commit `099fbed183dc283898f5738f452bba79cb30c22c`, successful [PR Offline Regression #43924377826](https://github.com/linuxdood/mainer-special/actions/runs/43924377826), **80 Python tests**, JavaScript smoke for both standard and complete daily previews.
- **Review artifact:** `mainer-pr-daily-official-preview` (artifact ID `14254993003`) with `Mainer_Special_Daily_Official_Preview.html`; **unpublished**. Complete Nov 16 readiness audit: `ready_for_auto_publish=True`, `issues=[]`, four roster-verified clubs and both games' **observed previous-game** lines and PP1/PP2/PK1/PK2.
- **Official-history screening:** MTL nine player-market records (was zero in uploaded Nov 16 preview), NYR seventeen, VAN eight, UTA twelve. Names resolved by official NHL player IDs against current rosters; records with missing identity are suppressed rather than guessed. Note: market records are not unique people.
- **Coaching:** four source-reviewed profiles dated 2026-11-16; reuse automatically expires after seven days without a new review. The dated commentary is evidence of published coaching priorities, not today's independently reconfirmed tactics or confirmed game-day lines.
- **Lineups:** prior-game on-ice groupings from dated daily.hockey page, cross-checked against NHL previous-game official boxscores by jersey/role; goalie list is **current roster**, not predicted starters. None is represented as tonight's confirmed lineup.
- **Source check:** one early NYR boxscore (2026020010) was excluded because of reconciliation; its most recent ten games are separately verified. Last-ten audit passed.
- **Important:** these changes are on the draft development branch only. No GitHub `main` merge, no automatic daily data deployment, no Sites preview load or publication has occurred in this session. Never call it live. The production `main` collection workflow and Sites publication remain separate and require an explicitly approved rollout.
- **Next gate:** user visually reviews `mainer-pr-daily-official-preview` in existing Sites project; check all protected sections/links and data. Then separately authorize deployment to production and evaluate unattended Sites refresh access before setting any schedule. The requested expanded-by-default major sections have since been implemented on the development branch; see the collapsible milestone below.

## Collapsible major research sections — unpublished development milestone (2026-11-16)

- The user approved the corrected November 16 preview and requested **all major sections individually collapsible, initially expanded**, retaining native Lineups behavior as the model.
- Implemented nine expanded-by-default sections: Slate overview, Daily research shortlist, Selected matchup/team form, Lineups, Team profile, Matchup interpretation/coaching, Player opportunity intelligence, Recent tactical pressure, and Prospective screening audit.
- Native `<details open>` provides keyboard-accessible section summaries and preserves each section's collapsed state during player filters and matchup changes. The generated Lineups section remembers its open/closed state across rerenders, and shortlist navigation reopens Player Opportunity Intelligence for the selected result.
- Existing market filters, roster/unit source labels, audit display and dated-November-16 sources remain intact; duplicate inner section headings are visually suppressed.
- **Validated UX change:** commit `fb5fbc6a1ebb2fc0da83ccf48307c58c4a580228`, [successful GitHub Actions regression #43927382054](https://github.com/linuxdood/mainer-special/actions/runs/43927382054), 80 Python tests, JavaScript smoke for ordinary and source-enriched previews, daily readiness issues 0.
- **Unpublished visual QA artifact:** `mainer-pr-daily-official-preview` ID `14255803504`, inside `Mainer_Special_Daily_Official_Preview.html`. It is not a published site; only the user can approve Sites preview/publishing. Subsequent docs commits must receive their own exact-SHA regression before release.
- **Review outcome:** The user loaded the v2.6 preview, confirmed collapsible sections worked nicely, and explicitly approved the layout. This is a user-reported preview review, **not evidence of live publication**. Do not merge PR #1, publish, or enable production automation without authorization.

## Production-hardening and Performance Lab foundation — development only (2026-11-16)

**User-approved direction:** prioritize repository simplification and safe production consolidation, verified daily collection, unattended site refresh and later success notifications (Telegram/email), then a separate authenticated wager/parlay research journal. The user has visually approved the v2.6 collapsible interface; published-site version and refresh behavior remain unverified here.

- Initial branch audit: `main` and `audit/sites-consolidation-v2` are diverged (**91 commits ahead, 1 behind** at audit). No destructive cleanup, merge or publication is authorized merely by documenting the plan.
- `docs/PRODUCTION_CONSOLIDATION_PLAN.md` inventories production code, immutable historic reference files, generated data, governance and cleanup candidates. `README.md` now points to this plan and the authoritative state.
- Strengthened the development workflow with `src.daily_readiness --require-complete`, **before** archival, page rendering or snapshot commit. Failed runs upload readiness and source diagnostics without committing an incomplete briefing.
- Increased validation for four correctly sized source-linked PP/PK units and source-matched coaching. Both have offline failure regression tests.
- New `src/briefing_evidence.py` freezes the first fully validated pregame research record per ET slate into `data/research_evidence/YYYY-MM-DD.json`, recording full screened matchup candidates, team context, dated lineup and coaching evidence, source metadata, plus an integrity SHA-256. No postgame hindsight substitution; no user wagers or private data stored here. Distinct from the existing shortlist-only `data/pregame_archive/`.
- **Not yet deployed**: this is all on the development branch. The exact CI result of the latest head and actual production/Sites deployment must be independently checked before release.
- **Next implementation gate:** reconcile the diverged branches, run the full data pipeline on a staging merge candidate, resolve no-game slate handling and schedule reliability, and separately verify an unattended Sites data delivery mechanism. Notifications must reflect a **verified page refresh**, not simply an Actions green check.

## Data-driven Sites delivery prototype — development only (2026-11-17)

**User authorized next-phase development**, not a production merge, live Sites publication, external hosting or unattended scheduled publishing. On November 17 the user reported the actual existing Site was still on an **older November 15 briefing without v2.6 collapsible sections**; this is user observation, not proof of GitHub deployment version.

- `src/briefing_feed.py` and tests add a fail-closed `mainer-verified-briefing-v1` read-only JSON transport, only emitted after `daily_readiness --require-complete`. It checks slate date, source date, game readiness, game/team coverage and pregame cutoff, and optionally carries the prospective backtest.
- The `src/render_matchups.py` v2.6 UI now has **optional** `--live-feed-url` support for a separately hosted HTTPS or same-origin JSON feed. The default offline self-contained dashboard stays intact. In live mode, old embedded research panels are hidden until a same-day Eastern verified package passes browser checks. Missing/stale/invalid feed shows a clear warning, not yesterday's research as fresh.
- `.github/workflows/daily-data.yml` packages `dist/verified_briefing.json` after its strict audit, but **does not deploy it**. PR CI generates `Mainer_Special_Live_Feed_Prototype.html`, pointing at the **unprovisioned** route `/api/briefing/current`. This is a QA prototype, not a functioning website update.
- `docs/LIVE_FEED_DELIVERY.md` documents endpoint security/privacy, Sites compatibility checks, independent page verification, failure behavior, alternative hosting options and the next integration gate.
- **New regression issue discovered:** the old PR preview re-ran matchup discovery for the live November 17 slate while carrying four frozen November 16 rosters; now corrected with `scripts/rescreen_frozen_preview.py`. Older third-party daily.hockey Nov 16 preview pages no longer expose the former lineup section, so their external historical refetch is a **nonblocking diagnostic**; offline tests remain strict. No source-reconciliation success is claimed for today's November 17 full slate.
- **Blocking dependency:** no connected Sites publication/storage administration is available in this development context, and no working endpoint exists yet. Verify whether the existing ChatGPT Site can host/update a same-origin, access-controlled data resource, or obtain approval for another hosting mechanism. Never embed private GitHub tokens or wager data in client HTML.
- **Further data blocker:** the verified source library/research needs expansion beyond the four November 16 clubs before the 22-club November 17 slate is complete. No fabricated coaching or PP/PK units.

**Next:** confirm a real Sites storage/update route and authorize staging-only delivery; in parallel extend current slate independent sources. Do not describe the user-facing daily briefing as automated until a verified live page updates without manual HTML publication.

## Verified Sites delivery architecture — staging-only preparation (2026-11-17)

- Official OpenAI Sites guidance documents **D1 relational storage**, local storage bindings, save-versus-deploy stages and **private-site service-to-service calls via a bypass token**. This is a viable candidate for the existing MAINER SPECIAL Site, but whether its actual project has D1, a backend route or API access is **unverified**. See [docs/LIVE_FEED_DELIVERY.md](docs/LIVE_FEED_DELIVERY.md).
- New **manual-only uploader** `scripts/push_verified_feed.py` (with focused unit tests) requires an explicit `--send`, allowlisted site hostname, site bypass token and separate API write token. It refuses to report success without matching acknowledgement digest/date. **No credentials, endpoint, scheduled upload or external changes were activated.**
- PR CI now exercises actual live-feed browser behavior: a valid same-day package loads and reveals UI; a stale package or network error leaves the historical research hidden. Historical third-party lineup pages may expire; regression diagnostics show that rather than pretending to have sourced current units.
- User's still-published November 15 page remains unchanged. **Next external handoff** is to open the existing Sites project in an authorized Sites development context, inspect the current app/version, provision a staging D1 (or proven equivalent) resource, implement authenticated `POST /api/briefing/ingest` and `GET /api/briefing/current`, then test an unpublished version against an actual verified payload. Do not publish or activate unattended collection before user approval and a separate end-to-end check.

## Staging D1 ingestion/read backend prepared — 2026-11-17

- **GitHub implementation only:** `sites/staging/briefing-api.mjs` adds a framework-neutral two-route reference for a Sites backend; `sites/staging/migrations/0001_verified_briefing.sql` defines immutable archived payloads plus a transactional last-good pointer. The actual Sites app's framework, database binding, endpoints and published version **remain unverified** in this conversation.
- `POST /api/briefing/ingest` uses a separate server-side 32+ character API write token (in addition to the Sites sign-in gate), validates the exact incoming SHA-256, current ET slate/date, data readiness, team identities/roster coverage, PP1/PP2/PK1/PK2 evidence, coaching sources and pregame times; rejects stale and replayed payloads. `GET /api/briefing/current` serves only the last accepted record with no-store caching.
- **Safety:** Supports historical fixtures only if explicitly enabled on an **unpublished staging deployment**; cannot be mistaken for a current-day production upload. No D1 binding, API routes, credentials, GitHub secret settings, scheduled upload, production merge or Sites publication was configured.
- **Regression:** `scripts/test_sites_staging.mjs` tests success, idempotent resend, unauthorized request, source gaps, stale replay, and retention of last-good after failure. [GitHub CI #44107524202](https://github.com/linuxdood/mainer-special/actions/runs/44107524202) succeeded at initial source commit `32cf7ad1c3df9847240a1e91c1224fd92d031bfe`: 104 Python tests, HTML/JS smoke, browser live-feed swap/fail-safe simulation and new D1 API test. Historical November 16 daily.hockey refetch remains an expected diagnostic failure; current-source readiness is **not** proven.
- **Next gate:** In the existing ChatGPT Sites editor, inspect the actual framework and bindings, mount the reference endpoints into an **unpublished** application revision, create/attach staging D1 **only after user authorization**, apply migration, test authenticated historical-fixture POST/readback/digest with a private staging preview, then independently verify the displayed slate. Capture exact Sites preview version and results in GitHub. Do not publish or activate recurring operations.
- **Separately needed:** broaden source verification for a full current NHL slate and make no-game/late-game behavior safe, before claiming the daily system is production-ready.

## Next authorized objective — confirmed handoff, 2026-11-16

**Next engineering phase: safe production integration and automatic daily site refresh.** The UI/feature work has passed user visual review; do not rebuild the approved dashboard.

1. **Repository cleanup:** reconcile diverged `main` and dev (91 ahead, one behind at audit); prepare non-destructive staging integration and inventory generated vs. historical files. Preserve rollback evidence before deletions.
2. **Verification:** run required completeness gate and regression on a production-candidate slate (all teams, sources, NHL IDs, PP1/PP2/PK1/PK2, dated coaching), test no-game days, collection delays and source failures. Current fail-closed gate is dev-only.
3. **Sites:** inspect actual published Sites build separately; verify an unattended data-delivery route and displayed revision/date. A GitHub Actions green check is not a Sites refresh.
4. **Notifications:** consider Telegram/email only after independently verified refresh; requires separate approval and credentials.
5. **Performance Lab:** retain immutable prospective research evidence now; future authenticated private wager/parlay journal, leg resolution and comparisons with only information available before the event, including all screened opportunities to avoid selection bias.
6. **Approvals:** do not merge PR #1, publish the Site, activate production scheduling/notifications or delete historical references without explicit approval. Verify exact HEAD CI again before release.

**Key references:** [PR #1](https://github.com/linuxdood/mainer-special/pull/1), [consolidation plan](docs/PRODUCTION_CONSOLIDATION_PLAN.md), [release/change history](docs/RELEASE_HISTORY.md), [protected features](docs/PROTECTED_FEATURES.md).

## Release protocol

Maintain [docs/RELEASE_HISTORY.md](docs/RELEASE_HISTORY.md) with evidence and dates. Software releases, daily data snapshots, Sites preview creation and Sites live publishing are four distinct actions. Each deployment entry needs an observed Sites version, live URL, source SHA, deployment time, verification method, approver, and rollback reference. **Unknown fields stay unknown**, never guessed.

When updating this contract, make the smallest possible change on the development PR. Never reset or replace the published site to “catch up” with this document.


## Research Coverage separate unpublished Sites view — November 17, 2026

User requested a separate Research Coverage preview in existing MAINER SPECIAL project `appgprj_6afa262079e48191b96ddf05ae453ec9`. Saved Sites version 6 (`appgprj_6afa262079e48191b96ddf05ae453ec9~appgver_6e4f8a00cf888191bfa837b7253cdb97`), source `9c1d3d1f18c0a4a6f666bcbb575e2d6c1c51590a`, archive SHA-256 `4fcfc266b1cccf8d56ca2aaad6837884640f52a101745b6e6cfdc6afed1ded3c`, with no deployment ID.

Added `/research-coverage` as an alias for the package HTML asset. Source package reports GitHub commit `16feb9731709bc9eae5938730ac0980c6bf4d450`, workflow `44152796298`, artifact `14359317564`. The imported page contains 11 November 17 matchups, 22 clubs, 12/22 clubs passing limited source checks, 10 clubs with gaps, and 34 HTTPS source links. Coverage is explicitly incomplete. The supplied source findings were preserved without a new independent NHL research audit.

Local browser review verified all-matchups, needs-evidence (8 games), and limited-evidence-present (3 games) filters. Opened the original homepage and ran its HTML smoke check. `public/index.html` remains byte-identical to saved v2.6 source `05d4de487104ee52a9d641294e449e39c50e1070`. The page heading and dated staging label were clarified for this view.

No verified briefing database writes, runtime credential changes, migrations, access-setting changes, or website publication were performed. Next step is user visual review of the separate unpublished coverage view. Current GitHub development HEAD was `40ad8d76f281b477d29c32aed1202053485b5015` before this documentation update. Sites build/browser checks certify the imported view only.
