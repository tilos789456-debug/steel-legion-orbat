"""
Steel Legion ORBAT site health checker.

This script hits the public + admin endpoints and surfaces detailed
diagnostics when responses are unexpected. Use it during development to catch
regressions quickly.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional

import requests


DEFAULT_BASE_URL = "http://127.0.0.1:5000"
DEFAULT_TOKEN = os.environ.get("ORBAT_API_TOKEN", "101romeo")


def build_url(base_url: str, path: str) -> str:
    if path.startswith("http"):
        return path
    if not path.startswith("/"):
        path = "/" + path
    return base_url.rstrip("/") + path


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


@dataclass
class Config:
    base_url: str
    token: str
    timeout: float


TestFunc = Callable[[requests.Session, Config, Dict[str, object]], None]


def get_args() -> Config:
    parser = argparse.ArgumentParser(description="Steel Legion ORBAT endpoint tester")
    parser.add_argument("--base-url", default=os.environ.get("SITE_BASE_URL", DEFAULT_BASE_URL), help="Base URL to target")
    parser.add_argument("--token", default=DEFAULT_TOKEN, help="Admin token (falls back to ORBAT_API_TOKEN env var)")
    parser.add_argument("--timeout", type=float, default=8.0, help="Request timeout in seconds")
    args = parser.parse_args()
    return Config(base_url=args.base_url, token=args.token, timeout=args.timeout)


def test_home_page(session: requests.Session, cfg: Config, ctx: Dict[str, object]) -> None:
    resp = session.get(build_url(cfg.base_url, "/"), timeout=cfg.timeout)
    expect(resp.status_code == 200, f"/ returned {resp.status_code}")
    expect("Steel Legion" in resp.text, "Landing page missing 'Steel Legion' marker")
    ctx["home_html_len"] = len(resp.text)


def test_people_page(session: requests.Session, cfg: Config, ctx: Dict[str, object]) -> None:
    resp = session.get(build_url(cfg.base_url, "/people"), timeout=cfg.timeout)
    expect(resp.status_code == 200, f"/people returned {resp.status_code}")
    expect("unit-tree" in resp.text or "people" in resp.text.lower(), "People page content looks wrong")


def test_admin_page(session: requests.Session, cfg: Config, ctx: Dict[str, object]) -> None:
    resp = session.get(build_url(cfg.base_url, "/admin"), timeout=cfg.timeout)
    expect(resp.status_code == 200, f"/admin returned {resp.status_code}")
    expect("admin-dashboard" in resp.text or "Operational Command" in resp.text, "Admin HTML missing dashboard marker")


def test_orbat_api(session: requests.Session, cfg: Config, ctx: Dict[str, object]) -> None:
    resp = session.get(build_url(cfg.base_url, "/orbat"), timeout=cfg.timeout)
    expect(resp.status_code == 200, f"/orbat returned {resp.status_code}")
    expect("application/json" in resp.headers.get("Content-Type", ""), "Expected JSON payload from /orbat")
    data = resp.json()
    expect(isinstance(data, dict), "/orbat payload is not a JSON object")
    members = data.get("members")
    expect(isinstance(members, list), "'members' should be a list")
    required_keys = {"id", "name", "role"}
    for idx, member in enumerate(members):
        expect(isinstance(member, dict), f"Member #{idx} is not an object")
        expect(required_keys.issubset(member.keys()), f"Member #{idx} missing required keys")
    if members:
        ctx["sample_member_id"] = members[0].get("id")
    ctx["member_count"] = len(members)


def test_dictionary_endpoint(session: requests.Session, cfg: Config, ctx: Dict[str, object], path: str, required: List[str]) -> None:
    resp = session.get(build_url(cfg.base_url, path), timeout=cfg.timeout)
    expect(resp.status_code == 200, f"{path} returned {resp.status_code}")
    expect("application/json" in resp.headers.get("Content-Type", ""), f"Expected JSON payload from {path}")
    payload = resp.json()
    expect(isinstance(payload, list), f"{path} should return a list")
    for idx, item in enumerate(payload):
        expect(isinstance(item, dict), f"{path} item #{idx} is not an object")
        expect(set(required).issubset(item.keys()), f"{path} item #{idx} missing keys {required}")
    ctx[f"{path.strip('/')}_count"] = len(payload)


def test_roles(session: requests.Session, cfg: Config, ctx: Dict[str, object]) -> None:
    test_dictionary_endpoint(session, cfg, ctx, "/roles", ["id", "name"])


def test_ranks(session: requests.Session, cfg: Config, ctx: Dict[str, object]) -> None:
    test_dictionary_endpoint(session, cfg, ctx, "/ranks", ["id", "name"])


def test_trainings(session: requests.Session, cfg: Config, ctx: Dict[str, object]) -> None:
    test_dictionary_endpoint(session, cfg, ctx, "/trainings", ["id", "name"])


def test_member_detail(session: requests.Session, cfg: Config, ctx: Dict[str, object]) -> None:
    member_id = ctx.get("sample_member_id")
    if member_id is None:
        return
    resp = session.get(build_url(cfg.base_url, f"/member/{member_id}"), timeout=cfg.timeout)
    expect(resp.status_code == 200, f"/member/{member_id} returned {resp.status_code}")
    expect("text/html" in resp.headers.get("Content-Type", ""), "Member detail should return HTML page")


def test_admin_ping(session: requests.Session, cfg: Config, ctx: Dict[str, object]) -> None:
    headers = {"Authorization": f"Bearer {cfg.token}"}
    resp = session.get(build_url(cfg.base_url, "/admin/ping"), headers=headers, timeout=cfg.timeout)
    expect(resp.status_code == 200, f"/admin/ping returned {resp.status_code}")
    expect(resp.json().get("status") == "ok", "Admin ping payload missing status=ok")


def test_admin_ping_forbidden(session: requests.Session, cfg: Config, ctx: Dict[str, object]) -> None:
    headers = {"Authorization": "Bearer invalid"}
    resp = session.get(build_url(cfg.base_url, "/admin/ping"), headers=headers, timeout=cfg.timeout)
    expect(resp.status_code == 403, f"/admin/ping should reject bad token with 403, got {resp.status_code}")


TESTS: List[tuple[str, TestFunc]] = [
    ("home_page", test_home_page),
    ("people_page", test_people_page),
    ("admin_page", test_admin_page),
    ("orbat_api", test_orbat_api),
    ("roles_api", test_roles),
    ("ranks_api", test_ranks),
    ("trainings_api", test_trainings),
    ("member_detail", test_member_detail),
    ("admin_ping", test_admin_ping),
    ("admin_ping_forbidden", test_admin_ping_forbidden),
]


def main() -> int:
    cfg = get_args()
    session = requests.Session()
    ctx: Dict[str, object] = {}
    failures: List[str] = []

    print(f"Running {len(TESTS)} checks against {cfg.base_url} (timeout={cfg.timeout}s)\n")

    for name, func in TESTS:
        start = time.perf_counter()
        try:
            func(session, cfg, ctx)
        except AssertionError as err:
            elapsed = time.perf_counter() - start
            message = f"FAIL {name:<24} {elapsed:.2f}s  {err}"
            failures.append(message)
            print(message)
        except Exception as exc:
            elapsed = time.perf_counter() - start
            message = f"ERROR {name:<23} {elapsed:.2f}s  {exc}"
            failures.append(message)
            print(message)
        else:
            elapsed = time.perf_counter() - start
            print(f"PASS {name:<24} {elapsed:.2f}s")

    print()
    if failures:
        print(f"{len(failures)} checks failed:")
        for msg in failures:
            print(f"  - {msg}")
        return 1

    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
