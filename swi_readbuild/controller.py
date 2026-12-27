#!/usr/bin/env python3
import argparse
import ast
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import tomllib
import uuid
from pathlib import Path, PurePosixPath

VERSION = "1.0.0"

REPOS = [
    "SWI-REPOSITORY-GOVERNANCE",
    "SWI-MICROKERNEL",
    "SWI-HUMAN-AUTHORITY",
    "SWI-DEVICE-REGISTRY",
    "SWI-HANDSHAKE-SCOREBOARD",
    "SWI-S9-MAZE-LOCK",
    "SWI-ENCRYPTION",
    "SWI-CA-REGISTRY",
    "SWI-VPN",
    "SWI-FIREFLY",
    "SWI-MESH",
    "SWI-HARDWARE-CAPTURE",
]

EXCLUDED = {
    ".git", ".venv", "venv", "__pycache__",
    ".pytest_cache", ".mypy_cache", ".tox",
    "node_modules", "build", "dist", ".gradle"
}

MAX_FILE = 8 * 1024 * 1024
MAX_FILES = 20000

POLICY = {
    "mode": "READ_ONLY_INSPECT_AND_SANDBOX_SNAPSHOT",
    "never_execute_target_code": True,
    "never_execute_target_tests": True,
    "never_execute_build_hooks": True,
    "never_modify_target_repositories": True,
    "never_apply_repairs": True,
    "never_admit": True,
    "never_authorize_execution": True,
    "never_deploy": True,
    "never_delete_historical_evidence": True,
    "commonsense_can_authorize": False,
    "production_authorized": "NO",
    "proven": "NOT_ESTABLISHED",
    "sealed": "NO",
}

def utc():
    return datetime.datetime.now(
        datetime.timezone.utc
    ).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def digest(data):
    return hashlib.sha256(data).hexdigest()

def git_read(repo, *args):
    try:
        p = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            timeout=15,
            check=False
        )
        return {
            "returncode": p.returncode,
            "stdout": p.stdout.strip(),
            "stderr": p.stderr.strip()[:500]
        }
    except Exception as exc:
        return {
            "returncode": 127,
            "stdout": "",
            "stderr": str(exc)[:500]
        }

def inspect_repo(repo):
    result = {
        "repository": repo.name,
        "exists": repo.is_dir(),
        "files": 0,
        "bytes": 0,
        "inventory": [],
        "findings": [],
        "checks": {},
        "git": {},
        "status": "MISSING",
    }

    if not repo.is_dir():
        result["findings"].append({
            "severity": "BLOCKED",
            "code": "REPOSITORY_MISSING"
        })
        return result

    result["git"] = {
        "branch": git_read(repo, "branch", "--show-current"),
        "head": git_read(repo, "rev-parse", "HEAD"),
        "status": git_read(repo, "status", "--short"),
        "remote": git_read(repo, "remote", "-v"),
    }

    ast_fail = []
    json_fail = []
    toml_fail = []
    py_count = json_count = toml_count = 0
    symlinks = []
    oversized = []

    for current, dirs, files in os.walk(
        repo, topdown=True, followlinks=False
    ):
        dirs[:] = sorted(
            d for d in dirs if d not in EXCLUDED
        )

        current_path = Path(current)

        for name in list(dirs):
            p = current_path / name
            if p.is_symlink():
                symlinks.append(str(p.relative_to(repo)))
                dirs.remove(name)

        for name in sorted(files):
            p = current_path / name
            rel = p.relative_to(repo).as_posix()

            try:
                if p.is_symlink() or not p.is_file():
                    continue

                size = p.stat().st_size

                if size > MAX_FILE:
                    oversized.append(rel)
                    continue

                if result["files"] >= MAX_FILES:
                    result["findings"].append({
                        "severity": "REVIEW",
                        "code": "FILE_COUNT_CAP_REACHED"
                    })
                    break

                data = p.read_bytes()

                result["inventory"].append({
                    "path": rel,
                    "bytes": len(data),
                    "sha256": digest(data)
                })

                result["files"] += 1
                result["bytes"] += len(data)

                if p.suffix.lower() == ".py":
                    py_count += 1
                    try:
                        ast.parse(data.decode("utf-8"), filename=rel)
                    except Exception as exc:
                        ast_fail.append({
                            "path": rel,
                            "error": str(exc)[:300]
                        })

                elif p.suffix.lower() == ".json":
                    json_count += 1
                    try:
                        json.loads(data.decode("utf-8"))
                    except Exception as exc:
                        json_fail.append({
                            "path": rel,
                            "error": str(exc)[:300]
                        })

                elif p.name == "pyproject.toml":
                    toml_count += 1
                    try:
                        tomllib.loads(data.decode("utf-8"))
                    except Exception as exc:
                        toml_fail.append({
                            "path": rel,
                            "error": str(exc)[:300]
                        })

            except OSError as exc:
                result["findings"].append({
                    "severity": "REVIEW",
                    "code": "READ_ERROR",
                    "path": rel,
                    "error": str(exc)[:300]
                })

    result["inventory"].sort(key=lambda x: x["path"])

    if symlinks:
        result["findings"].append({
            "severity": "REVIEW",
            "code": "SYMLINKS_SKIPPED",
            "paths": symlinks[:200]
        })

    if oversized:
        result["findings"].append({
            "severity": "REVIEW",
            "code": "OVERSIZED_FILES_SKIPPED",
            "paths": oversized[:200]
        })

    result["checks"] = {
        "python_ast": {
            "files": py_count,
            "failures": ast_fail,
            "status": "PASS" if not ast_fail else "FAIL"
        },
        "json": {
            "files": json_count,
            "failures": json_fail,
            "status": "PASS" if not json_fail else "FAIL"
        },
        "pyproject_toml": {
            "files": toml_count,
            "failures": toml_fail,
            "status": "PASS" if not toml_fail else "FAIL"
        }
    }

    result["status"] = (
        "FAIL" if ast_fail or json_fail or toml_fail else "PASS"
    )
    return result

