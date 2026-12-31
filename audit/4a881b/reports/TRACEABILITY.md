# Requirements traceability: agent-swarm-task-4a881b (one-time schedules)

Source: plan `thoughts/taras/plans/2026-03-06-one-time-scheduled-tasks.md` (reference commit 58f2aa27d, 373 lines, phases 1–6 and Design Decisions).
Original nine gates: `tests/test_manifest.yaml` at e9ce8cf (G1–G9; weights sum 0.86 F2P, 0.30 structural/0.56 behavioural per the file).
Status key: **T** = covered by a scored test (F2P/P2P); **E** = covered only by an unscored check; **G** = gap (no test); **N/A** = not applicable.

| ID | Requirement (plan section) | Original gate | Scored test(s) | Mutant that fails it | Status |
|---|---|---|---|---|---|
| R1 | scheduleType column, NOT NULL, default 'recurring', CHECK (Phase 1, Design) | G1 | `[feature] scheduled_tasks has scheduleType NOT NULL defaulting to 'recurring'` | — (schema) | T (DB level) |
| R2 | One-time needs no cron/interval; recurring still needs one (Phase 1) | G2 | `[feature] a one-time schedule needs no cronExpression…`; `[control] a recurring schedule still requires…` | — | T |
| R3 | scheduleType must be recurring or one_time (Phase 1) | G2 | `[feature] an unknown scheduleType value is rejected` | — | T |
| R4 | Omitted scheduleType means recurring (Design, Phase 3) | G3 | `[feature] a schedule created without scheduleType is 'recurring'` | — | T |
| R5 | Existing rows migrated to 'recurring' (Phase 1 step 1, table recreation) | G1 | none | none | **G** (no migration-from-old-DB test) |
| R6 | executeSchedule: one-time disabled, nextRunAt null, lastRunAt set, no calculateNextRun (Phase 2.1) | G4 | `[feature] executing a due one-time schedule creates one task and auto-disables it`; `[feature] an auto-disabled one-time schedule does not run again` | `partial_no_executeschedule` → 25/27 | T |
| R7 | recurring execution unchanged (Phase 2.1 recurring, Design backward compat) | G4/P2P | `[control] a due recurring schedule is still rescheduled after execution` | (regression) | T (P2P) |
| R8 | recoverMissedSchedules: missed one-time fires once and disables (Phase 2.2, Phase 6.6) | G4 | `[feature] a missed one-time schedule fires once on recovery and auto-disables` (incl. existing 'recovered' tag) | `partial_no_recovery` → 26/27 | T |
| R9 | runScheduleNow: manual run of one-time disables (Phase 2.3) | G4 | `[feature] a manual run of a one-time schedule marks it completed`; reference test `executing one-time schedule auto-disables it` | `partial_no_runnow` → 24/27 | T |
| R10 | Error handler: one-time disabled on first failure, no backoff (Phase 2.4) | G4 | `[feature] a one-time schedule whose execution fails is disabled on the first failure, without backoff` (trigger-based fault injection) | `partial_no_error` → 26/27 | T |
| R11 | All execution paths check scheduleType; calculateNextRun not called for one-time (Phase 2 bold rule; P2P_NO_CALCNEXT) | G4/P2P | covered by R6, R8, R9, R10 (nextRunAt null after each path) | the R6/R8/R9/R10 mutants | T |
| R12 | create-schedule delayMs → nextRunAt ≈ now+delayMs (Phase 3.1) | G5 | `[feature] create-schedule with scheduleType one_time and delayMs computes nextRunAt…`; reference test `create one-time schedule with delayMs…` | — | T |
| R13 | create-schedule runAt → nextRunAt = runAt (Phase 3.1) | G5 | `[feature] … a future runAt stores nextRunAt equal to runAt` | — | T |
| R14 | Exactly one of delayMs/runAt for one-time (Phase 3.1 validation) | G5 | `[rejection] … neither delayMs nor runAt`; `[rejection] … both delayMs and runAt` | `mut_no_both_check` → P2P zero (0.0) | T (P2P) |
| R15 | Reject runAt in the past (Phase 3.1, Phase 6.7) | G5 | `[rejection] create-schedule rejects one_time with a runAt in the past` | `mut_no_past_check` → P2P zero (0.0) | T (P2P), **weak**: base also rejects (no cron) |
| R16 | Reject one_time + cronExpression/intervalMs (Phase 3.1, Phase 6.3) | G5 | `[feature] create-schedule rejects one_time combined with cronExpression` | — | T |
| R17 | Reject delayMs/runAt for recurring (Phase 3.1, Phase 6.4) | G5 | `[feature] create-schedule rejects delayMs for a recurring schedule` | — | T |
| R18 | HTTP POST one-time with delayMs → 201 (Phase 4.1) | G6 | `[feature] POST creates a one-time schedule from delayMs and returns 201` | — | T |
| R19 | HTTP POST one_time + cron → 400 (Phase 4 manual check) | G6 | `[feature] POST rejects one_time combined with cronExpression with 400` | — | T |
| R20 | HTTP PUT restrictions (Phase 4.2) | G6 | none | none | **G** |
| R21 | list-schedules hides executed one-time by default (Phase 3.3, Design) | G7 | `[feature] list-schedules hides executed one-time schedules by default` | — | T |
| R22 | list-schedules hideCompleted=false shows them (Phase 3.3) | G7 | `[feature] list-schedules with hideCompleted=false shows…` | — | T |
| R23 | list-schedules scheduleType filter (Phase 3.3) | G7 | `[feature] list-schedules with scheduleType=one_time returns only one-time schedules` | — | T |
| R24 | HTTP GET list filters (Phase 4.3) | G6 | N/A: base repository has no HTTP list endpoint; plan makes it conditional ("if list endpoint exists"); reference did not add one | — | N/A (documented) |
| R25 | update-schedule: scheduleType not changeable (Phase 3.2) | G9 | `[feature] update-schedule does not change scheduleType of an existing one-time schedule` | — | T (weak: reference's input schema has no scheduleType field) |
| R26 | update-schedule rejects updates to executed one-time (Phase 3.2) | G9 | `[feature] update-schedule rejects changes to a one-time schedule that has already executed` | `mut_update_executed_allowed` → 26/27 | T |
| R27 | update-schedule: updating runAt recomputes nextRunAt for un-executed one-time (Phase 3.2) | G9 | none scored. **Reference does not implement this** (its update input has no runAt field). A candidate test was not added to scoring because the authoritative reference would fail it. | — | **G / spec–reference discrepancy** |
| R28 | UI: type field, badges, filter toggle (Phase 5) | G8 (types only) | none: UI not testable with `bun test` (no DOM/UI test harness in the configured suite) | — | **G** (out of scope of the verifier) |
| R29 | One-time auto-cleanup: kept, not deleted; lastRunAt proves execution (Design) | — | R6/R9 check enabled=false and lastRunAt; deletion absence implied, not asserted | — | E |
| R30 | Phase 6 test list (7 items) | — | items 1,2,3,4,5,6,7 mapped to R12, R13, R16, R17, R6, R8, R15 | — | T |

## Semantic change from the nine-gate manifest to fifteen → now forty-one test gates

Yes, replacing the semantic gates changes scoring semantics. Specifically:

1. **Structural gates removed.** G1 (migration file content), G2 (types schema), G3 (db layer), G8 (UI types) were checked structurally in the original design (weights 0.12+0.08+0.06+0.04 = 0.30). The candidate evaluates only behaviour through tests. R1–R4 are checked at DB level, but the migration file contents, the `001_initial.sql` update, the db.ts mapping names, and the UI type are no longer scored. This is a loss of coverage for those items, not a gain.
2. **Weights removed.** The original gates carry weights; the candidate uses uniform per-test weight (F2P fraction). The original behavioural/structural split (0.56 / 0.30) no longer exists.
3. **Coverage shifted.** G5, G6, G7, G9 map to 13 feature tests, but the original gates also demanded HTTP PUT (R20), UI (R28), and migration of existing data (R5), which now have no scored test.
4. **Gain.** Each candidate gate is backed by an executed test; the original descriptions were not evidence-backed (no test ids). The candidate also zeroes reward for any P2P regression, which the original treated as penalty only (weight 0).
5. **Net:** the candidate is a behavioural-only score. It is not equivalent to the original nine-gate semantics; the difference should be decided explicitly before the task is re-registered.

## Totals
- Scored F2P (27): 7 reference one-time tests + 20 spec feature tests.
- Scored P2P (14): 8 original regression tests + 6 spec controls/rejections.
- Gaps: R5, R20, R27 (reference discrepancy), R28; N/A: R24.
