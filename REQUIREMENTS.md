# Business request and acceptance criteria

## Request

Marketing plans to launch two affiliate acquisition campaigns. Before activation, confirm that test events can be attributed to the agreed partner, campaign, and product through the funded stage. Provide evidence that business and technical reviewers can inspect.

## Event map

| Stage | Meaning in this simulation | Required predecessor |
| --- | --- | --- |
| click | Partner traffic enters campaign | None |
| application | Submitted application | click |
| approval | Approved application | application |
| funded | Funded account | approval |

These are rehearsal events, not real applications or credit decisions.

## Acceptance criteria

| ID | Requirement | Executable evidence |
| --- | --- | --- |
| AC01 | Exact schema and all identifiers populated | Python schema / row / required field checks |
| AC02 | Events have unique IDs and one event per journey/stage | duplicate_event_id / duplicate_stage SQL |
| AC03 | Attribution matches approved partner/campaign/product tuples | campaign_mapping SQL |
| AC04 | Attribution persists through each journey | attribution_continuity SQL |
| AC05 | Downstream events have chronological predecessors | missing_predecessor / event_order SQL |
| AC06 | Every approved campaign has full stage test coverage | Python coverage checks |
| AC07 | Events occur in the agreed rehearsal window | timestamp / test_window checks |
| AC08 | Failures block technical readiness and remain visible | BLOCKED status, exit code 1, exception log |
| AC09 | Earlier evidence cannot be overwritten by a normal run | Exclusive output creation; preservation test |

## Human acceptance, outside executable scope

Business owner confirms offer, creative, and partner requirements. Technical owner confirms the test export represents the implemented tracking and relevant workflow behavior. Appropriate reviewers confirm customer communication and launch requirements. A launch owner records authorization and rollback responsibility. No actual approval is represented by these fictional roles.

## Investigation example

In the combined-defects rehearsal, compare the exception log with the test export. A missing partner ID may indicate a field lost between stages; an unapproved campaign may indicate a configuration mismatch; a repeated event may indicate replay handling. These are hypotheses to investigate, not proven root causes. Correct the implementation or contract only after review, rerun the complete rehearsal, and preserve both runs.
