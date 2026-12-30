"""Tests for firmware/tools/check_sdkconfig.py.

Run: uv run --no-project --with pytest pytest firmware/tools/test_check_sdkconfig.py, or as a plain script.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_sdkconfig as gate  # noqa: E402

MADE = 'CONFIG_A=y\n# CONFIG_B is not set\nCONFIG_MHZ_160=y\n# CONFIG_MHZ_240 is not set\nCONFIG_MHZ=160\nCONFIG_S="x y"\n'


def test_kept():
    assert gate.lost(MADE, ["# words\n\nCONFIG_A=y\nCONFIG_B=n\n# CONFIG_B is not set\nCONFIG_S=\"x y\"\n"]) == []


def test_the_fault_of_2026_12_30():
    assert gate.lost(MADE, ["CONFIG_MHZ=240\n"]) == ["CONFIG_MHZ=240 was asked for, the configuration has CONFIG_MHZ=160"]
    assert len(gate.lost(MADE, ["CONFIG_MHZ_240=y\n"])) == 1


def test_unknown_and_not_off():
    assert gate.lost(MADE, ["CONFIG_C=y\n"]) == ["CONFIG_C=y was asked for, the configuration has no such setting"]
    assert len(gate.lost(MADE, ["CONFIG_C=n\n"])) == 1 and len(gate.lost(MADE, ["CONFIG_A=n\n"])) == 1
    assert len(gate.lost(MADE, ["# CONFIG_A is not set\n"])) == 1


def test_a_later_file_wins():
    assert gate.lost(MADE, ["CONFIG_A=n\n", "CONFIG_A=y\n"]) == [] and len(gate.lost(MADE, ["CONFIG_A=y\n", "CONFIG_A=n\n"])) == 1


def test_a_spoiled_line():
    try:
        gate.lost(MADE, ["CONFIG_A = y\n"])
    except ValueError:
        return
    raise AssertionError("taken")


def test_exit_codes(tmp_path):
    made, asked = tmp_path / "sdkconfig", tmp_path / "defaults"
    made.write_text(MADE)
    asked.write_text("CONFIG_A=y\n")
    assert gate.main(["x", str(made), str(asked)]) == 0
    asked.write_text("CONFIG_A=n\n")
    assert gate.main(["x", str(made), str(asked)]) == 1
    assert gate.main(["x"]) == 2


def test_the_build_runs_it():
    cm = (HERE.parent / "CMakeLists.txt").read_text()
    assert "tools/check_sdkconfig.py" in cm.split("project(induction_cooker)")[1] and "FATAL_ERROR" in cm
    asked = gate.settings((HERE.parent / "sdkconfig.defaults").read_text())
    assert asked["CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ_240"] == "y"


if __name__ == "__main__":
    import tempfile
    for name, f in sorted(globals().items()):
        if name.startswith("test_"):
            with tempfile.TemporaryDirectory() as d:
                f(Path(d)) if f.__code__.co_argcount else f()
    print("check_sdkconfig: all tests passed")
