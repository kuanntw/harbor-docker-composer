#!/usr/bin/env python3
"""Isolated Docker rotation smoke test; no project services or mounted data."""
import json
import subprocess
import uuid


def docker(*args):
    return subprocess.run(["docker", *args], check=True, capture_output=True, text=True, timeout=120)


def test(driver):
    name = f"harbor-logging-smoke-{uuid.uuid4().hex[:12]}"
    container = None
    try:
        # 8 MB of numbered lines exceeds the 1m × 2 test retention.
        container = docker(
            "create", "--name", name, "--network", "none",
            "--log-driver", driver, "--log-opt", "max-size=1m",
            "--log-opt", "max-file=2", "busybox:1.37.0", "sh", "-c",
            "echo FIRST_MARKER; awk 'BEGIN { for(i=0;i<8000;i++) printf \"%04d %01000d\\n\",i,0 }'; "
            "echo LAST_STDOUT; echo LAST_STDERR >&2",
        ).stdout.strip()
        docker("start", container)
        if docker("wait", container).stdout.strip() != "0":
            raise RuntimeError(f"{driver}: test process failed")
        config = json.loads(docker("inspect", "--format", "{{json .HostConfig.LogConfig}}", container).stdout)
        if config["Type"] != driver or config["Config"].get("max-size") != "1m" or config["Config"].get("max-file") != "2":
            raise RuntimeError(f"{driver}: effective driver/options differ")
        logs = docker("logs", container)
        output = logs.stdout + logs.stderr
        if "FIRST_MARKER" in output or "LAST_STDOUT" not in logs.stdout or "LAST_STDERR" not in logs.stderr:
            raise RuntimeError(f"{driver}: old output was not expired or recent output is missing")
        if len(output.encode()) >= 3 * 1024 * 1024:
            raise RuntimeError(f"{driver}: retained output exceeds smoke-test bound")
        print(f"{driver}: rotation and docker logs OK", flush=True)
    finally:
        if container:
            docker("rm", "-f", container)


if __name__ == "__main__":
    docker("pull", "busybox:1.37.0")
    for driver in ("local", "json-file"):
        test(driver)
