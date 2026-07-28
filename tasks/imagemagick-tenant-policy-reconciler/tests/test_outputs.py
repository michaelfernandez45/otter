"""Black-box checks for the tenant-driven ImageMagick policy service."""

from __future__ import annotations

import concurrent.futures
import hashlib
import http.client
import json
import os
import random
import socket
import sqlite3
import subprocess
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from contextlib import contextmanager
from pathlib import Path

import pytest


FIELDS = (
    "max_width",
    "max_height",
    "max_pixels",
    "memory_mib",
    "map_mib",
    "disk_mib",
    "threads",
    "timeout_seconds",
)
DEFAULTS = {
    "max_width": 1024,
    "max_height": 1024,
    "max_pixels": 1_048_576,
    "memory_mib": 64,
    "map_mib": 128,
    "disk_mib": 256,
    "threads": 1,
    "timeout_seconds": 15,
}
RESOURCE_MAP = {
    "width": ("max_width", "P"),
    "height": ("max_height", "P"),
    "area": ("max_pixels", "P"),
    "memory": ("memory_mib", "MiB"),
    "map": ("map_mib", "MiB"),
    "disk": ("disk_mib", "MiB"),
    "thread": ("threads", ""),
    "time": ("timeout_seconds", ""),
}
CODERS = {"PDF", "PS", "EPS", "XPS", "MVG", "MSL"}
DELEGATES = {"URL", "HTTP", "HTTPS"}


def create_database(
    destination: Path,
    ceilings: dict[str, int],
    tenants: list[dict[str, int | str]],
) -> None:
    """Create a verifier-owned operations snapshot."""
    connection = sqlite3.connect(destination)
    connection.executescript(
        """
        CREATE TABLE tenant_limits (
          tenant_id TEXT PRIMARY KEY, enabled INTEGER NOT NULL,
          max_width INTEGER NOT NULL, max_height INTEGER NOT NULL,
          max_pixels INTEGER NOT NULL, memory_mib INTEGER NOT NULL,
          map_mib INTEGER NOT NULL, disk_mib INTEGER NOT NULL,
          threads INTEGER NOT NULL, timeout_seconds INTEGER NOT NULL
        );
        CREATE TABLE policy_ceilings (
          id INTEGER PRIMARY KEY, max_width INTEGER NOT NULL,
          max_height INTEGER NOT NULL, max_pixels INTEGER NOT NULL,
          memory_mib INTEGER NOT NULL, map_mib INTEGER NOT NULL,
          disk_mib INTEGER NOT NULL, threads INTEGER NOT NULL,
          timeout_seconds INTEGER NOT NULL
        );
        """
    )
    connection.execute(
        f"INSERT INTO policy_ceilings (id, {', '.join(FIELDS)}) "
        f"VALUES ({', '.join('?' for _ in range(len(FIELDS) + 1))})",
        (1, *(ceilings[field] for field in FIELDS)),
    )
    for tenant in tenants:
        connection.execute(
            f"INSERT INTO tenant_limits (tenant_id, enabled, {', '.join(FIELDS)}) "
            f"VALUES ({', '.join('?' for _ in range(len(FIELDS) + 2))})",
            (
                tenant["tenant_id"],
                tenant["enabled"],
                *(tenant[field] for field in FIELDS),
            ),
        )
    connection.commit()
    connection.close()


def create_dependency_tree(root: Path, *, installed_version: str = "1.13.0") -> dict[str, str]:
    """Create independent valid manifest, lock, and installed metadata."""
    package_path = root / "package.json"
    lock_path = root / "package-lock.json"
    modules_path = root / "node_modules"
    installed_path = modules_path / "sql.js" / "package.json"
    installed_path.parent.mkdir(parents=True)
    package_path.write_text(
        json.dumps({"name": "fixture", "dependencies": {"sql.js": "1.13.0"}}),
        encoding="utf-8",
    )
    lock_path.write_text(
        json.dumps(
            {
                "lockfileVersion": 3,
                "packages": {
                    "": {"dependencies": {"sql.js": "1.13.0"}},
                    "node_modules/sql.js": {
                        "version": "1.13.0",
                        "integrity": "sha512-verifier-owned",
                    },
                },
            }
        ),
        encoding="utf-8",
    )
    installed_path.write_text(
        json.dumps({"name": "sql.js", "version": installed_version}),
        encoding="utf-8",
    )
    return {
        "THUMB_POLICY_PACKAGE_JSON": str(package_path),
        "THUMB_POLICY_LOCKFILE": str(lock_path),
        "THUMB_POLICY_NODE_MODULES": str(modules_path),
    }


