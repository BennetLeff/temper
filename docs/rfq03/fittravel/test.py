"""Generated inputs only. Reuse the original joint test's bore fixtures."""

import contextlib
import io
import json
import runpy
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bridge import check, joint, solve  # noqa: E402 - isolated imports

binary = Path(sys.argv[1]).resolve()
# U674 exercises the joint CLI relative to its own directory.
with contextlib.chdir(Path.cwd().parent / "fitjoint"), contextlib.redirect_stdout(io.StringIO()):
    example = runpy.run_path("test.py")["example"]


def trial(name, case):
    data, report, rear = case
    result = solve(binary, data, report, rear)
    initial, final = result["initial"], result["status"]
    if final == "WITNESS":
        proof = json.loads(json.dumps(result["proof"]))
        joint.pose.run(data, joint.WINDOW, 256, proof)
        status, cert, _, _ = joint.analyze(data, proof, rear)
        check(status == final, "roundtrip witness")
        fields = [cert["dy_pm"], cert["reserve_pm"], result["minimum_rear_pm"], result["extra_pm"]]
    else:
        check("proof" not in result, "failed search must not return proof")
        fields = ["-"] * 4
    print(name, initial, final, *fields, result["limiter"], result["upper_pm"], sep="\t")
    return result


print("fixture\tseed\tresult\tdy_pm\tinsert_pm\trear_pm\textra_pm\tlimiter\tupper_pm")
for n in (0, 20, 30, 35, 38, 38.375, 38.379, 38.38, 39, 40, 45, 50, -20, -30, -50):
    result = trial(str(n), example(n / 1000))
    if 0 <= n <= 38:
        check(result["status"] == "WITNESS", str(n))
    if n >= 39:
        check(result["status"] == "EXCLUDED", str(n))
small = example(0, joint.F(1, 1024))
fillet = small[2].replace(b"J3.4\t-.32\t.32\t-.32\t.32", b"J3.4\t-.32\t.32\t-.32\t.33")
for name, case in [("fillet", (*small[:2], fillet)), ("yaw", example(0, joint.F(1, 512)))]:
    check(trial(name, case)["status"] == "WITNESS", name)

with TemporaryDirectory() as directory:
    p = Path(directory)
    for n, code in [(30, 0), (40, 1), (50, 1)]:
        data, report, rear = example(n / 1000)
        args = [p / "bores", p / "proof", p / "rear"]
        args[0].write_bytes(data)
        args[1].write_text(json.dumps(report))
        args[2].write_bytes(rear)
        cmd = [sys.executable, "-IB", "bridge.py", binary, *args]
        proc = subprocess.run(cmd, capture_output=True)
        check(proc.returncode == code, str(proc.stderr))
        if code == 0:
            args[1].write_text(json.dumps(json.loads(proc.stdout)["proof"]))
            subprocess.run(
                [sys.executable, "-IB", "../fitjoint/joint.py", *args],
                check=True,
                capture_output=True,
            )
        args[0].write_bytes(data.replace(b".95\t", b".96\t", 1))
        check(subprocess.run(cmd, capture_output=True).returncode == 2, "changed data")

# Bracket the edge where the rounded witness can fail but exclusion is not justified.
check(solve(binary, *example(0.038379))["status"] == "HOLD", "near tangency")
