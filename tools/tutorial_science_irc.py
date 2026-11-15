"""Qualify the endo cycloaddition and preserve the accepted native IRC points."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
import shutil

import numpy as np
from iodata import load_one
from iodata.overlap import compute_overlap
from periodictable import elements

from qcblender.data import BOHR_ANGSTROM
from qcblender.irc import import_irc, import_irc_mayer
from qcblender.readers import read_fchk, source_record
from tools.tutorial_science_inputs import DISPERSED, input_text, single_point
from tools.tutorial_science_results import require, stationary


FORMULA = Counter({6: 9, 1: 8, 8: 3})
FORMING_PAIRS = np.array([[1, 7], [2, 10]])  # Table S4 atom order, zero-based
REACTANT_BONDS = {(0, 1), (1, 2), (2, 3), (3, 4), (0, 4), (3, 5), (0, 6), (2, 15), (1, 16),
                  (7, 8), (8, 9), (9, 10), (10, 11), (7, 11), (8, 12), (9, 13), (10, 14), (7, 17), (11, 18), (11, 19)}
SEED_REFERENCE = "https://www.wiley-vch.de/contents/jc_2046/2005/o040424_s.pdf"


def forming_bonds(positions):
    return np.linalg.norm(positions[FORMING_PAIRS[:, 0]] - positions[FORMING_PAIRS[:, 1]], axis=1)


def endo_alignment(positions):
    anhydride = positions[[0, 3]].mean(axis=0) - positions[[1, 2]].mean(axis=0)
    diene = positions[[8, 9]].mean(axis=0) - positions[11]
    return float(np.dot(anhydride, diene) / (np.linalg.norm(anhydride) * np.linalg.norm(diene)))


def transition_state(source):
    wave, log, report = stationary(source, FORMULA, 1)
    positions = wave.arrays["positions"]
    require(endo_alignment(positions) > 0.5, "The anhydride carbonyl group is not oriented toward the long bridge")
    mode = log.arrays["mode_displacements"][np.argmin(log.arrays["mode_frequencies"])]
    mode = mode / np.linalg.norm(mode, axis=1).max()
    minus = forming_bonds(positions - .05 * mode)
    plus = forming_bonds(positions + .05 * mode)
    shifts = plus - minus
    require(np.all(np.abs(shifts) > .025) and shifts[0] * shifts[1] > 0,
            "The unique imaginary mode does not change both forming C–C distances together")
    report.update(forming_atom_pairs_1based=(FORMING_PAIRS + 1).tolist(),
                  forming_distances_angstrom=forming_bonds(positions).tolist(),
                  forming_mode_delta_angstrom=shifts.tolist(), displacement_limit_angstrom=.05,
                  endo_orientation_cosine=endo_alignment(positions), seed=dict(source=SEED_REFERENCE, table="S4"))
    return wave, report


def fchk_irc_fields(path):
    """Read the geometry, energy and reaction coordinate arrays from formchk."""
    lines = path.read_text(encoding="ascii").splitlines()
    fields = {}
    for line_number, line in enumerate(lines):
        field, remainder = line[:40].strip(), line[40:].split()
        if field == "IRC Reference Energy":
            fields["reference_energy_hartree"] = float(remainder[-1].replace("D", "E"))
        match = re.fullmatch(r"IRC point\s+(\d+) (Geometries|Results for each geome|Gradient at each geome)", field)
        if not match:
            continue
        count = int(remainder[-1])
        values = []
        for row in lines[line_number + 1:]:
            values.extend(float(value.replace("D", "E")) for value in row.split())
            if len(values) >= count:
                break
        require(len(values) == count and np.isfinite(values).all(), f"Incomplete native IRC array: {field}")
        fields.setdefault(int(match[1]), {})[match[2]] = np.array(values)
    return fields


def accepted_direction(source, ts_wave, direction):
    receipt = json.loads((source / "run.json").read_text(encoding="utf-8"))
    log = (source / "output.log").read_text(encoding="ascii", errors="replace")
    require(receipt["state"] == "completed" and "Normal termination of Gaussian 16" in log[-6000:],
            f"Gaussian {direction} IRC did not terminate normally")
    route = next(line for line in (source / "input.gjf").read_text().splitlines() if line.startswith("#"))
    require(direction.casefold() in re.sub(r"\s+", "", route).casefold(),
            f"Native IRC input does not identify {direction}")
    raw = fchk_irc_fields(source / "result.fchk")
    require(set(raw) == {"reference_energy_hartree", 1}, f"Expected one Gaussian {direction} IRC path in FCHK")
    properties = raw[1]
    geometry = properties["Geometries"].reshape(-1, len(ts_wave.arrays["positions"]), 3) * BOHR_ANGSTROM
    gradient = properties["Gradient at each geome"].reshape(geometry.shape)
    energy_coordinate = properties["Results for each geome"].reshape(-1, 2)
    energies = energy_coordinate[:, 0] + raw["reference_energy_hartree"]
    coordinates = np.abs(energy_coordinate[:, 1])
    log_points = [int(p) for p in re.findall(r"Point Number:\s*(\d+)\s+Path Number:", log)]
    require(len(geometry) >= 4 and len(energies) == len(geometry) and log_points == list(range(len(geometry))),
            f"Native IRC {direction} accepted-point identities differ between FCHK and log: {log_points}")
    # Gaussian's native IRC origin can be translated relative to the TS FCHK.
    # Validate the same structure without changing any native path coordinates.
    ts_positions = ts_wave.arrays["positions"]
    origin_translation = (geometry[0] - ts_positions).mean(axis=0)
    np.testing.assert_allclose(geometry[0] - origin_translation, ts_positions, atol=1e-6, rtol=0)
    np.testing.assert_allclose(energies[0], ts_wave.metadata["energies"][0]["value_hartree"], atol=5e-8, rtol=0)
    require(coordinates[0] == 0 and np.all(np.diff(coordinates) > 0), f"Non-increasing IRC distance in {direction}")
    require(np.all(np.diff(energies) <= 5e-8) and energies[-1] < energies[0], f"Non-downhill native IRC {direction}")
    evidence = {role: source_record(source / filename, role, "Gaussian 16 C.01 native IRC")
                for role, filename in [("input", "input.gjf"), ("log", "output.log"), ("fchk", "result.fchk")]}
    return {"direction": direction, "geometry": geometry, "gradient": gradient, "energy": energies,
            "reaction_coordinate": coordinates, "pes_minimum_detected": "PES minimum detected" in log,
            "route": route, "source": evidence,
            "ts_origin_translation_angstrom": origin_translation.tolist()}


def prepare_path(ts_source, directions, destination):
    ts, ts_report = transition_state(ts_source)
    paths = [accepted_direction(source, ts, direction) for direction, source in directions.items()]
    require(len(paths) == 2, "Two native directions are required")
    paths.sort(key=lambda path: forming_bonds(path["geometry"][-1]).mean(), reverse=True)
    reactant, product = paths
    require(np.all(forming_bonds(reactant["geometry"][-1]) > forming_bonds(ts.arrays["positions"]))
            and np.all(forming_bonds(product["geometry"][-1]) < forming_bonds(ts.arrays["positions"])),
            "The accepted IRC directions do not extend toward both target connectivities")

    destination.mkdir(parents=True, exist_ok=False)
    symbols = [elements[int(z)].symbol for z in ts.arrays["atomic_numbers"]]
    for endpoint, path in [("precomplex", reactant), ("cycloadduct", product)]:
        title = f"QCBlender tutorial DA IRC {endpoint} optimization"
        source = input_text(title, symbols, path["geometry"][-1], DISPERSED, "Opt=(Tight,MaxCycles=100)", "Freq")
        (destination / f"da-{endpoint}.gjf").write_text(source, encoding="ascii", newline="\n")

    records, jobs = [], []
    for path, indices, sign in [(reactant, range(len(reactant["geometry"]) - 1, 0, -1), -1),
                                (product, range(len(product["geometry"])), 1)]:
        for index in indices:
            step = len(records) + 1
            stem = f"step-{step:03d}"
            xyz = path["geometry"][index]
            records.append(dict(step=step, direction=path["direction"], point=index, coordinates_angstrom=xyz.tolist(),
                                energy_hartree=float(path["energy"][index]),
                                reaction_coordinate_sqrt_amu_bohr=float(sign * path["reaction_coordinate"][index]),
                                forming_distances_angstrom=forming_bonds(xyz).tolist(),
                                max_gradient_hartree_per_bohr=float(abs(path["gradient"][index]).max())))
            title = f"QCBlender tutorial DA native IRC {path['direction']} point {index}"
            jobs.append(single_point(title, symbols, xyz).replace("%Chk=result.chk", f"%Chk={stem}.chk", 1))
    (destination / "da-irc-sp.gjf").write_text("--Link1--\n".join(jobs), encoding="ascii", newline="\n")
    report = dict(ts=ts_report, steps=records, ts_step=len(reactant["geometry"]),
                  paths={path["direction"]: {"points_including_ts": len(path["geometry"]),
                                              "pes_minimum_detected": path["pes_minimum_detected"],
                                              "ts_origin_translation_angstrom": path["ts_origin_translation_angstrom"],
                                              "route": path["route"], "source": path["source"]} for path in paths})
    (destination / "native-path.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def mayer_matrix(source):
    mol = load_one(str(source), fmt="fchk")
    overlap = compute_overlap(mol.obasis, mol.atcoords)
    ps = mol.one_rdms["scf"] @ overlap
    require(abs(np.trace(ps) - mol.nelec) < 2e-6, "Mayer source has invalid density–overlap trace")
    centers = np.repeat([shell.icenter for shell in mol.obasis.shells], [shell.nbasis for shell in mol.obasis.shells])
    incidence = np.eye(len(mol.atnums))[centers]
    matrix = incidence.T @ (ps * ps.T) @ incidence
    return matrix, [elements[int(z)].symbol for z in mol.atnums]


def freeze_path(path_info, wave_directory, precomplex, cycloadduct, destination):
    path = json.loads(path_info.read_text(encoding="utf-8"))
    receipt = json.loads((wave_directory / "run.json").read_text(encoding="utf-8"))
    require(receipt["state"] == "completed" and receipt["normal_terminations"] == len(path["steps"]),
            "The native canonical wavefunction batch is incomplete")
    ends = {}
    for name, source, frame in [("precomplex", precomplex, path["steps"][0]),
                                ("cycloadduct", cycloadduct, path["steps"][-1])]:
        wave, _, report = stationary(source, FORMULA, 0)
        xyz = wave.arrays["positions"]
        distances = forming_bonds(xyz)
        graph = {tuple(pair) for pair in wave.arrays["bonds"]}
        if name == "precomplex":
            require(graph == REACTANT_BONDS and np.all(distances > 2.4),
                    "IRC reactant-side optimization did not produce the two intact reactants in a precomplex")
        else:
            require(graph == REACTANT_BONDS | {tuple(pair) for pair in FORMING_PAIRS}
                    and np.all(distances < 1.7) and endo_alignment(xyz) > .5,
                    "IRC product-side optimization did not produce the endo cycloadduct")
        require(report["total_energy_hartree"] <= frame["energy_hartree"] + 5e-8,
                "Optimized endpoint energy exceeds its final IRC point")
        ends[name] = dict(report, forming_distances_angstrom=distances.tolist(), source_step=frame["step"])

    destination.mkdir(parents=True, exist_ok=False)
    sources, bond_sources = [], []
    for frame in path["steps"]:
        step = frame["step"]
        stem = f"step-{step:03d}"
        wave_source = wave_directory / f"{stem}.fchk"
        data = read_fchk(wave_source)
        np.testing.assert_allclose(data.arrays["positions"], frame["coordinates_angstrom"], atol=1e-7, rtol=0)
        np.testing.assert_allclose(data.metadata["energies"][0]["value_hartree"], frame["energy_hartree"], atol=5e-8, rtol=0)
        matrix, symbols = mayer_matrix(wave_source)
        lines = ["Producer: Gaussian FCHK total SCF density and IOData overlap",
                 "Method: Mayer, dimensionless; sum of (PS)_ij (PS)_ji across each atom pair",
                 "Bond orders with absolute value >= 0.000000"]
        for pair_number, (i, j) in enumerate(zip(*np.triu_indices(len(symbols), k=1), strict=True), 1):
            lines.append(f"# {pair_number}: {i + 1}({symbols[i]}) {j + 1}({symbols[j]}) {matrix[i, j]:.12f}")
        target = f"{stem}-mayer.txt"
        (destination / target).write_text("\n".join(lines) + "\n", encoding="ascii", newline="\n")
        shutil.copyfile(wave_source, destination / wave_source.name)
        sources.append((step, wave_source.name))
        bond_sources.append((step, target))
        frame["forming_mayer_order"] = matrix[FORMING_PAIRS[:, 0], FORMING_PAIRS[:, 1]].tolist()

    for filename, column, rows in [("steps.csv", "fchk", sources), ("mayer.csv", "mayer_output", bond_sources)]:
        with (destination / filename).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["step", column])
            writer.writerows(rows)
    loaded = import_irc(destination / "steps.csv")
    bonds = import_irc_mayer(loaded, destination / "mayer.csv")
    require(np.argmax(loaded.arrays["irc_energies"]) + 1 == path["ts_step"], "IRC maximum is not at the verified TS")
    require(bonds.arrays["mayer_orders"].shape == (len(path["steps"]), 190), "Incomplete imported Mayer table")
    require(np.all(np.array(path["steps"][-1]["forming_mayer_order"]) > path["steps"][0]["forming_mayer_order"]),
            "Mayer orders did not increase for both newly formed bonds")
    with (destination / "path.xyz").open("x", encoding="ascii", newline="\n") as stream:
        for frame in path["steps"]:
            stream.write(f"{len(symbols)}\nNative Gaussian IRC, step={frame['step']}, "
                         f"energy={frame['energy_hartree']:.12f} Hartree\n")
            for symbol, (x, y, z) in zip(symbols, frame["coordinates_angstrom"], strict=True):
                stream.write(f"{symbol:2} {x:.10f} {y:.10f} {z:.10f}\n")
    for name, source in [("precomplex", precomplex), ("cycloadduct", cycloadduct)]:
        target = destination / name
        target.mkdir()
        for filename in ("input.gjf", "output.log", "result.fchk"):
            shutil.copyfile(source / filename, target / filename)
    path.update(status="Passed", endpoints=ends, energy_origin="optimized precomplex; separated reagents are distinct")
    (destination / "manifest.json").write_text(json.dumps(path, indent=2) + "\n", encoding="utf-8")
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="action", required=True)
    prepare = subparsers.add_parser("prepare")
    for name in ("ts", "forward", "reverse", "destination"):
        prepare.add_argument(name, type=Path)
    freeze = subparsers.add_parser("freeze")
    for name in ("path_info", "waves", "precomplex", "cycloadduct", "destination"):
        freeze.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.action == "prepare":
        report = prepare_path(args.ts, {"Forward": args.forward, "Reverse": args.reverse}, args.destination)
    else:
        report = freeze_path(args.path_info, args.waves, args.precomplex, args.cycloadduct, args.destination)
    print(json.dumps({"steps": len(report["steps"]), "ts_step": report["ts_step"], "paths": report["paths"]}))


if __name__ == "__main__":
    main()
