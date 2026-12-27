# Architecture contract

## Environment separation

| Concern | Development | Staging/production |
|---|---|---|
| Application source | bind-mounted into a PHP image | copied into an immutable image |
| Image source | local Docker build | Harbor pull by release tag or digest |
| PHP | plaintext for debugging | encrypted artifact plus runtime loader when required |
| Database | disposable or isolated volume | host-attached persistent volume with binlog |
| Scheduler | one local process | one leader per deployment |
| Backup | optional test backup | scheduled backup, retention, verification, restore drill |
| Container stdout/stderr | bounded local logging, default 20m × 5 | same default; use bounded json-file if collector requires it |
| Secrets | local uncommitted `.env` | secret manager or protected host env file |

## Image set

Publish at least these images under one Harbor project and one release identifier:

```text
${HARBOR_REGISTRY}/${HARBOR_PROJECT}/app:${RELEASE_TAG}
${HARBOR_REGISTRY}/${HARBOR_PROJECT}/nginx:${RELEASE_TAG}
${HARBOR_REGISTRY}/${HARBOR_PROJECT}/db:${RELEASE_TAG}
${HARBOR_REGISTRY}/${HARBOR_PROJECT}/backup:${RELEASE_TAG}
${HARBOR_REGISTRY}/${HARBOR_PROJECT}/monitor:${RELEASE_TAG}
${HARBOR_REGISTRY}/${HARBOR_PROJECT}/logrotate:${RELEASE_TAG}
```

The `app` image is reused by the web, queue, and scheduler services. If a build has a separate worker runtime, publish it with the same release identifier and document the compatibility contract.

## Promotion flow

```text
source + lockfiles
  -> development build and tests
  -> PHP encrypted release artifact (if applicable)
  -> immutable images
  -> image scan and SBOM
  -> Harbor push
  -> staging pull and smoke test
  -> production pull by exact tag/digest
  -> health check and rollback to previous tag
```

Authenticate to Harbor before running `publish.sh`:

```sh
docker login "$HARBOR_REGISTRY"
HARBOR_REGISTRY=harbor.example.com \
HARBOR_PROJECT=platform \
RELEASE_TAG=2026.09.30-<commit> \
BUILD_CONTEXT=/path/to/prepared-release \
./publish.sh
```

`publish.sh` publishes tags only; the CI pipeline should also record image digests, scan results, and an SBOM. It defaults the application Dockerfile to `docker/php/Dockerfile.release`, so the production encryption/plaintext decision is made before publication.

The deploy host must retain the previous known-good tag until the new release has passed health checks and a rollback window has elapsed.

## Data boundaries

The production Compose file intentionally mounts only writable runtime paths. It does not mount the repository or build context. Use object storage or a shared filesystem for user-generated files when more than one web host serves the same deployment. Use a single database writer unless a real replication/failover design is separately implemented.
