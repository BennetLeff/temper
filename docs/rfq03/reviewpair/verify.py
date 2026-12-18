"""Require byte identity outside the single separately pinned PCB in each review."""
import hashlib
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PCB = "controller.kicad_pcb"
VARIANTS = {"compiled": "sourceboard", "shifted": "tailmove"}


def pins(file):
    data = {}
    for row in file.read_text().splitlines():
        value, name = row.split("  ", 1)
        key = str(Path(name))
        if key in data or key.startswith("/") or ".." in Path(name).parts:
            raise ValueError(f"Invalid manifest path {key}")
        data[key] = value
    return data


def verify(folder, version):
    expected = pins(HERE / "common.sha256")
    board = pins(HERE.parent / VARIANTS[version] / "trial.sha256")
    if len(expected) != 47 or PCB in expected or set(board) != {PCB, "controller.kicad_sch", "controller.kicad_dru"}:
        raise ValueError("Invalid review manifest")
    for key, value in board.items():
        if key != PCB and expected.get(key) != value:
            raise ValueError("Changed schematic or design rules")
    expected[PCB] = board[PCB]
    directories = {p for f in expected for p in Path(f).parents}
    if not folder.is_dir() or folder.is_symlink():
        raise ValueError("Expected a new review directory")
    for path in folder.rglob("*"):
        local = path.relative_to(folder)
        if path.is_symlink():
            raise ValueError(f"Unexpected link {local}")
        if path.is_dir() and local in directories:
            continue
        if not path.is_file() or str(local) not in expected:
            raise ValueError(f"Unexpected entry {local}")
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected.pop(str(local)):
            raise ValueError(f"Changed {local}")
    if expected:
        raise ValueError(f"Missing {sorted(expected)}")
    return board[PCB]


def controls(folder):
    import shutil

    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "example"
        shutil.copytree(folder, copy)
        verify(copy, "compiled")

        def reject(version="compiled"):
            try:
                verify(copy, version)
            except ValueError:
                return
            raise RuntimeError("Accepted altered evidence")

        reject("shifted")
        for name in ("controller.kicad_sch", "controller.kicad_pro", "Ctl.kicad_sym"):
            part = copy / name
            part.write_bytes(part.read_bytes() + b"\n")
            reject()
            shutil.copyfile(folder / name, part)
        extra = copy / "unexpected.gbr"
        extra.touch()
        reject()
        extra.unlink()
        table = copy / "fp-lib-table"
        table.unlink()
        reject()
        table.symlink_to(folder / table.name)
        reject()
        table.unlink()
        shutil.copyfile(folder / table.name, table)
        verify(copy, "compiled")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Pass compiled and shifted review paths")
    compiled, shifted = map(Path, sys.argv[1:])
    if verify(compiled, "compiled") == verify(shifted, "shifted"):
        raise ValueError("Expected distinct boards")
    controls(compiled)
    print("U604 verified two distinct PCBs, 47 shared files and seven rejection controls.")