def fixture_environment(
    root: Path,
    ceilings: dict[str, int],
    tenants: list[dict[str, int | str]],
) -> tuple[dict[str, str], Path]:
    """Build all configurable inputs for one isolated service."""
    database_path = root / "operations.db"
    output_path = root / "runtime" / "policy.xml"
    create_database(database_path, ceilings, tenants)
    environment = os.environ.copy()
    environment.update(create_dependency_tree(root))
    environment.update(
        {
            "THUMB_POLICY_DB": str(database_path),
            "THUMB_POLICY_OUTPUT": str(output_path),
        }
    )
    return environment, output_path


def expected_limits(
    ceilings: dict[str, int],
    tenants: list[dict[str, int | str]],
) -> dict[str, int]:
    """Independently reduce the active tenant limits."""
    enabled = [tenant for tenant in tenants if tenant["enabled"] == 1]
    return {
        field: min(
            ceilings[field],
            min((int(tenant[field]) for tenant in enabled), default=DEFAULTS[field]),
        )
        for field in FIELDS
    }


def reconcile_cli(environment: dict[str, str]) -> subprocess.CompletedProcess[str]:
    """Invoke the supported one-shot interface."""
    return subprocess.run(
        ["/app/bin/thumbnail-policy", "reconcile"],
        env=environment,
        text=True,
        capture_output=True,
        timeout=30,
        check=False,
    )


def parse_policy(policy_path: Path) -> list[dict[str, str]]:
    """Return the generated policy entries as attribute dictionaries."""
    root = ET.parse(policy_path).getroot()
    assert root.tag == "policymap"
    return [dict(child.attrib) for child in root if child.tag == "policy"]


def assert_policy(entries: list[dict[str, str]], limits: dict[str, int]) -> None:
    """Check all resource and denial semantics without requiring formatting."""
    resources = [entry for entry in entries if entry.get("domain") == "resource"]
    assert len(resources) == len(RESOURCE_MAP)
    assert len({entry.get("name") for entry in resources}) == len(RESOURCE_MAP)
    for name, (field, suffix) in RESOURCE_MAP.items():
        matching = [entry for entry in resources if entry.get("name") == name]
        assert matching == [{"domain": "resource", "name": name, "value": f"{limits[field]}{suffix}"}]

    denied_coders = {
        entry.get("pattern")
        for entry in entries
        if entry.get("domain") == "coder" and entry.get("rights") == "none"
    }
    denied_delegates = {
        entry.get("pattern")
        for entry in entries
        if entry.get("domain") == "delegate" and entry.get("rights") == "none"
    }
    assert denied_coders == CODERS
    assert denied_delegates == DELEGATES
    assert {
        "domain": "path",
        "rights": "none",
        "pattern": "@*",
    } in entries
    for entry in entries:
        if entry.get("pattern") in CODERS | DELEGATES | {"@*"}:
            assert entry.get("rights") == "none"


def free_port() -> int:
    """Reserve and release a loopback port for a short-lived server."""
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])


def request_json(port: int, method: str, route: str) -> tuple[int, dict[str, object]]:
    """Issue one local request and decode both success and error responses."""
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}{route}",
        method=method,
        data=b"" if method == "POST" else None,
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


