# SWI Historical Findings and Regression Register

**Register ID:** SWI-HFRR-0.1.0  
**Status:** INITIALIZED — historical findings recorded; corrections not yet demonstrated  
**Scope:** SWI Read-Build and related governance architecture.

## 1. Authority boundary

This register documents historical findings and examination requirements only.

It does not authorize:
- Target execution
- Repair application
- Admission
- Deployment
- Production operation

Current authority states:

| Control | Status |
|---|---|
| TARGET_EXECUTION | NOT_AUTHORIZED |
| REPAIR_APPLICATION | NOT_AUTHORIZED |
| ADMISSION | NOT_AUTHORIZED |
| DEPLOYMENT | NOT_AUTHORIZED |
| PRODUCTION_AUTHORIZED | NO |
| PROVEN | NOT_ESTABLISHED |
| SEALED | NO |

## 2. Closure doctrine

A finding must move through these states in order:

1. OPEN
2. REPRODUCED
3. REPAIR_PROPOSED
4. IMPLEMENTED
5. REGRESSION_TESTED
6. INDEPENDENTLY_VERIFIED
7. SEALED

No state may be skipped.

IMPLEMENTED does not mean PROVEN.
REGRESSION_TESTED does not mean independently verified.
SEALED does not grant production authorization.

A finding that cannot be reproduced because original evidence is missing must be marked REPRODUCTION_BLOCKED, not CLOSED.

## 3. Historical findings

The following findings are preserved from the historical examination. Their present status is unverified until the original failure is reproduced against a named revision.

### Read-Build v1.1.1

| ID | Historical finding | Historical reference | Status |
|---|---|---|---|
| RB-001 | Twelve empty directories were accepted | f224b3a — full SHA to confirm | OPEN |
| RB-002 | Git HEAD verification checks failed | f224b3a — full SHA to confirm | OPEN |
| RB-003 | Evidence-free inspection returned PASS | f224b3a — full SHA to confirm | OPEN |
| RB-004 | Twenty-two package tests passed despite the above findings | f224b3a — full SHA to confirm | OBSERVATION; not closure |

Required tests:
- Empty required directories must be rejected.
- Valid non-empty directory controls must pass.
- Missing, malformed, and mismatched Git HEAD states must be rejected.
- Evidence-free inspection must never return PASS.
- Test coverage must explicitly include these historical failures.

### Build Health and Repair Kit

| ID | Historical finding | Historical reference | Status |
|---|---|---|---|
| BHRK-001 | Invalid Python was accepted | 81d82a7 — full SHA to confirm | OPEN |
| BHRK-002 | Manifest contained 152 entries: 10 matched, 139 missing, 3 mismatched | 81d82a7 — full SHA to confirm | OPEN |
| BHRK-003 | Sixteen package tests passed despite the above findings | 81d82a7 — full SHA to confirm | OBSERVATION; not closure |

Required tests:
- Invalid Python syntax must be rejected.
- Valid Python must pass as a positive control.
- Missing, mismatched, duplicate, and unsafe manifest entries must be handled according to policy.
- Every manifest entry must be reconciled.
- Regression tests must demonstrate detection of the historical failures.

### Earlier architectural findings

| ID | Historical finding | Status |
|---|---|---|
| ARCH-001 | Unauthenticated submission endpoint | OPEN |
| ARCH-002 | Unauthenticated halt endpoint | OPEN |
| ARCH-003 | Unauthenticated recovery endpoint | OPEN |
| ARCH-004 | Formal proof was optional | OPEN |
| ARCH-005 | Replay verification was not independent | OPEN |
| ARCH-006 | Simulated witnesses shared cryptographic keys | OPEN |
| ARCH-007 | Distributed operation was simulated in one process | OPEN |
| ARCH-008 | Quorum was checked after effect rather than preventing consequence | OPEN |

Required evidence:

**ARCH-001 — Submission**
- Unauthorized submissions must be rejected before state mutation.
- Authorized submissions must have attributable audit records.

