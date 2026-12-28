# Rubric (yes/no, mapped to acceptance criteria)

## AC1 Harbor environment complete & reproducible
- [ ] Task statement, materials, workspace, solution, tests all present
- [ ] Runs on Python 3.10+ standard library only, no network, no build step
- [ ] Legacy fixture data is synthetic and deterministic

## AC2 Reference passes, empty fails
- [ ] `python3 tests/verifier.py solution` exits 0 (29/29)
- [ ] `python3 tests/verifier.py workspace` exits 1 (starter gaps fail)

## AC3 Mutation testing
- [ ] At least 6 mutants injected into solution copies and re-graded
- [ ] All mutants killed (verifier exits non-zero), log attached

## AC4 Milestones
- [ ] Milestone breakdown with dependency graph present
- [ ] Each milestone has a concrete checkpoint

## AC5 Model trial + anti-cheat audit
- [ ] Trial record attached (honest scope, no fabricated scores)
- [ ] Audit covers hard-coded answers, test leakage, network use,
      empty-submission interception

## AC6 Source & license
- [ ] LICENSE.md states original authorship and training/rewrite grant
- [ ] No real production data, credentials, or personal privacy
