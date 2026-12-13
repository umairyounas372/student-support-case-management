"""Offline maintenance commands. Keys are read from files and never printed."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from cryptography.fernet import Fernet
from app.security.recovery import (
    create_backup,
    private_write,
    restore_backup,
    rotate_case_store,
    verify_stores,
)
from app.security.audit_integrity import export_checkpoint, verify_checkpoint


def key(path):
    return Path(path).read_bytes().strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    generate = commands.add_parser("generate-key")
    generate.add_argument("--output", required=True)
    for name in ("backup", "restore", "verify", "rotate", "checkpoint", "verify-audit"):
        command = commands.add_parser(name)
        command.add_argument(
            "--offline",
            action="store_true",
            required=True,
            help="Confirm the application is stopped; do not run against live traffic.",
        )
        if name not in ("checkpoint", "verify-audit"):
            command.add_argument("--case-keys-file", required=True)
        if name in ("backup", "verify", "checkpoint", "verify-audit"):
            command.add_argument("--instance", required=True)
        if name in ("backup", "restore"):
            command.add_argument("--backup-key-file", required=True)
        if name == "backup":
            command.add_argument("--output", required=True)
        if name == "restore":
            command.add_argument("--backup", required=True)
            command.add_argument("--destination", required=True)
        if name == "rotate":
            command.add_argument("--database", required=True)
            command.add_argument("--new-key-file", required=True)
        if name in ("checkpoint", "verify-audit"):
            command.add_argument("--audit-key-file", required=True)
            command.add_argument(
                "--output" if name == "checkpoint" else "--checkpoint", required=True
            )
    args = parser.parse_args()
    try:
        if args.command == "generate-key":
            private_write(args.output, Fernet.generate_key() + b"\n")
            result = {"key_file_created": True}
        elif args.command == "backup":
            result = create_backup(
                args.instance,
                args.output,
                key(args.backup_key_file),
                key(args.case_keys_file),
            )
        elif args.command == "restore":
            result = restore_backup(
                args.backup,
                args.destination,
                key(args.backup_key_file),
                key(args.case_keys_file),
            )
        elif args.command == "verify":
            result = verify_stores(args.instance, key(args.case_keys_file))
        elif args.command == "rotate":
            result = rotate_case_store(
                args.database, key(args.case_keys_file), key(args.new_key_file)
            )
        elif args.command == "checkpoint":
            result = export_checkpoint(
                args.instance, args.output, key(args.audit_key_file)
            )
        else:
            result = verify_checkpoint(
                args.instance, args.checkpoint, key(args.audit_key_file)
            )
        print(json.dumps({"operation": args.command, "result": result}))
    except Exception as error:
        # No exception text: third-party errors may include paths or parameters.
        print(
            f"Maintenance failed ({type(error).__name__}); review paths, keys and offline state.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
