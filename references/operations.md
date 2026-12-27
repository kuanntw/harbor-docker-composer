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


## Container logging and rotation

- All services explicitly use Docker-managed stdout/stderr rotation. Default: `local`, `max-size=20m`, `max-file=5`. Configure `DOCKER_LOG_DRIVER=json-file` if a verified collector requires JSON; tune `DOCKER_LOG_MAX_SIZE` and `DOCKER_LOG_MAX_FILE` for the host's disk budget and replica count.
- The approximate default uncompressed retention is 100 MB per container, not a total disk limit or retention-time guarantee. File overhead, mounted logs, database/binlogs/backups, and other services require separate budgets and monitoring.
- The logrotate service handles mounted application files under `runtime/logs`, not Docker's internal logs. Do not run external truncate, rm, or logrotate jobs on Docker-managed log files. If old external cleanup jobs exist, review and retire them through normal change control. Preserve required audit logs in an independent approved collector before letting old records expire.
- Validate the resolved configuration using `python3 scripts/check-logging.py -f compose.harbor.yml --env-file .env` (Compose v2 and Python 3; does not print secrets). Run `python3 scripts/smoke-logging.py` on an isolated test Docker host to verify both supported drivers expire old output and preserve recent stdout/stderr via docker logs.
- Docker applies new log settings when a container is created, not when its configuration file is edited or the existing container is restarted. For a logging-only migration, check disk headroom and the current collector, use the same known-good image tag, preserve needed logs, and drain traffic/jobs before recreating selected stateless services one at a time. Do not use the full deploy.sh (which pulls images, starts DB, and runs migrations) for a logging-only change. Schedule scheduler/DB/backup changes separately with their normal backup and maintenance procedures; maintain singleton scheduler and never remove persistent volumes.
- After each planned recreation, inspect the effective configuration with `docker inspect --format '{{json .HostConfig.LogConfig}}' CONTAINER`, verify `docker logs --tail 20 CONTAINER`, health and collector ingestion. Restore the previous configuration and recreate if necessary; previous Docker-local log files are not restored by rollback.

References: [local driver](https://docs.docker.com/engine/logging/drivers/local/), [json-file driver](https://docs.docker.com/engine/logging/drivers/json-file/), [logging configuration](https://docs.docker.com/engine/logging/configure/).
