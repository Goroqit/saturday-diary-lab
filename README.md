# Can we restore the Saturday diary?

**Run a shop rehearsal:** [See the sample one-page outage plan](SHOP-OUTAGE-PLAN.md).

It's 10:30 on a Saturday. The diary won't open and clients are already at reception. The question isn't whether someone ticked a box marked “backup”. It's whether the team can get a usable copy back.

This Cyber Friendly lab uses six made-up appointments in a CSV file. No customer data, real booking platform, payment system or live outage is involved.

## What happened in the test?

**All six bookings came back.** With the working file out of reach, the restore used only the backup. The restored file matched the original byte for byte. A deliberately damaged copy was rejected, and the tool refused to overwrite a file that already existed. All six CLI tests passed.

![Evidence card rendered from the recorded lab run](evidence/restore-evidence.png)

[Read the full run log](evidence/run-log.txt). The sub-millisecond restore in that run is script time on one tiny local file. It excludes noticing the problem, locating and unlocking a real backup, downloading it, and reconciling changes. It isn't a recovery-time promise for a business.

## Reproduce the lab

Requires Python 3.10+ and no third-party packages. Use a new empty working directory for the outputs each time. From the repository directory:

1. Copy `examples/fictional-diary.csv` to `working-diary.csv`. Back it up:
   `python3 diary.py backup working-diary.csv lab-backup`
2. Rename `working-diary.csv` to `unavailable.csv` to simulate losing access. Restore to a new file:
   `python3 diary.py restore lab-backup recovered.csv`
3. Compare the files, e.g. on macOS or Linux: `cmp unavailable.csv recovered.csv`.
4. Run the six automated scenarios: `python3 -m unittest -v`.

The script checks the CSV columns and unique booking IDs. It saves a SHA-256 fingerprint and booking count with the backup, checks both before writing, and verifies the recovered file. A matching fingerprint detects accidental corruption against an intact manifest. It does not prove who made the backup or protect against someone replacing both the file and its manifest.

## What I'd rehearse with a real shop

- **Before opening:** agree who can retrieve an approved, protected copy without relying on the same unavailable system or account.
- **During the outage:** keep a temporary booking log. Mark an unconfirmed deposit as pending and verify it before charging again.
- **When the system returns:** have the duty manager reconcile new bookings, cancellations and payments against the live systems. Store and dispose of the temporary log under the shop's own data-handling rules.

This is a local file-recovery demonstration, not a production backup design. It doesn't test off-site storage, access controls, retention, encryption, ransomware isolation or a vendor's full restore. A real rehearsal should measure how recent the usable backup is and the time from noticing the outage to being able to use the diary again.
