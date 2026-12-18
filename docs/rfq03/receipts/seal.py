"""Check the file set and every digest before parsing the measured markers."""
from hashlib import sha256
from pathlib import Path
import re
import stat
import sys


def read_file(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError(f"expected a regular file: {path.name}")
    return path.read_bytes()


def verify(folder):
    # The Rust check independently requires the exact suite set and pass rows.
    raw = read_file(folder / "status.tsv")
    rows = raw.decode("ascii").splitlines()
    if not rows or rows[0] != "suite\tstatus":
        raise ValueError("invalid status header")
    required = {"status.tsv": raw}
    for row in rows[1:]:
        if not re.fullmatch(r"[a-z0-9_]+\tpass", row):
            raise ValueError("failed or malformed status row: " + row)
        name = row.split("\t")[0] + ".log"
        if name in required:
            raise ValueError("duplicate suite: " + name)
        required[name] = None

    # A batch comparison has a single status file. A local.sh output also
    # contains the three component tables and must reconcile all of them.
    groups = ("power.tsv", "controller.tsv", "independent.tsv")
    observed = {p.name for p in folder.iterdir() if p.suffix in (".log", ".tsv")}
    if observed.intersection(groups):
        for group in groups:
            required[group] = read_file(folder / group)
        if required["power.tsv"] != b"power\tpass\n" or \
                required["controller.tsv"] != b"controller\tpass\n" or \
                raw != b"suite\tstatus\n" + b"".join(required[g] for g in groups):
            raise ValueError("group tables disagree with status")
    if observed != set(required):
        raise ValueError(f"unexpected or missing reports: {sorted(observed ^ set(required))}")

    checks = read_file(folder / "checks.sha256").decode("ascii").splitlines()
    seen = set()
    for line in checks:
        match = re.fullmatch(r"([0-9a-f]{64})  \./([a-z0-9_]+\.(?:log|tsv))", line)
        if not match or match[2] not in required:
            raise ValueError("malformed or unexpected digest entry")
        digest, name = match.groups()
        if name in seen:
            raise ValueError("duplicate digest: " + name)
        seen.add(name)
        data = required[name]
        if data is None:
            data = read_file(folder / name)
        if sha256(data).hexdigest() != digest:
            raise ValueError("digest mismatch: " + name)
    if seen != set(required):
        raise ValueError(f"missing digest entries: {sorted(set(required)-seen)}")
    print(f"Verified all {len(seen)} report digests.")


if __name__ == "__main__":
    try:
        verify(Path(sys.argv[1]))
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
