# MAINER SPECIAL — Release and Deployment History

Evidence status matters. A GitHub commit, successful CI run, Sites preview and publicly served Sites release are separate facts. Never backfill missing deployment evidence.

| Version / event | Date (ET) | Source / testing | Sites status | Confidence / notes |
| --- | --- | --- | --- | --- |
| v1.6 historical Site | Before 2026-11-15 | Older hosted reference screenshot and historical project discussion | Previously published | Historical observation only; not asserted as current |
| v2.0–v2.3 development | 2026-11-15 | GitHub PR #1 and PR Offline Regression previews | Unpublished browser previews reported in project conversations | Historical progress; not live deployments |
| v2.4 visual approval | 2026-11-15 | GitHub commit `90855f2fe1cdec7fd0025b8733ef7c1e6b590eb6`; regression #43781409020 succeeded | User approved design | Approval does not equal publication |
| v2.5 tested source | 2026-11-15 | **Exact commit:** `1b66d3e1ced528d04220cc7f44c5f77199aa6c02`; successful run [#43789603522](https://github.com/linuxdood/mainer-special/actions/runs/43789603522), preview artifact `mainer-pr-regression-preview` (historical ID 14191309544) | Sites preview tested as reported in prior project conversation | Source and CI verified in GitHub; independent browser verification not accessible to this governance session |
| **v2.5 user-reported live release** | **Night of 2026-11-15** | User stated Sites v2.5 was published and tested | **Reported published** at https://mainer-special.linuxdood.chatgpt.site/ | **Not independently verified here**; actual Sites version ID, publish time, remote SHA and rollback reference **unknown** |
| Governance documentation | 2026-11-16 | PR #1 `audit/sites-consolidation-v2`; separate documentation commits after v2.5 baseline | **Not a deployment** | Documentation only; must not cause automatic Sites publication |
| v2.5 daily repair, source-enriched preview | 2026-11-16 | Commit `099fbed183dc283898f5738f452bba79cb30c22c`; successful run [#43924377826](https://github.com/linuxdood/mainer-special/actions/runs/43924377826), 80 tests, Nov 16 slate ready, artifact `mainer-pr-daily-official-preview` ID `14254993003` | **Unpublished Sites preview; user reviewed improved completeness** | Montreal player opportunities restored; observed previous-game lineups, PP/PK and reviewed coaching, not confirmed upcoming lines |
| **v2.6 collapsible UI — visually approved** | **2026-11-16** | Exact development commit `1ee5c634ddad89976bfc14d4a6487879d785ee60`; successful run [#43927668673](https://github.com/linuxdood/mainer-special/actions/runs/43927668673), preview artifact `mainer-pr-daily-official-preview` ID `14257765852` | **User confirmed unpublished preview worked and approved independently collapsible sections** | All nine major sections expanded initially, collapse independently and preserve interaction state; **no claim of live publication** |
| Production-hardening & future Performance Lab foundation | 2026-11-16 | Dev commit `9464d16fb1dda816dcfce3bd6149adc60d949b82`; successful [#43944933400](https://github.com/linuxdood/mainer-special/actions/runs/43944933400), **88 Python tests**, daily readiness 0 issues | **No Sites publication; development branch only** | Inventory and README cleanup, mandatory fail-closed completeness gate, stronger PP/PK/coach provenance and first verified pregame immutable evidence archive |
| Governance handoff reconciliation | 2026-11-16 | Documentation updates after production-hardening baseline; verify latest exact HEAD and associated CI before advancing release | **Documentation only; not deployed** | Restores accurate approved v2.6, source milestone, pending automation and user-requested Performance Lab scope to permanent change log |

| Canonical ChatGPT instructions and project bootstrap | 2026-11-16 | `docs/AI_PROJECT_INSTRUCTIONS.md` added on development branch and linked from README and PROJECT_STATE; latest exact-commit CI must be checked | **Governance only; not published** | Full instructions version-controlled in GitHub; short Project Instructions direct new conversations to fetch and verify the authoritative state |

| Data-driven briefing transport and unpublished shell prototype | 2026-11-17 | Dev-only `src/briefing_feed.py`, optional renderer `--live-feed-url`, strict date/readiness/unit tests; `docs/LIVE_FEED_DELIVERY.md`; exact final SHA/CI must be checked | **No live endpoint or Sites deployment; preview shell only** | Verified read-only JSON package is produced by the dev daily workflow only after completeness gate; Sites `/api/briefing/current` is a planned, unprovisioned path. Historical Nov 16 external lineup refetch is no longer dependable; retained as diagnostic, not proof of present-day coverage |

| Private Sites delivery adapter and browser feed QA | 2026-11-17 | Development-only `scripts/push_verified_feed.py`, `tests/test_push_verified_feed.py`, `scripts/smoke_live_feed.cjs`; exact final CI to be verified | **No endpoint created, no tokens issued, no Sites publish** | OpenAI Sites documentation confirms D1 and bypass-token mechanisms in general; actual existing Site binding/route access still unverified. Upload disabled by default; SHA-256 receipt and allowlist required |

| Staging D1 briefing API backend reference | 2026-11-17 | `sites/staging/briefing-api.mjs` and `migrations/0001_verified_briefing.sql`; [CI #44107524202](https://github.com/linuxdood/mainer-special/actions/runs/44107524202) successful, 104 Python tests + staging API smoke | **Development source only; no actual Sites route or D1 binding deployed** | Separate write authorization, SHA-256 exact receipt, atomic last-good data, source validation, replay rejection, browser live-feed tests; historical third-party lineup re-fetch remains diagnostic. Integration must be adapted to the real Sites framework and verified as an unpublished preview |

| Full-slate structural verification gate (development only) | 2026-11-17 | `src/daily_readiness.py` requires an official history audit and exposes per-game structural diagnostics; new regression coverage; exact HEAD CI pending | **Not deployed; staging untouched** | Blocks missing independent history and duplicated games/teams; official schedule second-fetch reconciliation and full current-slate collection remain unfinished |

| Independent NHL date-scoreboard reconciliation gate | 2026-11-17 | `src/official_slate_verify.py`, `tests/test_official_slate_verify.py`, required in dev daily workflow and readiness; exact final SHA/CI to be rechecked | **Development only; no Sites or production change** | Re-fetches same NHL-operated source separately, verifies all official game IDs/teams/UTC starts/state, blocks started/missing fixtures; `verified_empty` distinguishes no-game slate but remains non-publishable; live full-slate source completion not established |

| Full-team research coverage diagnostics and per-side lineup recovery | 2026-11-17 | New `src/research_coverage.py` and tests; `src/observed_lineups.py` keeps separately verified team observation if opponent fails; daily workflow stores gap report; code commit `ba4582d186` passed [CI #44128658534](https://github.com/linuxdood/mainer-special/actions/runs/44128658534) following two corrected test failures | **Development-only; no staging delivery or publication** | Verified sides remain traceable, unresolved clubs stay unverified, coaching library only 4 clubs; full current NHL slate still unverified |

| Incremental source-reviewed coach dates and verified PP/PK observation cutoff | 2026-11-17 | Coaching per-team `reviewed_on` overrides library date, time-bounded checks in readiness; observed prior-game units must match official last-game date; additional offline tests; exact CI evidence to follow | **Development-only; no Sites changes** | Four source-reviewed coaching clubs still in library; no new identities invented, full current-slate data not claimed |

| Live-slate coaching library expansion (7 clubs) | 2026-11-17 | NHL/club source-reviewed articles for LAK, BOS, EDM, FLA, NYI, BUF, PHI; individual reviewed and published dates; regression added for provenance; exact final CI to be checked | **Development only; no Sites deployment** | 7/22 participating clubs have dated coaching profiles; CBJ game-day bench uncertain; full slate not yet ready |

| November 17 NHL coaching-research expansion (21/22 clubs) | 2026-11-17 | Added 21 independently sourced, article-dated coaching reviews to a 25-club library; provenance validation and regression tests; latest SHA CI to be verified | **Development only: neither staging nor production updated** | CBJ game-day coaching not yet certified due Bowness absence; no proof of complete live player history, lineups or PP/PK observations; full-slate briefing not approved |

| Nov 17 full-slate read-only source probe, 11 games | 2026-11-17 | Current official scoreboard + NHL rosters/last-game evidence + daily.hockey observations: 12/22 clubs pass limited per-team source probe, ten have missing/ambiguous PP/PK or L4 rows. [Code CI #44140521996](https://github.com/linuxdood/mainer-special/actions/runs/44140521996) passed, artifact ID 14354431571. CBJ Don Granato reported acting, game-day bench unconfirmed. | **Diagnostic-only; no staging ingest, no production change** | Not a full-slate approved briefing; player L10/L5 official history and all readiness gates were not run end-to-end on this slate; keep last-good briefing. |

| PP/PK source gap classification, year-rollover and acting-coach readiness hardening | 2026-11-17 | Diagnostic per-team missing-unit vs identity mismatch issue types, triple duplicate club exclusion, Dec–Jan source-date cutoff test; strict readiness rejects unconfirmed acting game-day bench. Full exact-SHA CI pending at documentation commit | **Development only; no staging ingest or production Sites change** | Existing 12/22 count belongs to prior limited live probe, not a completed live briefing; unknown source personnel still unverified |

| Official NHL shiftchart source fallback feasibility (Nov 17) | 2026-11-17 | Read-only `src/official_shiftcharts.py` cross-checks exact game IDs, shift IDs and NHL player IDs. [CI #44142994910](https://github.com/linuxdood/mainer-special/actions/runs/44142994910) passed; 9 unique prior games provided official shifts for 10 unresolved clubs | **Development diagnostics only; no staging/prod updates** | 12/22 limited source coverage unchanged; shift data alone cannot verify PP1/PP2/PK1/PK2 membership or manpower; final docs-head CI must be confirmed |

| NHL gamecenter event-state + official shift overlap diagnostic | 2026-11-17 | Added `src/official_manpower_events.py` and offline tests for exact game, regulation 5v4/4v5 snapshots, period clocks and shift intersections; read-only current-slate diagnostic pipeline. Exact final SHA CI must be confirmed. | **Development-only; no staging or live change** | Event snapshots do not prove continuous PP/PK deployment, player-team assignment, unit composition or PP1/PP2/PK1/PK2 rank; full slate remains unapproved |

| NHL official gamecenter manpower-event / shift-time source probe | 2026-11-17 | `src/official_manpower_events.py` and tests: official gamecenter 5v4/4v5 regulation play snapshots reconciled to official shift-time sample, invalid shift rows excluded and reported; [CI #44145849488](https://github.com/linuxdood/mainer-special/actions/runs/44145849488) passed, 10/10 previously unresolved clubs had **partial event samples**. | **Development-only diagnostic; no staging / Sites change** | Source-complete clubs still 12/22; partial snapshots are not verified PP/PK units and cannot satisfy full readiness |

| Official previous-game NHL player/goalie ID mapping and exact manpower-event sampling | 2026-11-17 | Official boxscore skaters **and goalies** mapped to shift-chart IDs, stable teams and game IDs, plus 5v4/4v5 event snapshots; [CI #44147398592](https://github.com/linuxdood/mainer-special/actions/runs/44147398592) passed; **260/281** instantaneous events match exact skater+goalie count; 21 remain mismatched. | **Diagnostic only; no staging or live Sites changes** | These are isolated event instants, **not** confirmed PP1/PP2/PK1/PK2 groupings or durations; verified lineup coverage unchanged 12/22; docs-head CI requires confirmation |

| Unpublished current-slate research coverage HTML artifact | 2026-11-17 | `scripts/render_coverage_preview.py` renders actual official NHL schedule and per-team source-linked research/gaps, distinct from v2.6 dashboard; [PR CI #44152501378](https://github.com/linuxdood/mainer-special/actions/runs/44152501378) **passed** at `d7138f63`; artifact `mainer-current-slate-coverage-review`, ID **14360126097**, expires 2026-11-24 | **GitHub HTML artifact only; neither staging nor production deployed** | Research review explicitly incomplete, no promoted PP/PK units or loosened readiness; earlier template syntax failure fixed before green run |

| Coverage signals integrated into protected v2.6 renderer (optional matching report) | 2026-11-17 | `src/render_matchups.py` accepts `--coverage-report`, inserts limited source-coverage banner and matchup labels only on exact day/game/opponent match; deterministic tests prevent stale cross-slate or live-feed mixing; exact-head CI verification pending | **GitHub development only; no new Sites integration** | User reports standalone Research Coverage staging view passes 11-game/12-of-22/filter review; the integrated UI itself is not yet reviewed in Sites. Ingestion/readiness gates unchanged |

| **Combined current-slate v2.6 source-only HTML review** | 2026-11-17 | Official 11-game current date source-probe translated into **review-only**, fail-closed `mainer-matchups-v1` slate for original v2.6 dashboard; [CI #44159220184](https://github.com/linuxdood/mainer-special/actions/runs/44159220184) passed at code `305cb08e09ef1abbd11a17f2e51eaff8cc35ef47`; artifact `mainer-current-slate-combined-review` ID `14363220668` | **GitHub artifact only; no Sites staging or production deployment** | All original major sections preserved, but absent player picks, lineups and 5v5 metrics are explicitly unavailable rather than inferred; `publication_ready=false`, visual staging approval pending |

| Current-slate combined v2.6 official team logos and L10 form | 2026-11-17 | Reused existing `src/team_assets.py`; [PR CI #44166570760](https://github.com/linuxdood/mainer-special/actions/runs/44166570760) **SUCCESS** on code `2f8d22f5942f97a0d5ef63a3d85b700ca09a446e`; official L10 form **22/22**, official team logos **22/22**, 11 current matchups, 435,505-byte combined HTML and JavaScript smoke PASS | **Unpublished GitHub Actions artifact only; no Sites update** | User approved clean combined layout and requested logos/real information; no fabricated PP/PK or player evidence, review-only and publication_ready=false. Optional NHL header logo postponed |

## Live deployment verification checklist

Complete a new row only with these fields:

- **Sites project:** MAINER SPECIAL (existing private Site)
- **Observed Sites version:** _unknown pending Sites inspection_
- **Site version authoring/preview URL or ID:** _unknown_
- **Exactly published Git SHA and content hash:** _unknown until inspected_
- **Publish timestamp (with ET offset):** _unknown; user reports night of November 15_
- **Verified by:** _not yet independently inspected_
- **Approved by:** user, if approval explicitly given
- **Rollback location:** _unknown until captured_
- **Regression run ID for that exact code SHA:** #43789603522 for baseline v2.5, not automatic proof of deployment
- **Known data snapshot date:** _unknown until page/site inspected_

Do not promote a user report to "independently verified" without an actual Site record or observation.

## Why this ledger exists

A future conversation must not recreate outdated v2.4 instructions when v2.5 was already reviewed and reportedly published. Equally, it must not falsely state that GitHub can prove what Sites currently serves. Record provenance, uncertainty and the next verification action.

## Next planned transition — post-v2.6 approval (not yet executed)

1. Safely reconcile diverged production `main` and development PR #1; preserve approved v2.6 and previous verified snapshots. No merge without approval.
2. Exercise the new required daily source-check gate on a staging integration tree, including no-game slates and DST/scheduler failure modes; preserve failed-run diagnostics.
3. Verify the actual currently published Sites build and determine whether unattended refreshed data can be loaded into the existing site separately from software publication.
4. Prototype, test and verify end-to-end refresh at the live URL *before* any success notification. Retain last-good evidence and indicate stale data when incomplete.
5. Consider Telegram/email success and failure alerts after website refresh verification, then future authenticated wagers/parlay journal and outcome reconciliation against immutable research evidence.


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


## Research Coverage separate unpublished Sites view — November 17, 2026

User requested a separate Research Coverage preview in existing MAINER SPECIAL project `appgprj_6afa262079e48191b96ddf05ae453ec9`. Saved Sites version 6 (`appgprj_6afa262079e48191b96ddf05ae453ec9~appgver_6e4f8a00cf888191bfa837b7253cdb97`), source `9c1d3d1f18c0a4a6f666bcbb575e2d6c1c51590a`, archive SHA-256 `4fcfc266b1cccf8d56ca2aaad6837884640f52a101745b6e6cfdc6afed1ded3c`, with no deployment ID.

Added `/research-coverage` as an alias for the package HTML asset. Source package reports GitHub commit `16feb9731709bc9eae5938730ac0980c6bf4d450`, workflow `44152796298`, artifact `14359317564`. The imported page contains 11 November 17 matchups, 22 clubs, 12/22 clubs passing limited source checks, 10 clubs with gaps, and 34 HTTPS source links. Coverage is explicitly incomplete. The supplied source findings were preserved without a new independent NHL research audit.

Local browser review verified all-matchups, needs-evidence (8 games), and limited-evidence-present (3 games) filters. Opened the original homepage and ran its HTML smoke check. `public/index.html` remains byte-identical to saved v2.6 source `05d4de487104ee52a9d641294e449e39c50e1070`. The page heading and dated staging label were clarified for this view.

No verified briefing database writes, runtime credential changes, migrations, access-setting changes, or website publication were performed. Next step is user visual review of the separate unpublished coverage view. Current GitHub development HEAD was `40ad8d76f281b477d29c32aed1202053485b5015` before this documentation update. Sites build/browser checks certify the imported view only.
