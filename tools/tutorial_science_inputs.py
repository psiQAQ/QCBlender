"""Prepare neutral-singlet Gaussian inputs for the tutorial science cases."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import numpy as np
from rdkit import Chem
from rdkit.Chem import AllChem, rdMolDescriptors


DISPERSED = "B3LYP/Def2SVP EmpiricalDispersion=GD3BJ"
NAPHTHALENE = "B3LYP/6-31G(d)"
SCF_GRID = "SCF=(Tight,MaxCycle=150) Integral=UltraFine NoSymm"
LINK0 = "%NProcShared=8\n%Mem=8GB\n%Chk=result.chk\n"

# A benzene ring with para amino and nitro substituents. Small out-of-plane
# offsets allow the optimization to relax both groups without an imposed plane.
PARA_NITROANILINE = """C -1.3950  0.0000  0.0000
C -0.6975 -1.2081  0.0000
C  0.6975 -1.2081  0.0000
C  1.3950  0.0000  0.0000
C  0.6975  1.2081  0.0000
C -0.6975  1.2081  0.0000
N -2.7800  0.0000  0.0000
N  2.8600  0.0000  0.0000
O  3.4750 -1.0650 -0.0500
O  3.4750  1.0650  0.0500
H -1.2425 -2.1521  0.0000
H  1.2425 -2.1521  0.0000
H  1.2425  2.1521  0.0000
H -1.2425  2.1521  0.0000
H -3.2470 -0.8600  0.2050
H -3.2470  0.8600  0.2050"""


def conformer(smiles, expected_formula):
    molecule = Chem.AddHs(Chem.MolFromSmiles(smiles))
    if rdMolDescriptors.CalcMolFormula(molecule) != expected_formula:
        raise ValueError(f"Unexpected composition for {smiles}")
    settings = AllChem.ETKDGv3()
    settings.randomSeed = 871230
    if AllChem.EmbedMolecule(molecule, settings) != 0:
        raise RuntimeError(f"RDKit embedding failed for {smiles}")
    if AllChem.MMFFOptimizeMolecule(molecule, maxIters=500) != 0:
        raise RuntimeError(f"RDKit seed relaxation failed for {smiles}")
    return molecule, molecule.GetConformer().GetPositions()


def unit(vector):
    return vector / np.linalg.norm(vector)


def align_naphthalene(coordinates):
    centered = coordinates - coordinates.mean(axis=0)
    axes = np.linalg.svd(centered, full_matrices=False)[2]
    for axis in axes[:2]:
        anchor = centered[np.argmax(np.abs(centered @ axis))]
        if anchor @ axis < 0:
            axis *= -1
    axes[2] = np.cross(axes[0], axes[1])
    return centered @ axes.T


def phenol_seeds():
    molecule, coordinates = conformer("Oc1ccccc1", "C6H6O")
    symbols = [atom.GetSymbol() for atom in molecule.GetAtoms()]
    oxygen = molecule.GetAtomWithIdx(0)
    hydrogen = next(atom.GetIdx() for atom in oxygen.GetNeighbors() if atom.GetAtomicNum() == 1)
    ring = np.asarray(molecule.GetRingInfo().AtomRings()[0])
    ring_center = coordinates[ring].mean(axis=0)
    oxygen_origin = coordinates - coordinates[0]
    plane_normal = unit(np.cross(coordinates[ring[1]] - ring_center, coordinates[ring[0]] - ring_center))
    carbon = coordinates[1] - coordinates[0]
    carbon_axis = unit(carbon - (carbon @ plane_normal) * plane_normal)

    # Place the acceptor O 1.9 Å beyond the donor H. Its ring points away from the donor.
    h_axis = unit(coordinates[hydrogen] - coordinates[0])
    acceptor_origin = coordinates[hydrogen] + 1.9 * h_axis
    acceptor_axis = unit(h_axis + 0.4 * plane_normal)
    acceptor_normal = unit(np.cross(acceptor_axis, plane_normal))
    source_frame = np.asarray([carbon_axis, np.cross(plane_normal, carbon_axis), plane_normal])
    target_frame = np.asarray([acceptor_axis, np.cross(acceptor_normal, acceptor_axis), acceptor_normal])
    hydrogen_bond = oxygen_origin @ source_frame.T @ target_frame + acceptor_origin

    # Rotate the second ring 180° about its normal, then start with a 3.5 Å layer spacing.
    centered = coordinates - ring_center
    in_plane = centered - np.outer(centered @ plane_normal, plane_normal)
    stack = centered - 2 * in_plane + ring_center + 3.5 * plane_normal + 0.8 * carbon_axis
    for name, second in [("phenol-dimer-hbond", hydrogen_bond), ("phenol-dimer-stacked", stack)]:
        combined = np.vstack((coordinates, second))
        shortest = np.linalg.norm(coordinates[:, None, :] - second[None, :, :], axis=2).min()
        if shortest < 1.5:
            raise ValueError(f"Implausibly close intermolecular contact in {name}: {shortest:.3f} Å")
        yield name, symbols + symbols, combined


def atoms_from_lines(lines):
    rows = [line.split() for line in lines if line.strip()]
    symbols = [row[0] for row in rows]
    coordinates = np.asarray([list(map(float, row[1:])) for row in rows])
    return symbols, coordinates


def read_endo_seed(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    symbols, coordinates = atoms_from_lines(lines[2:])
    if (int(lines[0]) != 20 or Counter(symbols) != {"C": 9, "H": 8, "O": 3}
            or coordinates.shape != (20, 3) or not np.isfinite(coordinates).all()):
        raise ValueError("Expected a finite C9H8O3 endo TS seed in XYZ format")
    return symbols, coordinates


def input_text(title, symbols, coordinates, method, optimization, frequency):
    opt = geometry_job(title, symbols, coordinates, f"{method} {optimization} {SCF_GRID}")
    freq = checkpoint_job(f"{method} {frequency}")
    return f"{opt}--Link1--\n{freq}"


def geometry_job(title, symbols, coordinates, route, tail=""):
    atoms = "\n".join(f"{symbol:2} {x: .10f} {y: .10f} {z: .10f}"
                      for symbol, (x, y, z) in zip(symbols, coordinates, strict=True))
    return f"{LINK0}#p {route}\n\n{title}\n\n0 1\n{atoms}\n\n{tail}"


def checkpoint_job(route):
    return f"{LINK0}#p {route} Geom=AllCheck Guess=Read {SCF_GRID}\n\n"


def single_point(title, symbols, coordinates, *, method=DISPERSED):
    return geometry_job(title, symbols, coordinates, f"{method} {SCF_GRID}")


def irc_input(direction, algorithm="HPC"):
    if direction not in ("Forward", "Reverse"):
        raise ValueError("Use one explicit native IRC direction per checkpoint")
    accuracy = {"HPC": "MaxPoints=48,StepSize=18,ReCalc=8", "LQA": "MaxPoints=60,StepSize=10,ReCalc=5"}
    if algorithm not in accuracy:
        raise ValueError("Choose Gaussian's HPC or LQA integrator")
    return checkpoint_job(f"{DISPERSED} IRC=({algorithm},RCFC,{direction},Phase=(2,8),{accuracy[algorithm]})")


def csgt_input(component, symbols, coordinates, orbitals=()):
    if component == "all" and not orbitals:
        options, tail = "IOp(10/93=1)", "AICD.txt\n\n"
    elif component == "pi" and len(orbitals) == 5 and len(set(orbitals)) == 5:
        options = "IOp(10/93=2) Guess=Read"
        tail = "AICD.txt\n\n" + " ".join(map(str, orbitals)) + "\n\n"
    else:
        raise ValueError("For naphthalene CSGT, use all electrons or five assigned occupied π orbitals")
    route = f"{NAPHTHALENE} NMR=CSGT {options} SCF=Tight Integral=UltraFine"
    return geometry_job(f"QCBlender tutorial naphthalene CSGT {component}", symbols, coordinates, route, tail)


def prepare(destination, endo_seed=None):
    destination.mkdir(parents=True, exist_ok=True)
    symbols, coordinates = atoms_from_lines(PARA_NITROANILINE.splitlines())
    write_input(destination, "p-nitroaniline", symbols, coordinates, DISPERSED,
                "Opt=(Tight,MaxCycles=100)", "Freq=Raman Pop=NBO")
    molecule, coordinates = conformer("c1ccc2ccccc2c1", "C10H8")
    symbols = [atom.GetSymbol() for atom in molecule.GetAtoms()]
    coordinates = align_naphthalene(coordinates)
    coordinates[:, 2] = 0  # planar seed; the Cartesian optimization and frequency calculation use NoSymm
    write_input(destination, "naphthalene", symbols, coordinates, NAPHTHALENE,
                "Opt=(Tight,MaxCycles=100)", "Freq")
    for name, symbols, coordinates in phenol_seeds():
        write_input(destination, name, symbols, coordinates, DISPERSED, "Opt=(Tight,MaxCycles=150)", "Freq Pop=NBO")
    if endo_seed:
        symbols, coordinates = read_endo_seed(endo_seed)
        write_input(destination, "da-endo-ts", symbols, coordinates, DISPERSED,
                    "Opt=(TS,CalcFC,Tight,MaxCycles=100)", "Freq")


def write_input(destination, name, symbols, coordinates, method, optimization, frequency):
    path = destination / f"{name}.gjf"
    with path.open("x", encoding="ascii", newline="\n") as stream:
        stream.write(input_text(f"QCBlender tutorial {name}", symbols, coordinates, method, optimization, frequency))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--endo-seed", type=Path, help="XYZ with documented endo TS seed atom order")
    args = parser.parse_args()
    prepare(args.destination, args.endo_seed)


if __name__ == "__main__":
    main()
