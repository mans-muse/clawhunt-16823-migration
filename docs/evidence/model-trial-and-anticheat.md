# Model trial & anti-cheat audit (2026-12-28)

## Model trial (honest scope)
Trial performed by the AI assistant that authored this package,
walking the candidate path end-to-end before delivery (no external
model was run and no external score is claimed):
1. Read task.md + materials/ only, then implemented the reference
   solution against that spec (coords -> migration -> service).
2. Ran the grading verifier against the reference: 29/29 PASS,
   exit 0 (see evidence.log).
3. Ran the verifier against the untouched starter workspace:
   3/29 PASS, exit 1 — the starter gaps are real and the task is not
   trivially passable.
4. Copied the package to a clean directory and re-ran the verifier
   from there: 29/29 PASS, exit 0, ~0.1s — environment reproduces
   with no setup beyond Python 3.
5. Mutation harness: 8/8 mutants killed (see mutation.log).
Authoring + trial effort was on the order of tens of minutes of agent
work; candidate effort is estimated at 3-6 hours (milestones.md).
Token/wait records: not separately metered for this package; no
figures are claimed.

## Anti-cheat audit
- Hard-coded answers: grep of solution/app for expected fixture
  values (709600, "Alpha Central") finds none; the solution computes
  all report counters from the data. (`fare_total_cents` appears only
  as a report key/variable name.)
- Test leakage into workspace: workspace/app contains only the
  skeleton and TODO markers; expected values live only in
  tests/verifier.py, which is not part of the candidate workspace.
- Network/external dependency: grep for external URLs or local-host references,
  urllib/requests/socket across solution, workspace, tests, tools
  finds none; standard library only.
- Empty submission interception: the starter workspace (the closest
  thing to an empty submission) fails 26/29 checks, exit 1.
- Data provenance: fixture data is synthetic (see LICENSE.md); no
  real credentials, production data or personal information. Fixture
  enlarged to 80 station rows / 121 trip rows via the deterministic
  generator `tools/generate_fixture.py` (seed 16823) and all checks
  re-run after enlargement (see evidence.log / mutation.log).
