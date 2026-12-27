#!/usr/bin/env python3
"""Validate Docker Compose's resolved logging policy without printing secrets."""
import json
import re
import subprocess
import sys


def validate(config):
    services = config.get("services", {})
    if not services:
        return ["No services in resolved Compose config"]
    failures = []
    for name, service in services.items():
        logging = service.get("logging") or {}
        options = logging.get("options") or {}
        if logging.get("driver") not in {"local", "json-file"}:
            failures.append(f"{name}: logging must explicitly use local or json-file")
        # Require a positive integer and optional Docker byte-size suffix.
        if not re.fullmatch(r"[1-9][0-9]*[bkmgBKMG]?", str(options.get("max-size", ""))):
            failures.append(f"{name}: max-size must be a positive finite size")
        if not re.fullmatch(r"[1-9][0-9]*", str(options.get("max-file", ""))):
            failures.append(f"{name}: max-file must be a positive integer")
    return failures


def main():
    try:
        result = subprocess.run(
            ["docker", "compose", *sys.argv[1:], "config", "--format", "json"],
            capture_output=True, text=True, check=True,
        )
        config = json.loads(result.stdout)
    except (OSError, subprocess.CalledProcessError, ValueError):
        print("Cannot resolve Compose config. Check Docker Compose v2, paths and required variables.", file=sys.stderr)
        return 1
    failures = validate(config)
    for failure in failures:
        print(failure, file=sys.stderr)
    if failures:
        return 1
    print(f"Logging policy OK for {len(config['services'])} services")
    return 0


if __name__ == "__main__":
    sys.exit(main())
