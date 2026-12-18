"""Offline backup/restore lab for a fictional booking CSV. Python 3.10+."""
import argparse
import csv
import hashlib
import io
import json
import re
import sys
from pathlib import Path
from time import perf_counter

FIELDS = ["booking_id", "time", "service", "deposit_status"]
COPY = "diary.csv"
MANIFEST = "manifest.json"


def describe(data):
    reader = csv.DictReader(io.StringIO(data.decode("utf-8"), newline=""), strict=True)
    if reader.fieldnames != FIELDS:
        raise ValueError("unexpected CSV header")
    ids = set()
    for row in reader:
        if None in row or any(not row[key] for key in FIELDS):
            raise ValueError("incomplete or overlong booking row")
        key = row["booking_id"]
        if key in ids:
            raise ValueError("duplicate booking ID")
        ids.add(key)
    if not ids:
        raise ValueError("diary is empty")
    return {"sha256": hashlib.sha256(data).hexdigest(), "bookings": len(ids)}


def backup(source, folder):
    data = source.read_bytes()
    facts = describe(data)
    folder.mkdir(mode=0o700)  # Requires a new backup folder
    (folder / COPY).write_bytes(data)
    (folder / MANIFEST).write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    return facts


def restore(folder, destination):
    data = (folder / COPY).read_bytes()
    expected = json.loads((folder / MANIFEST).read_text(encoding="utf-8"))
    if (not isinstance(expected, dict) or set(expected) != {"sha256", "bookings"}
            or not isinstance(expected["sha256"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", expected["sha256"])
            or type(expected["bookings"]) is not int or expected["bookings"] < 1):
        raise ValueError("invalid backup manifest")
    if hashlib.sha256(data).hexdigest() != expected["sha256"]:
        raise ValueError("checksum mismatch; nothing restored")
    if describe(data) != expected:
        raise ValueError("booking count mismatch; nothing restored")
    # Exclusive creation protects an existing file, even if it appears mid-run.
    target = destination.open("xb")
    try:
        with target:
            target.write(data)
        if describe(destination.read_bytes()) != expected:
            raise ValueError("restored file did not pass verification")
    except (OSError, ValueError, csv.Error, UnicodeError):
        destination.unlink(missing_ok=True)
        raise
    return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("backup", "restore"):
        action = sub.add_parser(name)
        action.add_argument("source", type=Path)
        action.add_argument("destination", type=Path)
    args = parser.parse_args()
    start = perf_counter()
    try:
        facts = (backup if args.action == "backup" else restore)(
            args.source, args.destination
        )
    except (OSError, ValueError, csv.Error) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 1
    print(f"{args.action.upper()} OK | {facts['bookings']} bookings | {perf_counter() - start:.6f}s")
    print(f"SHA-256: {facts['sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
