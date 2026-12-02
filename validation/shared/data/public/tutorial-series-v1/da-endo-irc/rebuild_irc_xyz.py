# SPDX-License-Identifier: GPL-3.0-or-later
"""Rebuild the A06 42-frame geometry from the course's public FCHK files."""
import argparse
import csv
import hashlib
from pathlib import Path

BOHR_ANGSTROM = 0.529177210544
XYZ_SHA256 = "b548d57cf3294aae7e552393291b3b85c9a74c266edc5f46d0d5d59e92da8cb0"
ELEMENTS = {1: "H", 6: "C", 8: "O"}


def fchk_array(lines, name, count):
    for index, line in enumerate(lines):
        if line.startswith(name) and line[:40].strip() == name:
            if line.partition("N=")[2].strip() != str(count):
                raise ValueError(f"Unexpected size for {name}")
            values = []
            for row in lines[index + 1:]:
                values.extend(row.split())
                if len(values) >= count:
                    break
            if len(values) == count:
                return values
            break
    raise ValueError(f"Missing or truncated FCHK array: {name}")


def build(directory):
    with (directory / "steps.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if [int(row["step"]) for row in rows] != list(range(1, 43)):
        raise ValueError("Expected source steps 1 to 42 in order")
    output = []
    for frame, row in enumerate(rows, 1):
        name = f"step-{frame:03d}.fchk"
        if row["fchk"] != name:
            raise ValueError(f"Unexpected FCHK for step {frame}")
        lines = (directory / name).read_text(encoding="ascii").splitlines()
        numbers = [int(v) for v in fchk_array(lines, "Atomic numbers", 20)]
        xyz = [float(v) * BOHR_ANGSTROM for v in fchk_array(lines, "Current cartesian coordinates", 60)]
        output.extend(["20", f"A06 endo Diels-Alder IRC | source step {frame}/42 | {name} | angstrom"])
        for atom, number in enumerate(numbers):
            x, y, z = xyz[3 * atom:3 * atom + 3]
            output.append(f"{ELEMENTS[number]} {x:.12f} {y:.12f} {z:.12f}")
    raw = ("\n".join(output) + "\n").encode("ascii")
    if hashlib.sha256(raw).hexdigest() != XYZ_SHA256:
        raise ValueError("Reconstructed trajectory differs from the verified A06 data")
    return raw


def main():
    here = Path(__file__).resolve().parent
    default_source = here if (here / "steps.csv").is_file() else here.parent / "public/tutorial-series-v1/da-endo-irc"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=default_source, help="Directory with steps.csv and the 42 FCHK files")
    parser.add_argument("--output", type=Path, default=here / "da-endo-irc-42.xyz")
    args = parser.parse_args()
    raw = build(args.source)
    try:
        with args.output.open("xb") as target:
            target.write(raw)
    except FileExistsError:
        if args.output.read_bytes() != raw:
            parser.exit(1, "Existing output differs; kept unchanged.\n")
    print(f"Verified 42 frames, 20 atoms, angstrom: {args.output}")


if __name__ == "__main__":
    main()
