"""End-to-end tests of the same CLI shown in the README."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class DiaryCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "source.csv"
        shutil.copyfile(HERE / "examples/fictional-diary.csv", self.source)
        self.bundle = self.root / "backup"
        self.output = self.root / "recovered.csv"

    def call(self, command, source, destination):
        return subprocess.run(
            [sys.executable, str(HERE / "diary.py"), command, str(source), str(destination)],
            capture_output=True, text=True, check=False,
        )

    def make_backup(self):
        result = self.call("backup", self.source, self.bundle)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_restore_matches_original_with_source_unavailable(self):
        expected = self.source.read_bytes()
        self.make_backup()
        self.source.rename(self.root / "unavailable.csv")
        result = self.call("restore", self.bundle, self.output)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("RESTORE OK | 6 bookings", result.stdout)
        self.assertEqual(self.output.read_bytes(), expected)

    def test_damaged_backup_refused_without_output(self):
        self.make_backup()
        backup_file = self.bundle / "diary.csv"
        backup_file.write_bytes(backup_file.read_bytes().replace(b"Haircut", b"Damaged", 1))
        result = self.call("restore", self.bundle, self.output)
        self.assertEqual(result.returncode, 1)
        self.assertIn("checksum mismatch", result.stderr)
        self.assertFalse(self.output.exists())

    def test_existing_destination_is_not_overwritten(self):
        self.make_backup()
        self.output.write_bytes(b"keep this")
        result = self.call("restore", self.bundle, self.output)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.output.read_bytes(), b"keep this")

    def test_invalid_manifest_refused_without_output(self):
        self.make_backup()
        (self.bundle / "manifest.json").write_text('{"bookings": 6}', encoding="utf-8")
        result = self.call("restore", self.bundle, self.output)
        self.assertEqual(result.returncode, 1)
        self.assertIn("invalid backup manifest", result.stderr)
        self.assertFalse(self.output.exists())

    def test_incorrect_booking_count_refused_without_output(self):
        self.make_backup()
        manifest = self.bundle / "manifest.json"
        facts = json.loads(manifest.read_text())
        facts["bookings"] = 5
        manifest.write_text(json.dumps(facts))
        result = self.call("restore", self.bundle, self.output)
        self.assertEqual(result.returncode, 1)
        self.assertIn("booking count mismatch", result.stderr)
        self.assertFalse(self.output.exists())

    def test_reusing_backup_folder_preserves_existing_snapshot(self):
        self.make_backup()
        existing = (self.bundle / "diary.csv").read_bytes()
        self.source.write_bytes(existing.replace(b"Haircut", b"New service", 1))
        result = self.call("backup", self.source, self.bundle)
        self.assertEqual(result.returncode, 1)
        self.assertEqual((self.bundle / "diary.csv").read_bytes(), existing)
