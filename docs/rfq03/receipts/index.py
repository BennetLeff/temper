"""Index the evidence common to a host report and its image-enabled report."""
import hashlib
from pathlib import Path
import subprocess
import sys


def index(host, full):
    here = Path(__file__).resolve().parent
    for folder, flags in ((host, []), (full, ["--images"])):
        subprocess.run(["sh", str(here / "check.sh"), str(folder), *flags],
                       stdout=sys.stderr, check=True)
    baseline = (host / "status.tsv").read_bytes()
    target = (full / "status.tsv").read_bytes()
    if not target.startswith(baseline) or host.samefile(full):
        raise ValueError("host and combined status tables disagree")
    counts = {}
    for line in (here / "markers.tsv").read_text().splitlines()[1:]:
        suite, n, _ = line.split("\t", 2)
        counts[suite] = counts.get(suite, 0) + int(n)
    rows = ["group\tsuite\tmarker_occurrences\tlog_bytes\tlog_sha256"]
    n_host = len(baseline.splitlines()) - 1
    for i, row in enumerate(target.decode("ascii").splitlines()[1:]):
        suite = row.split("\t")[0]
        filename = suite + ".log"
        data = (full / filename).read_bytes()
        group = "host" if i < n_host else "image"
        if group == "host" and data != (host / filename).read_bytes():
            raise ValueError(f"host evidence changed between reports: {suite}")
        digest = hashlib.sha256(data).hexdigest()
        rows.append(f"{group}\t{suite}\t{counts[suite]}\t{len(data)}\t{digest}")
    return "\n".join(rows) + "\n"


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: python3 -IB index.py HOST_REPORT COMPLETE_REPORT")
    sys.stdout.write(index(Path(sys.argv[1]), Path(sys.argv[2])))
