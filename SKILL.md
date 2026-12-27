---
name: harbor-docker-architecture
description: Design and operate a Docker Compose delivery architecture for development and production, including Harbor image promotion, PHP source encryption, scheduled jobs, backups, bounded container logging, and multi-host deployment.
metadata:
  short-description: Harbor, Compose, PHP encryption, backup, and multi-host deployment architecture
---

# Harbor Docker Architecture

Use this skill when a project needs a repeatable Docker delivery design that separates development builds from production images, publishes immutable images to Harbor, handles PHP encryption as a release step, and documents scheduler, queue, backup, and multi-host operations.

## Required outcome

Produce an architecture decision record and an executable Compose deployment template. Keep application-specific names, domains, credentials, and business rules out of the reusable architecture unless the user explicitly asks for them.

Read the relevant references before designing:

- [architecture.md](references/architecture.md) for the environment and image contract.
- [php-encryption.md](references/php-encryption.md) when PHP code is encrypted or a loader is required.
- [operations.md](references/operations.md) for schedule, backup, restore, and multi-host procedures.

The ready-to-adapt templates are:

- [compose.harbor.yml](compose.harbor.yml) for production or staging hosts pulling immutable images from Harbor.
- [compose.dev.yml](compose.dev.yml) for local development with source mounts and build targets.
- [.env.example](.env.example) for non-secret deployment configuration.
- [publish.sh](publish.sh) for building and pushing a release set to Harbor.
- [deploy.sh](deploy.sh) for a guarded host-side pull, validation, migration, and startup flow.

## Operating rules

1. Build once, tag with an immutable release identifier, push to Harbor, and deploy by that identifier. Do not deploy `latest` in production.
2. The production image contains the application artifact. Do not bind-mount the source tree into production.
3. PHP encryption is a release-build concern: encrypt after dependency installation and before the final image is built; never put encoder licenses or plaintext release sources into a runtime image.
4. Run web, queue, and scheduler from the same application image and release tag. Heavy scheduled work should enqueue jobs rather than run synchronously in the scheduler.
5. Run exactly one scheduler leader per logical deployment. Scale queue workers horizontally; do not scale the scheduler without an explicit distributed lock/leader-election design.
6. Keep database data, binlogs, backups, application writable storage, and logs outside the container lifecycle. Verify backup contents and perform restore drills.
7. For multiple hosts, place stateless web/worker services behind a load balancer, keep one authoritative database writer, and use shared/object storage for user-generated files. A second Compose host is not automatically a database cluster.
8. Configure bounded Docker stdout/stderr logging on every service in development, staging and production: default `local`, `20m`, `5`; use bounded `json-file` only after checking collector compatibility. Separately rotate application-file logs; never truncate or rotate Docker-managed files externally. Plan container recreation and verify effective settings before rollout.
9. Treat secrets as host-injected environment files or an external secret manager. Never commit `.env`, Harbor credentials, encryption licenses, or signing keys.

## Validation

Before handoff, run `python3 scripts/check-logging.py -f compose.harbor.yml --env-file .env.example` and `python3 scripts/check-logging.py -f compose.dev.yml` (Docker Compose v2 and Python 3). Run `python3 scripts/smoke-logging.py` on an isolated Docker test host; never run against the production deployment. Then run `docker compose -f compose.harbor.yml --env-file .env.example config` and the equivalent development command. Check that every production image is pinned, all persistent paths are explicit, the scheduler is singleton, and backup/restore commands are documented. This validates Compose syntax and wiring; it does not prove application health, image availability, encryption correctness, or a successful restore.
