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

## Next planned transition (not yet executed)

1. Confirm 2026-11-16 daily GitHub collector status, freshness, and audit.
2. Verify the current Sites published version and identify whether its data comes from fixed embedded HTML or a dynamic feed.
3. Prototype a fail-closed update path separately from software publication; never overwrite a valid data snapshot with a failed run.
4. Test an unattended refresh end-to-end before calling it automated.
5. Obtain explicit user approval before activating or publishing automation.
