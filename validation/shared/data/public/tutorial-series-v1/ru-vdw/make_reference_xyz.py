"""Convert the verified Multiwfn Ru example into the original S05 reference frame."""
# SPDX-License-Identifier: GPL-3.0-or-later

import argparse
import hashlib
from pathlib import Path


INPUT_SHA256 = "14301ca8539eec56dd179a153027ba7b14a7f4628714b049d7340af4c3baea06"
OUTPUT_SHA256 = "5e1db3d93b708c6ce2678692e0f927f05f59ae71a61f08dbed00d8756923bebb"


def reference_bytes(source):
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != INPUT_SHA256:
        raise ValueError("Use the unchanged examples/excit/Ru(bpy3)2+.gjf from a verified Multiwfn package. See README.md.")
    lines = raw.decode("ascii").splitlines()
    start = lines.index("2 1") + 1
    atoms = lines[start:lines.index("", start)]
    output = [str(len(atoms)), "Official Ru(bpy)3 geometry; unchanged Cartesian orientation; angstrom"]
    for row in atoms:
        symbol, x, y, z = row.split()
        output.append(f"{symbol} {float(x):.8f} {float(y):.8f} {float(z):.8f}")
    result = ("\r\n".join(output) + "\r\n").encode("ascii")
    if hashlib.sha256(result).hexdigest() != OUTPUT_SHA256:
        raise ValueError("Converted geometry differs from the S05 reference.")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Path to the original Ru(bpy3)2+.gjf")
    parser.add_argument("output", type=Path, nargs="?", default=Path("reference.xyz"))
    args = parser.parse_args()
    result = reference_bytes(args.source)
    if args.output.exists():
        if args.output.read_bytes() != result:
            parser.error(f"Existing output differs: {args.output}. Choose a new filename.")
    else:
        with args.output.open("xb") as stream:
            stream.write(result)
    print(f"{args.output}  (61 atoms, angstrom, SHA-256 {OUTPUT_SHA256})")


if __name__ == "__main__":
    main()
