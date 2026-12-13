"""Offline source guardrails and optional third-party security checks.

Reports blocked scans explicitly. These narrow AST/secret checks supplement tests;
they do not certify the absence of vulnerabilities.
"""

import argparse
import ast
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def offline_checks():
    findings = []
    for file in (ROOT / "backend" / "app").rglob("*.py"):
        tree = ast.parse(file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                name = (
                    node.func.id
                    if isinstance(node.func, ast.Name)
                    else getattr(node.func, "attr", "")
                )
                if name in {"eval", "exec"} or any(
                    item.arg == "shell"
                    and isinstance(item.value, ast.Constant)
                    and item.value.value is True
                    for item in node.keywords
                ):
                    findings.append(
                        {
                            "file": str(file.relative_to(ROOT)),
                            "line": node.lineno,
                            "rule": "unsafe dynamic execution",
                        }
                    )
        if re.search(
            r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
            file.read_text(encoding="utf-8"),
        ):
            findings.append(
                {"file": str(file.relative_to(ROOT)), "rule": "embedded private key"}
            )
    for file in (ROOT / "frontend" / "src").rglob("*.jsx"):
        if "dangerouslySetInnerHTML" in file.read_text(encoding="utf-8"):
            findings.append(
                {
                    "file": str(file.relative_to(ROOT)),
                    "rule": "raw HTML rendering requires review",
                }
            )
    return {
        "name": "offline-source-guardrails",
        "status": "failed" if findings else "passed",
        "findings": findings,
    }


def run(name, command, cwd=ROOT):
    try:
        result = subprocess.run(
            command, cwd=cwd, capture_output=True, text=True, timeout=90, shell=False
        )
    except OSError, subprocess.TimeoutExpired:
        return {
            "name": name,
            "status": "blocked",
            "reason": "Tool missing or scan timed out.",
        }
    if result.returncode:
        # Preserve actual tool output in an operator-owned redirected log if needed;
        # this public summary deliberately excludes environment/proxy details.
        value = (result.stdout + result.stderr).lower()
        connectivity = any(
            item in value
            for item in (
                "econnreset",
                "proxyerror",
                "connection",
                "timed out",
                "enotfound",
                "no module named",
            )
        )
        return {
            "name": name,
            "status": "blocked" if connectivity else "failed",
            "exit_code": result.returncode,
        }
    return {"name": name, "status": "passed", "exit_code": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true")
    args = parser.parse_args()
    results = [offline_checks()]
    if args.online:
        for module, arguments in (
            (
                "pip_audit",
                ["-r", str(ROOT / "backend" / "requirements.txt"), "--format=json"],
            ),
            ("bandit", ["-r", str(ROOT / "backend" / "app"), "-ll", "-f", "json"]),
        ):
            if importlib.util.find_spec(module):
                results.append(run(module, [sys.executable, "-m", module, *arguments]))
            else:
                results.append(
                    {
                        "name": module,
                        "status": "blocked",
                        "reason": "Security tooling is not installed.",
                    }
                )
        npm = "npm.cmd" if sys.platform == "win32" else "npm"
        results.append(
            run(
                "npm-audit",
                [npm, "audit", "--json", "--fetch-retries=0", "--fetch-timeout=15000"],
                ROOT / "frontend",
            )
        )
    print(
        json.dumps(
            {
                "checks": results,
                "scope": "source guardrails plus explicitly requested scans",
            },
            indent=2,
        )
    )
    return 0 if all(item["status"] == "passed" for item in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