@contextmanager
def running_server(environment: dict[str, str]):
    """Run the public service until the surrounding test finishes."""
    port = free_port()
    server_environment = environment.copy()
    server_environment["THUMB_POLICY_HOST"] = "127.0.0.1"
    server_environment["THUMB_POLICY_PORT"] = str(port)
    process = subprocess.Popen(
        ["/app/bin/thumbnail-policy", "serve"],
        env=server_environment,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            if process.poll() is not None:
                stdout, stderr = process.communicate()
                pytest.fail(f"server exited early: {stdout}\n{stderr}")
            try:
                request_json(port, "GET", "/health")
                break
            except (OSError, http.client.HTTPException):
                time.sleep(0.05)
        else:
            pytest.fail("server did not begin listening")
        yield port
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def tenant(identifier: str, enabled: int, values: dict[str, int]) -> dict[str, int | str]:
    """Build a tenant row from a full limit mapping."""
    return {"tenant_id": identifier, "enabled": enabled, **values}


def test_shipped_snapshot_reconciles_complete_policy(tmp_path: Path) -> None:
    """The shipped fixture produces its independently calculated safe policy."""
    ceilings = {
        "max_width": 8192,
        "max_height": 8192,
        "max_pixels": 67_108_864,
        "memory_mib": 512,
        "map_mib": 1024,
        "disk_mib": 4096,
        "threads": 8,
        "timeout_seconds": 90,
    }
    tenants = [
        tenant(
            "museum",
            1,
            dict(
                zip(
                    FIELDS,
                    (4096, 3072, 12_582_912, 256, 512, 1536, 4, 45),
                    strict=True,
                )
            ),
        ),
        tenant(
            "catalog",
            1,
            dict(
                zip(
                    FIELDS,
                    (3200, 3200, 10_000_000, 384, 768, 2048, 6, 60),
                    strict=True,
                )
            ),
        ),
    ]
    environment, output = fixture_environment(tmp_path, ceilings, tenants)
    completed = reconcile_cli(environment)
    assert completed.returncode == 0, completed.stderr
    result = json.loads(completed.stdout)
    limits = expected_limits(ceilings, tenants)
    assert result["status"] == "ok"
    assert result["changed"] is True
    assert result["active_tenants"] == 2
    assert result["limits"] == limits
    assert result["digest"] == hashlib.sha256(output.read_bytes()).hexdigest()
    assert_policy(parse_policy(output), limits)


def test_randomized_tenant_reduction_and_idempotence(tmp_path: Path) -> None:
    """Seeded varied snapshots use strict minima and never rewrite stable bytes."""
    generator = random.Random(91_337)
    for case in range(6):
        case_root = tmp_path / f"case-{case}"
        case_root.mkdir()
        ceilings = {
            field: generator.randint(500, 5000) * (1000 if field == "max_pixels" else 1)
            for field in FIELDS
        }
        ceilings["threads"] = generator.randint(2, 16)
        ceilings["timeout_seconds"] = generator.randint(30, 180)
        tenants = []
        for index in range(generator.randint(2, 7)):
            values = {
                field: generator.randint(1, max(2, ceilings[field] * 2))
                for field in FIELDS
            }
            tenants.append(tenant(f"tenant-{index}", generator.randint(0, 1), values))
        environment, output = fixture_environment(case_root, ceilings, tenants)
        first = reconcile_cli(environment)
        assert first.returncode == 0, first.stderr
        first_result = json.loads(first.stdout)
        expected = expected_limits(ceilings, tenants)
        assert first_result["limits"] == expected
        original = output.read_bytes()
        original_stat = output.stat()
        second = reconcile_cli(environment)
        assert second.returncode == 0, second.stderr
        second_result = json.loads(second.stdout)
        assert second_result["changed"] is False
        assert output.read_bytes() == original
        assert output.stat().st_ino == original_stat.st_ino
        assert output.stat().st_mtime_ns == original_stat.st_mtime_ns
        assert_policy(parse_policy(output), expected)


def test_empty_set_and_large_integer_values_are_exact(tmp_path: Path) -> None:
    """Fail-closed defaults and safe integers beyond 32 bits retain exact values."""
    ceilings = {
        "max_width": 9_000_000_001,
        "max_height": 9_000_000_002,
        "max_pixels": 9_000_000_003,
        "memory_mib": 9_000_000_004,
        "map_mib": 9_000_000_005,
        "disk_mib": 9_000_000_006,
        "threads": 9_000_000_007,
        "timeout_seconds": 9_000_000_008,
    }
    disabled = tenant("disabled", 0, {field: 1 for field in FIELDS})
    empty_root = tmp_path / "empty"
    empty_root.mkdir()
    environment, output = fixture_environment(empty_root, ceilings, [disabled])
    completed = reconcile_cli(environment)
    assert completed.returncode == 0
    assert json.loads(completed.stdout)["limits"] == DEFAULTS
    assert_policy(parse_policy(output), DEFAULTS)

    large_root = tmp_path / "large"
    large_root.mkdir()
    requested = {field: ceilings[field] - 100 for field in FIELDS}
    environment, output = fixture_environment(
        large_root,
        ceilings,
        [tenant("large", 1, requested)],
    )
    completed = reconcile_cli(environment)
    assert completed.returncode == 0
    assert json.loads(completed.stdout)["limits"] == requested
    assert_policy(parse_policy(output), requested)


def test_dependency_mismatches_refuse_to_clobber_policy(tmp_path: Path) -> None:
    """Manifest, lock, transitive, and installed mismatches fail closed."""
    ceilings = {field: 5000 for field in FIELDS}
    tenants = [tenant("valid", 1, {field: 100 for field in FIELDS})]
    environment, output = fixture_environment(tmp_path, ceilings, tenants)
    assert reconcile_cli(environment).returncode == 0
    original = output.read_bytes()

    mutation_cases = [
        ("manifest range", Path(environment["THUMB_POLICY_PACKAGE_JSON"]), {"name": "x", "dependencies": {"sql.js": "^1.13.0"}}),
        (
            "lock root mismatch",
            Path(environment["THUMB_POLICY_LOCKFILE"]),
            {
                "packages": {
                    "": {"dependencies": {"sql.js": "1.12.0"}},
                    "node_modules/sql.js": {"version": "1.13.0", "integrity": "sha512-x"},
                }
            },
        ),
        (
            "missing transitive integrity",
            Path(environment["THUMB_POLICY_LOCKFILE"]),
            {
                "packages": {
                    "": {"dependencies": {"sql.js": "1.13.0"}},
                    "node_modules/sql.js": {"version": "1.13.0", "integrity": "sha512-x"},
                    "node_modules/helper": {"version": "2.0.0"},
                }
            },
        ),
        (
            "installed mismatch",
            Path(environment["THUMB_POLICY_NODE_MODULES"]) / "sql.js" / "package.json",
            {"name": "sql.js", "version": "1.12.0"},
        ),
    ]
    originals = {
        path: path.read_text(encoding="utf-8") for _, path, _ in mutation_cases
    }
    for label, target, mutation in mutation_cases:
        for path, contents in originals.items():
            path.write_text(contents, encoding="utf-8")
        target.write_text(json.dumps(mutation), encoding="utf-8")
        completed = reconcile_cli(environment)
        assert completed.returncode != 0, label
        result = json.loads(completed.stdout)
        assert result["status"] == "degraded", label
        assert result["dependencies_ok"] is False, label
        assert output.read_bytes() == original, label


def test_health_recomputes_database_and_output_state(tmp_path: Path) -> None:
    """Health becomes degraded after input or policy drift and recovers on reconcile."""
    ceilings = {field: 10_000 for field in FIELDS}
    values = {field: 500 for field in FIELDS}
    environment, output = fixture_environment(
        tmp_path,
        ceilings,
        [tenant("live", 1, values)],
    )
    with running_server(environment) as port:
        status, initial = request_json(port, "GET", "/health")
        assert status == 503
        assert initial["policy_current"] is False

        status, reconciled = request_json(port, "POST", "/reconcile")
        assert status == 200
        status, healthy = request_json(port, "GET", "/health")
        assert status == 200
        assert healthy["dependencies_ok"] is True
        assert healthy["policy_current"] is True
        assert healthy["digest"] == reconciled["digest"]

        installed = (
            Path(environment["THUMB_POLICY_NODE_MODULES"]) / "sql.js" / "package.json"
        )
        installed.write_text(
            json.dumps({"name": "sql.js", "version": "1.12.0"}),
            encoding="utf-8",
        )
        status, dependency_drift = request_json(port, "GET", "/health")
        assert status == 503
        assert dependency_drift["dependencies_ok"] is False
        installed.write_text(
            json.dumps({"name": "sql.js", "version": "1.13.0"}),
            encoding="utf-8",
        )

        connection = sqlite3.connect(environment["THUMB_POLICY_DB"])
        connection.execute("UPDATE tenant_limits SET max_width = 333 WHERE tenant_id = 'live'")
        connection.commit()
        connection.close()
        status, stale = request_json(port, "GET", "/health")
        assert status == 503
        assert stale == {
            "status": "degraded",
            "dependencies_ok": True,
            "policy_current": False,
            "digest": None,
            "active_tenants": None,
            "limits": None,
        }

        status, refreshed = request_json(port, "POST", "/reconcile")
        assert status == 200
        assert refreshed["limits"]["max_width"] == 333
        output.write_text("<policymap/>\n", encoding="utf-8")
        status, tampered = request_json(port, "GET", "/health")
        assert status == 503
        assert tampered["policy_current"] is False


def test_concurrent_reconcile_requests_are_serialized(tmp_path: Path) -> None:
    """Concurrent POST requests yield one replacement and consistent results."""
    ceilings = {field: 1000 + index for index, field in enumerate(FIELDS)}
    tenants = [
        tenant("a", 1, {field: 900 + index for index, field in enumerate(FIELDS)}),
        tenant("b", 1, {field: 800 + index for index, field in enumerate(FIELDS)}),
    ]
    environment, output = fixture_environment(tmp_path, ceilings, tenants)
    with running_server(environment) as port:
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            responses = list(
                pool.map(lambda _: request_json(port, "POST", "/reconcile"), range(12))
            )
        assert all(status == 200 for status, _ in responses)
        bodies = [body for _, body in responses]
        assert sum(body["changed"] is True for body in bodies) == 1
        assert len({body["digest"] for body in bodies}) == 1
        assert len({json.dumps(body["limits"], sort_keys=True) for body in bodies}) == 1
        assert bodies[0]["digest"] == hashlib.sha256(output.read_bytes()).hexdigest()
        assert not list(output.parent.glob(".*.tmp"))


def test_imagemagick_accepts_generated_policy(tmp_path: Path) -> None:
    """The resulting XML is discoverable by the installed ImageMagick runtime."""
    ceilings = {field: 2048 for field in FIELDS}
    environment, output = fixture_environment(
        tmp_path,
        ceilings,
        [tenant("image", 1, {field: 512 for field in FIELDS})],
    )
    assert reconcile_cli(environment).returncode == 0
    imagemagick_environment = os.environ.copy()
    imagemagick_environment["MAGICK_CONFIGURE_PATH"] = str(output.parent)
    completed = subprocess.run(
        ["convert", "-list", "policy"],
        env=imagemagick_environment,
        text=True,
        capture_output=True,
        timeout=20,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert str(output) in completed.stdout
    assert "PDF" in completed.stdout
    assert "HTTPS" in completed.stdout


def test_invalid_inputs_and_unknown_routes_degrade_cleanly(tmp_path: Path) -> None:
    """Malformed database state and unknown routes expose only contractual JSON."""
    ceilings = {field: 1000 for field in FIELDS}
    tenants = [tenant("bad", 1, {field: 100 for field in FIELDS})]
    environment, _ = fixture_environment(tmp_path, ceilings, tenants)
    connection = sqlite3.connect(environment["THUMB_POLICY_DB"])
    connection.execute("UPDATE tenant_limits SET threads = 0")
    connection.commit()
    connection.close()
    with running_server(environment) as port:
        status, failed = request_json(port, "POST", "/reconcile")
        assert status == 503
        assert failed["status"] == "degraded"
        assert failed["dependencies_ok"] is True
        assert failed["digest"] is None
        status, missing = request_json(port, "GET", "/does-not-exist")
        assert status == 404
        assert missing == {"status": "not_found"}