def snapshot(repo_result, repo, snapshot_root):
    dest = snapshot_root / repo.name

    if dest.exists():
        return {"status": "BLOCKED", "reason": "DESTINATION_EXISTS"}

    dest.mkdir(parents=True)

    copied = 0
    failures = []

    for item in repo_result["inventory"]:
        rel = PurePosixPath(item["path"])

        if rel.is_absolute() or ".." in rel.parts or not rel.parts:
            failures.append(item["path"] + ":UNSAFE_PATH")
            continue

        source = repo.joinpath(*rel.parts)
        target = dest.joinpath(*rel.parts)

        try:
            if source.is_symlink() or not source.is_file():
                failures.append(item["path"] + ":NOT_REGULAR_FILE")
                continue

            data = source.read_bytes()

            if digest(data) != item["sha256"]:
                failures.append(item["path"] + ":SOURCE_DRIFT")
                continue

            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)

            if digest(target.read_bytes()) != item["sha256"]:
                failures.append(item["path"] + ":SNAPSHOT_HASH_MISMATCH")
                continue

            copied += 1

        except OSError as exc:
            failures.append(item["path"] + ":" + str(exc)[:200])

    ok = copied == len(repo_result["inventory"]) and not failures

    return {
        "status": "PASS" if ok else "FAIL",
        "copied_files": copied,
        "expected_files": len(repo_result["inventory"]),
        "failures": failures[:500],
        "snapshot_path": str(dest)
    }

def verify_chain(path):
    if not path.exists():
        return [], None, []

    records = []
    errors = []
    previous = "0" * 64
    seen = set()

    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        return [], None, ["CHAIN_READ_ERROR:" + str(exc)]

    for number, line in enumerate(lines, 1):
        try:
            rec = json.loads(line)
            supplied = rec.pop("record_hash")

            canonical = json.dumps(
                rec, sort_keys=True, separators=(",", ":")
            ).encode()

            expected = digest(bytes.fromhex(previous) + canonical)

            if rec.get("previous_hash") != previous:
                errors.append(f"PREVIOUS_HASH_MISMATCH:{number}")

            if supplied != expected:
                errors.append(f"RECORD_HASH_MISMATCH:{number}")

            cycle_id = rec.get("cycle_id")

            if not cycle_id or cycle_id in seen:
                errors.append(f"DUPLICATE_CYCLE:{number}")

            seen.add(cycle_id)

            report = Path(rec["report_path"])

            if report.is_symlink() or not report.is_file():
                errors.append(f"REPORT_MISSING_OR_UNSAFE:{number}")
            else:
                raw = report.read_bytes()
                if (
                    len(raw) != rec["report_bytes"]
                    or digest(raw) != rec["report_sha256"]
                ):
                    errors.append(f"REPORT_TAMPERED:{number}")

            records.append({**rec, "record_hash": supplied})
            previous = supplied

        except Exception as exc:
            errors.append(f"CHAIN_PARSE_ERROR:{number}:{str(exc)[:150]}")

    return records, previous, errors

def write_json(path, obj):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(obj, indent=2, sort_keys=True) + "\n",
        encoding="utf-8"
    )
    os.replace(tmp, path)

