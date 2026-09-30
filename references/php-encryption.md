# PHP encryption release procedure

PHP encryption is a separate build and release operation, not a runtime toggle.

## Recommended sequence

1. Resolve and install locked PHP dependencies in a controlled builder.
2. Run static checks and tests against the plaintext build.
3. Remove development-only packages and files that must not ship.
4. Encrypt only the agreed application paths with the licensed encoder. Keep the encoder license, license server credentials, and plaintext workspace outside the image build context where possible.
5. Assemble a release tree containing the encrypted PHP files, public assets, vendor files, migrations, and required runtime configuration.
6. Build the runtime image and install the matching loader for the exact PHP major/minor and CPU architecture.
7. Enable the loader with a dedicated ini file, then run `php -v`, `php -m`, a framework bootstrap check, and a minimal HTTP/queue smoke test.
8. Generate a manifest containing release tag, PHP version, encoder/loader version, source commit, checksums, and license expiry metadata (without secrets).
9. Scan and push the image to Harbor. Deploy only the resulting immutable image.

## Non-negotiable checks

- Encoder and loader versions must be compatible with the runtime PHP version and architecture.
- Never copy the encoder binary, license, or plaintext source into the final image unless the vendor requires a runtime license file; if required, inject that license as a protected secret/mount.
- Do not encrypt configuration that the runtime must parse as plain text, migrations or scripts that must be inspected/ran by the deployment operator, or files excluded by the encoder vendor contract.
- Test the encrypted image itself. A successful plaintext test does not validate the release artifact.
- Fail closed when the loader is missing or the license is expired; do not silently fall back to plaintext code.
- Keep the release manifest and image digest together so an incident can identify exactly what was deployed.

## Build contract

The repository-specific encoder command and protected license path must be supplied by the project owner. This Skill deliberately does not invent a vendor-specific command. A release pipeline should expose them as protected CI variables or a mounted secret, for example:

```text
ENCODER_COMMAND=<protected vendor command>
ENCODER_LICENSE_FILE=<protected path>
PHP_RUNTIME_VERSION=8.4
RELEASE_TAG=2026.09.30-<commit>
```

The production Compose template expects an already-built `app` image; encryption therefore cannot accidentally occur on a production host.
