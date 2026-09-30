# Operations runbook

## Scheduler and queue

- Run one scheduler service per logical deployment. It owns cron-like triggering and should use an application lock such as `withoutOverlapping`.
- Run one or more queue services from the same release image. Scale queue workers independently according to backlog.
- Make jobs idempotent, retryable, and observable. Store failed jobs and alert on sustained backlog.
- During a release, deploy the application image first, then run migrations once, then restart queue workers so old workers do not process incompatible jobs.

## Backup and restore

- Perform a consistent logical database backup on a fixed interval and retain binlogs when point-in-time recovery is required.
- Write backups to a persistent host path and replicate them to a second failure domain or object storage. Local disk alone is not a backup strategy.
- After every backup, verify archive integrity and inspect expected schema/data markers. A successful command or non-empty file is insufficient.
- Run periodic restore drills into an isolated database and record recovery point objective (RPO) and recovery time objective (RTO).
- Never overwrite a live database with an unverified backup. Restore to a new database/host, validate, then perform a separately approved cutover.
- Keep backup credentials read/write only where needed; the application and nginx services should not have database root credentials.

## Multi-host patterns

### Small deployment

One host runs all Compose services and keeps database, binlog, backups, and logs on protected storage. This is simple but has a host-level single point of failure.

### Stateless web scale-out

Put two or more hosts behind a load balancer. Run web, queue, and monitor services on each host as appropriate, but keep one scheduler leader. Use a shared database endpoint and shared/object storage for uploaded files, cache/session state where required, and centralized logs.

### Database availability

Do not place two independent MariaDB containers behind a load balancer. Use a documented primary/replica or managed database topology, test failover, and update `DB_HOST`/credentials through deployment configuration.

## Release and rollback

1. Pull the exact Harbor tag/digest.
2. Validate Compose configuration and image architecture.
3. Start or update the database and wait for readiness.
4. Run one migration job with an exclusive deployment lock.
5. Start web, queue, scheduler, backup, and monitoring services.
6. Check HTTP, application bootstrap, queue, scheduler, database, and backup health.
7. On failure, stop the new release and restore the previous image tag; do not roll back a database migration automatically unless the migration is explicitly reversible and reviewed.