def cycle(args):
    workspace = Path(args.workspace).expanduser().resolve()
    output = Path(args.output).expanduser().resolve()

    if not workspace.is_dir():
        print("ERROR=WORKSPACE_NOT_FOUND")
        return 2

    output.mkdir(parents=True, exist_ok=True)

    for name in REPOS:
        target = workspace / name
        if target.exists() and output.is_relative_to(target.resolve()):
            print("ERROR=OUTPUT_INSIDE_TARGET_REPOSITORY")
            return 2

    chain = output / "chain.jsonl"
    prior, previous, errors = verify_chain(chain)

    if errors:
        print("CHAIN_INTEGRITY=FAIL")
        for error in errors:
            print(error)
        return 3

    number = len(prior) + 1
    cycle_id = (
        datetime.datetime.now(datetime.timezone.utc).strftime(
            "%Y%m%dT%H%M%SZ"
        ) + "-" + uuid.uuid4().hex[:12]
    )

    snapshot_root = output / "snapshots" / cycle_id
    snapshot_root.mkdir(parents=True, exist_ok=False)

    results = []

    for name in REPOS:
        repo = workspace / name
        item = inspect_repo(repo)

        if item["exists"]:
            item["snapshot"] = snapshot(item, repo, snapshot_root)

        results.append(item)

    summary = {
        "repositories_expected": 12,
        "repositories_found": sum(x["exists"] for x in results),
        "repositories_missing": [
            x["repository"] for x in results if not x["exists"]
        ],
        "static_failures": [
            x["repository"] for x in results if x["status"] == "FAIL"
        ],
        "snapshot_failures": [
            x["repository"] for x in results
            if x["exists"] and x["snapshot"]["status"] != "PASS"
        ]
    }

    report = {
        "schema": "SWI-READ-BUILD-REPORT-v1",
        "version": VERSION,
        "cycle_number": number,
        "cycle_id": cycle_id,
        "created_utc": utc(),
        "workspace": str(workspace),
        "policy": POLICY,
        "summary": summary,
        "repositories": results,
        "interpretation": {
            "assessment": "READ_ONLY_STATIC_AND_SNAPSHOT",
            "target_code_executed": False,
            "target_tests_executed": False,
            "build_hooks_executed": False,
            "target_modified": False,
            "repairs_applied": False,
            "admission": False,
            "deployment": False,
            "production_readiness": "NOT_ESTABLISHED",
            "production_authorized": "NO",
            "proven": "NOT_ESTABLISHED",
            "sealed": "NO"
        }
    }

    report_path = output / f"cycle-{number:06d}-{cycle_id}.json"

    if report_path.exists():
        print("ERROR=REFUSING_OVERWRITE")
        return 4

    write_json(report_path, report)
    raw = report_path.read_bytes()

    record = {
        "cycle_number": number,
        "cycle_id": cycle_id,
        "created_utc": report["created_utc"],
        "report_path": str(report_path),
        "report_bytes": len(raw),
        "report_sha256": digest(raw),
        "previous_hash": previous or "0" * 64
    }

    canonical = json.dumps(
        record, sort_keys=True, separators=(",", ":")
    ).encode()

    record_hash = digest(
        bytes.fromhex(record["previous_hash"]) + canonical
    )

    record["record_hash"] = record_hash

    with chain.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())

    checkpoint = {
        "schema": "SWI-EVIDENCE-CHECKPOINT-v1",
        "cycle_number": number,
        "cycle_id": cycle_id,
        "report_path": str(report_path),
        "report_sha256": digest(raw),
        "report_bytes": len(raw),
        "chain_record_hash": record_hash,
        "created_utc": utc(),
        "proven": "NOT_ESTABLISHED",
        "sealed": "NO",
        "production_authorized": "NO"
    }

    checkpoint_path = output / f"checkpoint-{number:06d}-{cycle_id}.json"
    write_json(checkpoint_path, checkpoint)

    print(f"CYCLE={number}")
    print(f"CYCLE_ID={cycle_id}")
    print(f"REPORT={report_path}")
    print(f"REPORT_SHA256={digest(raw)}")
    print(f"CHECKPOINT={checkpoint_path}")
    print(f"REPOSITORIES_FOUND={summary['repositories_found']}/12")
    print(f"STATIC_FAILURES={len(summary['static_failures'])}")
    print(f"SNAPSHOT_FAILURES={len(summary['snapshot_failures'])}")
    print("TARGET_EXECUTION=NOT_PERFORMED")
    print("TARGET_TESTS=NOT_PERFORMED")
    print("TARGET_MODIFICATION=NOT_PERFORMED")
    print("REPAIR_APPLICATION=NOT_PERFORMED")
    print("ADMISSION=NOT_PERFORMED")
    print("DEPLOYMENT=NOT_PERFORMED")
    print("PROVEN=NOT_ESTABLISHED")
    print("SEALED=NO")
    print("PRODUCTION_AUTHORIZED=NO")

    passed = (
        summary["repositories_found"] == 12
        and not summary["static_failures"]
        and not summary["snapshot_failures"]
    )

    print("READ_BUILD_RESULT=" + ("PASS" if passed else "REVIEW_REQUIRED"))
    return 0 if passed else 5

def verify(args):
    output = Path(args.output).expanduser().resolve()
    records, head, errors = verify_chain(output / "chain.jsonl")

    print(f"CHAIN_RECORDS={len(records)}")
    print(f"CHAIN_HEAD={head or 'EMPTY'}")

    if errors:
        print("CHAIN_INTEGRITY=FAIL")
        for error in errors:
            print(error)
        return 3

    print("CHAIN_INTEGRITY=PASS")
    print("NOTE=LOCAL_HASH_CHAIN_NOT_AN_EXTERNAL_TRUST_ANCHOR")
    return 0

def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("cycle")
    p.add_argument("--workspace", required=True)
    p.add_argument("--output", required=True)
    p.set_defaults(func=cycle)

    p = sub.add_parser("verify")
    p.add_argument("--output", required=True)
    p.set_defaults(func=verify)

    args = parser.parse_args()
    return args.func(args)

if __name__ == "__main__":
    raise SystemExit(main())
