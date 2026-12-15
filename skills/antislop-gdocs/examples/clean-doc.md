# Q3 Postgres 16 Migration Plan

Owner: Platform Team | Target window: October 12-18, 2026 | Status: Draft for review

## Why we are migrating off Postgres 14

Our primary billing and auth cluster hit 84% connection saturation twice during the August 2026 flash sale. Query p99 latency on the `invoices` table climbed from 18ms to 240ms as soon as active connections crossed 380. Waiting is risky. Postgres 14 reaches community end-of-life in November 2026, so staying on it leaves billing without security patches before year-end.

Upgrading to Postgres 16 with PgBouncer transaction pooling fixes both issues. It cuts idle backend memory, trims connection churn during traffic spikes, and keeps peak connection headroom below 50%. We also priced out staying on Postgres 14 with larger RDS instances, which adds $1,420 per month without solving the pooling bottleneck.

## Rollout phases and rollback steps

Staging tests run for five full days before we touch production. Because logical replication keeps Postgres 14 warm during cutover, rolling back takes under three minutes if error rates climb after the DNS switch. The rollout milestones and rollback thresholds are summarized in Table 1.

##### Table 1. Postgres 16 staging and production rollout schedule

| Phase | Target Date | Scope | Rollback Trigger |
| :--- | :--- | :--- | :--- |
| Staging dry run | Oct 5, 2026 | Full schema + 48h load replay | Any query plan regression > 15% |
| PgBouncer rollout | Oct 12, 2026 | Auth and billing services | Pool wait time > 50ms |
| Production cutover | Oct 17, 2026 | Primary cluster logical switch | 5xx rate > 0.5% for 2 minutes |

As shown in Table 1, each phase has an automated rollback trigger wired to Prometheus alerts. We keep the old replica read-only for 72 hours after cutover so we can inspect slow-query logs and verify nightly batch exports before shutting down the Postgres 14 nodes.

## Open blockers for engineering leads

Two dependencies need sign-off before October 5:

1. The analytics ETL job reads a `pg_stat_activity` column renamed in Postgres 16, so Data Engineering must merge PR #412 this week.
2. Ops needs to schedule a 15-minute maintenance banner on `https://status.example.internal` for the final read-only switch.

Internal Engineering Spec - Platform Team