**ARCH-002 — Halt**
- Unauthorized halt requests must be rejected.
- Authorized halt requests must record identity, scope, and evidence.

**ARCH-003 — Recovery**
- Unauthorized recovery must be rejected.
- Replay and stale-token attempts must fail.
- Recovery must require explicit authority.

**ARCH-004 — Formal proof**
- Missing, invalid, stale, or mismatched proof must block protected transitions.
- A valid proof control must pass.

**ARCH-005 — Independent replay**
- An independent implementation or environment must replay immutable evidence.
- Altered inputs, ordering, and state must be detected.

**ARCH-006 — Witness keys**
- Witnesses must have independently generated key material.
- Cross-witness impersonation and shared-key configurations must be rejected.

**ARCH-007 — Distributed operation**
- Use separate processes or nodes.
- Test message loss, delay, partition, restart, duplicate delivery, and conflicting state.

**ARCH-008 — Quorum safety**
- Quorum and authorization must be established before an irreversible effect.
- Failed quorum must result in zero protected side effects.

## 4. Evidence required to close a finding

Every closure must include:

1. Finding ID.
2. Original historical report.
3. Original failing input and reproduction procedure.
4. Original repository and full commit SHA.
5. Corrective repository and full commit SHA.
6. Changed files and relevant diff.
7. Regression test identifier.
8. Complete test output and exit code.
9. Positive and negative controls.
10. Environment and dependency versions.
11. Evidence artifact paths and SHA-256 hashes.
12. Independent reviewer and review date.
13. Remaining limitations.
14. Explicit authority status.

## 5. Repository and commit reconciliation

Historical short references must not be treated as complete commit identities.

| Reference | Repository | Reconciliation |
|---|---|---|
| f224b3a | Kelronmos/SWI-PRODUCTION-READ-BUILD-CONTINUOUS | Full SHA and examined revision must be confirmed |
| 81d82a7 | Kelronmos/SWI-BUILD-HEALTH-AND-REPAIR-KIT | Full SHA and branch association must be confirmed |
| Earlier architecture findings | Exact source repository to confirm | Original reports and revisions required |

The current v1.1.1 branch head must not automatically be substituted for the historically examined revision.

## 6. Examination protocol

1. Freeze the candidate revision using its full commit SHA.
2. Retrieve the historical test inputs and report.
3. Perform read-only inspection first.
4. Reproduce each original failure in an isolated test harness.
5. Record actual output, exit code, environment, and hashes.
6. Review the corrective diff.
7. Run regression and positive-control tests.
8. Obtain independent review.
9. Update only the relevant finding state.
10. Preserve every prior finding and evidence artifact.

Do not execute the target package merely to produce a PASS result. Any separately approved test execution requires its own documented scope and authority.

## 7. Permanent preservation rule

Historical findings must never be silently deleted or overwritten.

Corrections append evidence and state transitions. Disputed findings must be marked DISPUTED with the reason and supporting evidence.

A successful build, green CI, or passing package test count cannot independently close a historical finding.

## 8. Governing principle

DATA != EVIDENCE != ADMISSION != AUTHORIZATION != ACTION

UNKNOWN != FALSE

MATCH != PERMIT != EXECUTE

TESTED != PROVEN

PROVEN != SEALED

SEALED != PRODUCTION_AUTHORIZED

CI_GREEN != SWI_AUTHORIZED

Authority travels with admission.

No automatic resumption.

**Proof Before Power. Evidence Before Conclusion.**

## 9. Evidence integrity and provenance

Every evidence artifact must be linked to:

- Its originating repository.
- Its full source commit SHA.
- Its collection timestamp in UTC.
- Its collection method and tool version.
- Its SHA-256 digest.
- Its examiner or responsible process.
- Its relationship to the finding ID.

Evidence must be immutable after admission into the register.

If an artifact is corrected, regenerated, or replaced:

- Preserve the original artifact.
- Create a new artifact.
- Record the relationship between both artifacts.
- Recalculate and record the new digest.

A hash establishes artifact integrity relative to the recorded digest.
It does not independently establish authenticity, correctness,
completeness, or authorization.
