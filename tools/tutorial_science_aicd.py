"""Prepare naphthalene CSGT inputs and validate the same-wavefunction π identity."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np
from gbasis.evals.eval import evaluate_basis
from iodata import load_one
from iodata.overlap import compute_overlap
from periodictable import elements

from qcblender.aicd import FORMAT, UNIT, import_aicd
from qcblender.association import compare_sources
from qcblender.data import BOHR_ANGSTROM
from qcblender.evaluate import prepare
from qcblender.readers import read_fchk
from tools.tutorial_science_inputs import align_naphthalene, atoms_from_lines, csgt_input
from tools.tutorial_science_results import require, stationary


FORMULA = Counter({6: 10, 1: 8})


def write_new(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text)


def native_csgt(work):
    receipt = json.loads((work / "run.json").read_text(encoding="utf-8"))
    require(receipt["state"] == "completed" and receipt["normal_terminations"] == 1 and receipt["formchk_exit_code"] == 0,
            "Native CSGT job did not complete")
    require((work / "AICD.txt").stat().st_size > 0, "Native CSGT response dump is absent")
    return read_fchk(work / "result.fchk")


def prepare_all(source, destination):
    wave, _, report = stationary(source, FORMULA, 0)
    symbols = [elements[int(z)].symbol for z in wave.arrays["atomic_numbers"]]
    coordinates = align_naphthalene(wave.arrays["positions"])
    require(np.linalg.norm(coordinates[:, 2]) < 9e-6, "Optimized naphthalene does not meet the π planarity gate")
    write_new(destination / "naphthalene-csgt-all.gjf", csgt_input("all", symbols, coordinates))
    report["out_of_plane_norm_angstrom"] = float(np.linalg.norm(coordinates[:, 2]))
    write_new(destination / "naphthalene-stationary.json", json.dumps(report, indent=2) + "\n")
    return report


def pi_orbitals(wave):
    """Classify occupied MOs by reflection parity at paired molecular-plane samples."""
    mol, basis, _, _ = prepare(wave)
    xyz = wave.arrays["positions"]
    center = xyz.mean(axis=0)
    normal = np.linalg.svd(xyz - center, full_matrices=False)[2][-1]
    if normal[np.argmax(abs(normal))] < 0:
        normal = -normal
    signed = (xyz - center) @ normal
    require(np.linalg.norm(signed) < 1e-5, "The CSGT generating geometry is not planar")
    plane = xyz - np.outer(signed, normal)
    carbon = plane[wave.arrays["atomic_numbers"] == 6]
    samples = np.vstack((carbon, (carbon + np.roll(carbon, 1, axis=0)) / 2, center))
    offset = np.vstack([samples + h * normal for h in (.28, .52, .82)])
    reflected = offset - 2 * np.outer((offset - center) @ normal, normal)
    occupied = np.flatnonzero(mol.mo.occs > 1.999999)
    coeff = mol.mo.coeffsa[:, occupied]
    first = coeff.T @ evaluate_basis(basis, offset / BOHR_ANGSTROM, screen_basis=False)
    second = coeff.T @ evaluate_basis(basis, reflected / BOHR_ANGSTROM, screen_basis=False)
    odd = np.square(first - second).sum(axis=1)
    even = np.square(first + second).sum(axis=1)
    require(np.all(odd + even > 1e-14), "Reflection samples cannot resolve a vanishing orbital")
    fractions = odd / (odd + even)
    require(np.all((fractions < 0.005) | (fractions > 0.995)), "Occupied CSGT orbitals mix plane-reflection parity")
    selected = (occupied[fractions > .995] + 1).tolist()
    require(len(selected) == 5 and len(occupied) == 34, "Expected five π and 34 total occupied orbitals")
    return dict(orbital_numbers=selected, total_occupied=(occupied + 1).tolist(), pi_electrons=10,
                plane_normal_xyz=normal.tolist(), sample_pairs=len(offset),
                reflection_odd_fraction={int(number + 1): float(value) for number, value in zip(occupied, fractions, strict=True)},
                fchk=wave.metadata["source"])


def prepare_pi(all_source, destination):
    wave = native_csgt(all_source)
    assignment = pi_orbitals(wave)
    source = (all_source / "input.gjf").read_text(encoding="ascii")
    geometry = source.split("\n\n")[2].splitlines()
    require(geometry[0] == "0 1", "Expected the all-electron input's fixed neutral-singlet geometry")
    symbols, coordinates = atoms_from_lines(geometry[1:])
    require(symbols == [elements[int(z)].symbol for z in wave.arrays["atomic_numbers"]], "CSGT atom identity changed")
    write_new(destination / "naphthalene-csgt-pi.gjf",
              csgt_input("pi", symbols, coordinates, assignment["orbital_numbers"]))
    write_new(destination / "naphthalene-pi-assignment.json", json.dumps(assignment, indent=2) + "\n")
    return assignment


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def freeze(opt_source, all_source, pi_source, destination):
    opt, _, _ = stationary(opt_source, FORMULA, 0)
    waves = {"all": native_csgt(all_source), "pi": native_csgt(pi_source)}
    assignment = pi_orbitals(waves["all"])
    comparison = compare_sources(opt, waves["all"], allow_rigid=True, tolerance_angstrom=3e-6)
    compare_sources(waves["all"], waves["pi"], tolerance_angstrom=2e-6)
    all_mol = load_one(str(all_source / "result.fchk"), fmt="fchk")
    pi_mol = load_one(str(pi_source / "result.fchk"), fmt="fchk")
    overlap = compute_overlap(all_mol.obasis, all_mol.atcoords)
    occ = len(assignment["total_occupied"])
    mo_overlap = np.abs(all_mol.mo.coeffsa[:, :occ].T @ overlap @ pi_mol.mo.coeffsa[:, :occ])
    occupied_error = float(np.max(abs(mo_overlap - np.eye(occ))))
    require(occupied_error < 2e-4, "The π job changed the occupied canonical orbital ordering")
    require(abs(all_mol.energy - pi_mol.energy) < 2e-7, "The all-electron and π jobs changed the electronic energy")

    destination.mkdir(parents=True, exist_ok=False)
    analyses = {}
    for component, source in [("all", all_source), ("pi", pi_source)]:
        target = destination / component
        target.mkdir()
        files = {}
        for role, name in [("tensor", "AICD.txt"), ("log", "output.log"), ("input", "input.gjf")]:
            shutil.copyfile(source / name, target / name)
            files[role] = {"path": name, "sha256": sha(target / name)}
        shutil.copyfile(source / "result.fchk", target / "naphthalene.fchk")
        declaration = {"format": FORMAT, "coordinate_unit": "bohr", "response_unit": UNIT, "job_index": 0,
                       "component": component, "orbitals": [] if component == "all" else assignment["orbital_numbers"],
                       "files": files}
        if component == "pi":
            declaration["orbital_assignment_evidence"] = (
                "Five occupied MOs classified by odd reflection parity on paired samples from the same native all-electron FCHK; "
                f"SHA-256 {assignment['fchk']['sha256']}. Corresponding occupied canonical orbital overlaps verified.")
        path = target / "source.json"
        write_new(path, json.dumps(declaration, indent=2) + "\n")
        analyses[component] = import_aicd(waves[component], path)

    for key in ("aicd_points_bohr", "aicd_weights", "aicd_ids"):
        np.testing.assert_array_equal(analyses["all"].arrays[key], analyses["pi"].arrays[key])
    require(not np.allclose(analyses["all"].arrays["aicd_tensors"], analyses["pi"].arrays["aicd_tensors"], rtol=1e-6),
            "The all-electron and π response tensors are indistinguishable")
    report = dict(status="Passed", assignment=assignment, occupied_overlap_max_error=occupied_error,
                  opt_to_fixed_geometry_max_error_angstrom=comparison["max_error_angstrom"],
                  native_samples=analyses["all"].metadata["analysis"]["sample_count"],
                  components={component: dict(orbitals=data.metadata["analysis"]["orbitals"],
                                              valid_nodes=data.metadata["analysis"]["remap"]["valid_nodes"])
                              for component, data in analyses.items()})
    write_new(destination / "manifest.json", json.dumps(report, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare-all", "prepare-pi", "freeze"))
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--all-source", type=Path)
    parser.add_argument("--pi-source", type=Path)
    args = parser.parse_args()
    if args.action == "prepare-all":
        result = prepare_all(args.source, args.destination)
    elif args.action == "prepare-pi":
        result = prepare_pi(args.source, args.destination)
    else:
        if args.all_source is None or args.pi_source is None:
            parser.error("freeze requires --all-source and --pi-source")
        result = freeze(args.source, args.all_source, args.pi_source, args.destination)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
