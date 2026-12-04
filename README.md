# Campaign Tracking & Launch Validation

**Can we trust campaign tracking before launch?** This independent portfolio project translates a marketing request into a tracking contract, SQL validation checks, and a reviewable launch-readiness decision.

All data and scenarios are synthetic. This is a demonstration of an approach, not an employer implementation, compliance certification, or production deployment.

## Start here

- [Business requirements and acceptance criteria](REQUIREMENTS.md)
- [Healthy test: decision](examples/healthy/decision.md) and [validation evidence](examples/healthy/validation.json)
- [Failed launch rehearsal: decision](examples/combined-defects/decision.md) and [exception log](examples/combined-defects/exceptions.csv)
- [Stakeholder decision memo](DECISION_MEMO.md)
- [Launch and rollback checklist](LAUNCH_CHECKLIST.md)

Download the repository and open `index.html` for the visual case study. Its links open self-contained readiness reports in `examples/`. HTML files viewed on GitHub show source; download them or enable GitHub Pages to render them. No Pages deployment is claimed here.

## Business scenario

Two fictional affiliate partners are preparing acquisition campaigns for Core and Rewards products. Marketing needs to know that click, application, approval, and funded events retain the correct campaign attribution. IT needs explicit acceptance criteria. The launch reviewer needs reproducible evidence and clear reasons to block a release.

```text
Business request -> tracking contract -> synthetic test export
                                         |
                                Python input validation
                                         |
                                SQLite integrity checks
                                         |
                            Coverage and exception review
                                         |
                     BLOCKED or READY FOR HUMAN REVIEW
                                         |
                     Human authorization remains separate
```

## What this adds beyond a dashboard

The output is a decision about whether tracking is ready for review. It demonstrates requirements translation, campaign attribution validation, defect investigation, and launch coordination. The report does not claim that a working chart proves correct instrumentation.

## Run

Python 3.10+; standard library only. No API keys, accounts, or external dependencies.

```sh
python validate.py --source data/healthy.csv --out runs/healthy-review
python validate.py --source data/combined-defects.csv --out runs/blocked-review
python -m unittest -v
```

The first command exits 0; the second intentionally exits 1. Every run requires a new output folder and writes `index.html`, `decision.md`, `validation.json`, and `exceptions.csv`. No source records are repaired, deleted, or silently deduplicated. A READY status means the configured technical checks passed; it never authorizes launch or sends communications.

Regenerate the supplied synthetic data and examples with `python build_examples.py`. That command replaces only the named generated example folders and fixtures, not `runs/`.

## Test scenarios

| Scenario | Deliberate condition | Expected outcome |
| --- | --- | --- |
| healthy | Eight journeys with legitimate funnel dropout | Ready for human review |
| duplicate-event | Replayed event ID | Blocked |
| missing-partner | Approval loses partner identifier | Blocked |
| wrong-mapping | Application uses an unapproved campaign | Blocked |
| out-of-order | Approval timestamp precedes application | Blocked |
| missing-predecessor | Funded event has no approval | Blocked |
| stale-test | Event falls outside the rehearsal window | Blocked |
| missing-coverage | No funded test for one approved mapping | Blocked |
| combined-defects | Several problems in one rehearsal | Blocked |

## Tracking contract

One CSV row is one event. `event_id` is globally unique within the supplied export. `journey_id` identifies one acquisition journey, not a person. This simplified test permits one event per journey/stage and requires a predecessor for each downstream stage. A click need not become an application; an application need not be approved or funded. Equal timestamps are permitted because source timestamps may have limited precision.

All fields are required. Times must include a timezone and fall inside the inclusive configured test window. Python normalizes times to UTC; SQL compares actual instants. Attribution must remain consistent through a journey and match an approved tuple in `campaign.json`. Every approved tuple must have at least one event at every stage for rehearsal coverage. This threshold is a test-coverage rule, not statistical evidence of conversion performance.

## Boundaries

- Missing upstream events cannot always be detected. A whole omitted journey is invisible without an independent manifest or source control totals.
- Journeys must be supplied with their relevant history; a partial export can create predecessor failures.
- Real retry semantics, multiple applications, identity resolution, late arrivals, reversals, and cross-device journeys need a richer contract.
- Attribution checks test agreement with configuration; an incorrect configuration can still pass.
- Creative approval, offer accuracy, customer communication delivery, consent, legal review, and rollback execution require separate human/system evidence.
- One defect may generate multiple exceptions. Exception count is not a count of unique defective events.

## Files

`validate.py` orchestrates validation and reporting. `checks.sql` contains the relational checks. `campaign.json` defines approved mappings and coverage. `build_examples.py` creates deterministic fixtures. `test_validation.py` verifies gates and evidence preservation. `checks.json` describes check families for the evidence artifact; it does not execute checks.

Prepared as an AI-assisted portfolio project. [Kellam Karst](https://www.linkedin.com/in/kellamkarst/) · [GitHub](https://github.com/kellamk)
