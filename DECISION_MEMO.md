# Launch recommendation

**Hold the combined-defects rehearsal. The healthy rehearsal is eligible for human review.** Neither result constitutes production launch approval.

## Decision and evidence

The simulated campaign requires consistent partner/campaign/product attribution from click through funded account. The combined-defects export contains an unapproved campaign mapping, a missing partner identifier, a repeated event, and an invalid stage sequence. These defects can distort attribution and funnel reporting. Review the generated exception log for the precise records and checks.

The healthy example passes the configured integrity and minimum coverage checks, including legitimate dropouts between funnel stages. It establishes consistency within the supplied test export, not proof that real tracking captures every event.

## Tradeoffs

Blocking launch can delay acquisition activity, but proceeding with known tracking defects can impair performance measurement and partner discussions. The strict one-event-per-stage rule is appropriate for this rehearsal contract. A real system with legitimate retries needs documented deduplication semantics rather than a blanket rejection rule.

## Next actions

1. Assign each exception to a technical or configuration owner and investigate the cause.
2. Agree any contract changes with the business owner before implementation.
3. Rerun the full rehearsal into a new evidence folder and review differences.
4. Confirm offer, creative, customer communication, and rollback requirements separately.
5. Obtain explicit business and technical authorization before activation.

## Monitoring after a hypothetical launch

During initial ramp, review freshness, duplicate rates, mapping failures, unexplained attribution changes, and source-to-report totals at an agreed cadence. Monitor application, approval, and funded counts with conversion lag in mind. Agree thresholds and pause authority before activation; this demo does not invent operational tolerances or automatically pause campaigns.
