"""Run the tutorial's native Multiwfn analyses using existing sample workflows."""

from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import shutil

import numpy as np
from periodictable import elements

from qcblender.analysis_data import import_aim, import_esp, import_ets
from qcblender.association import compare_sources
from qcblender.cube import read_cube
from qcblender.data import BOHR_ANGSTROM, orbital_selection
from qcblender.external_fields import pair_cubes
from qcblender.nbo import ORBITAL
from qcblender.nocv import import_nocv
from qcblender.quantitative_analysis import parse_multiwfn
from qcblender.reactivity import canonical_fchk_evidence, composition_run_evidence, fmo_analysis
from qcblender.readers import read_fchk
from tools.generate_analysis_samples import run, sha
from tools.tutorial_science_inputs import single_point
from tools.tutorial_science_results import require, stationary


FORMULA = Counter({6: 12, 1: 12, 8: 2})
FRAGMENTS = [list(range(1, 14)), list(range(14, 27))]
SURFACE = "rho=0.001 electron/bohr^3"
IGM_SETTINGS = {"IGMvdwscl": "0", "IRI_rhocut": "0", "uservar": "0"}


def write_report(path, report):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2) + "\n")


def native(executable, source, work, commands, outputs, settings=None, timeout=900):
    receipt = work / "run.json"
    if receipt.exists():
        record = json.loads(receipt.read_text(encoding="utf-8"))
    else:
        record = run(executable, source, work, commands, settings, timeout)
    require(record["returncode"] == 0 and not record.get("timed_out"), f"Native Multiwfn failed at {work.name}")
    require(record["input_sha256"] == sha(source) and record["commands"] == commands
            and record["settings"] == dict(nthreads="4", isilent="1", **(settings or {}))
            and record["executable_sha256"] == sha(executable), f"Multiwfn run identity differs at {work.name}")
    for name in outputs:
        expected = record["outputs"].get(name)
        require(expected is not None and (work / name).stat().st_size > 0 and sha(work / name) == expected["sha256"],
                f"Missing or changed native Multiwfn output {work.name}/{name}")
    log = (work / "stdout.log").read_text(errors="replace")
    require(not re.search(r"(?m)^\s*Error:", log), f"Native Multiwfn emitted an error at {work.name}")
    return work


def retain(work, destination, outputs):
    destination.mkdir(parents=True, exist_ok=True)
    for name in dict.fromkeys(["run.json", "stdin.txt", "stdout.log", *outputs]):
        target = destination / name
        if target.exists():
            require(sha(work / name) == sha(target), f"Existing tutorial file differs from native output: {target}")
        else:
            shutil.copyfile(work / name, target)


def pna_analysis(executable, canonical, work, destination):
    source = canonical / "p-nitroaniline-sp.fchk"
    wave = read_fchk(source)
    parameters = canonical_fchk_evidence(source, canonical / "p-nitroaniline-sp.log")
    require(parameters["status"] == "verified", "FMO requires verified native canonical SCF identity")
    frontier = [str(orbital_selection(wave, "alpha", name)["source_number"]) for name in ("HOMO", "LUMO")]
    methods = [
        ("mulliken", "atomic_property", "Mulliken", ["7", "5", "1", "y", "0", "0", "q"], "stdout.log"),
        ("hirshfeld", "atomic_property", "Hirshfeld", ["7", "1", "1", "y", "0", "q"], "stdout.log"),
        ("adch", "atomic_property", "ADCH", ["7", "11", "1", "y", "0", "q"], "stdout.log"),
        ("mayer", "bond_order", "Mayer", ["9", "1", "y", "0", "q"], "bndmat.txt"),
        ("wiberg", "bond_order", "Wiberg-Lowdin", ["9", "3", "y", "0", "q"], "bndmat.txt"),
        ("fuzzy", "bond_order", "Fuzzy", ["9", "7", "y", "0", "q"], "bndmat.txt"),
        ("frontier-composition", "orbital_composition", "Hirshfeld", ["8", "8", "1", *frontier, "0", "-10", "q"], "stdout.log"),
    ]
    summary = {"reference": wave.metadata["source"], "methods": {}}
    for name, kind, method, commands, filename in methods:
        job = native(executable, source, work / name, commands, [filename])
        tables = parse_multiwfn(job / filename, kind, wave, method=method)
        report = {"row_counts": [len(table["rows"]) for table in tables]}
        if kind == "atomic_property":
            charge_sum = sum(row["value"] for row in tables[0]["rows"])
            require(abs(charge_sum) < 1e-4, f"Native {method} atomic charges do not close to neutral")
            report["charge_sum_e"] = charge_sum
        if kind == "orbital_composition":
            receipt = composition_run_evidence(job / "run.json")
            fmo = fmo_analysis(wave, canonical_evidence=parameters, composition_sets=tables, composition_receipt=receipt)
            report["fmo_results"] = {table["kind"]: len(table["rows"]) for table in fmo.metadata["result_sets"]}
            require(report["fmo_results"] == {"fmo_global": 7, "fmo_local": 16}, "Incomplete same-source FMO result")
        retain(job, destination / name, [filename])
        summary["methods"][name] = report
    write_report(destination / "manifest.json", summary)
    return summary


def phenol_stationary(source, destination):
    wave, _, summary = stationary(source, FORMULA, 0)
    positions = wave.arrays["positions"]
    atoms = wave.arrays["atomic_numbers"]
    require(np.array_equal(atoms[:13], atoms[13:]) and atoms[0] == atoms[13] == 8,
            "Phenol dimer fragment order is inconsistent")
    require(not any(a < 13 <= b for a, b in wave.arrays["bonds"]), "Phenol fragment connectivity changed")
    carbons = [positions[start:start + 13][atoms[start:start + 13] == 6] for start in (0, 13)]
    centroids = [xyz.mean(axis=0) for xyz in carbons]
    normals = [np.linalg.svd(xyz - center, full_matrices=False)[2][-1] for xyz, center in zip(carbons, centroids, strict=True)]
    ohs = [next(b for a, b in wave.arrays["bonds"] if a == start and atoms[b] == 1) for start in (0, 13)]
    summary.pop("total_energy_hartree")  # No dimer energy ranking or inferred binding energy.
    summary.update(fragments_1based=FRAGMENTS,
                   ring_plane_angle_degrees=float(np.degrees(np.arccos(np.clip(abs(normals[0] @ normals[1]), 0, 1)))),
                   ring_centroid_separation_angstrom=float(np.linalg.norm(centroids[1] - centroids[0])),
                   o_to_other_oh_h_angstrom=[float(np.linalg.norm(positions[0] - positions[ohs[1]])),
                                            float(np.linalg.norm(positions[13] - positions[ohs[0]]))],
                   oh_hydrogen_atom_numbers_1based=[int(h) + 1 for h in ohs],
                   nbo=native_dimer_nbo(source / "output.log"),
                   scope="Gas-phase local structures; qualitative interaction analysis")
    destination.mkdir(parents=True, exist_ok=False)
    for name in ("input.gjf", "output.log", "result.fchk"):
        shutil.copyfile(source / name, destination / name)
    with (destination / "optimized.xyz").open("x", encoding="ascii", newline="\n") as stream:
        stream.write(f"26\nOptimized phenol dimer, Gaussian 16 B3LYP-D3(BJ)/def2-SVP, angstrom\n")
        for number, (x, y, z) in zip(atoms, positions, strict=True):
            stream.write(f"{elements[int(number)].symbol:2} {x:.10f} {y:.10f} {z:.10f}\n")
    write_report(destination / "manifest.json", summary)
    return wave, summary


def native_dimer_nbo(path):
    text = path.read_text(encoding="ascii", errors="replace")
    require(text.count("Natural Bond Orbitals (Summary)") == 1, "Expected one native NBO summary")
    before, after = text.split("Natural Bond Orbitals (Summary)")
    unit_ends = list(re.finditer(r"(?m)^\s*Total unit\s+(\d+)\s+", after))
    require([int(match[1]) for match in unit_ends] == [1, 2], "Expected two native phenol NBO molecular units")
    known = {int(match[1]) for line in after[:unit_ends[-1].start()].splitlines() if (match := ORBITAL.match(line))}
    e2 = before.split("Second Order Perturbation Theory Analysis of Fock Matrix in NBO Basis")[-1]
    interactions = []
    for line in e2.splitlines():
        if "/" in line and (donor := ORBITAL.match(line)) and (acceptor := ORBITAL.match(line.split("/", 1)[1])):
            interactions.append((int(donor[1]), int(acceptor[1])))
    require(interactions and all(donor in known and acceptor in known for donor, acceptor in interactions),
            "Native NBO E(2) references are inconsistent with the two molecular summaries")
    return {"producer": "Gaussian NBO 3.1", "frequency_job_number": 2, "molecular_units": 2,
            "orbitals": len(known), "second_order_interactions": len(interactions)}


def prepare_fragments(dimer, destination):
    wave = read_fchk(dimer / "result.fchk")
    for index, start in enumerate((0, 13), 1):
        positions = wave.arrays["positions"][start:start + 13]
        symbols = [elements[int(z)].symbol for z in wave.arrays["atomic_numbers"][start:start + 13]]
        title = f"QCBlender tutorial phenol dimer frozen fragment {index}"
        with (destination / f"phenol-fragment-{index}.gjf").open("x", encoding="ascii", newline="\n") as stream:
            stream.write(single_point(title, symbols, positions))


def cube_range(dataset):
    field = dataset.metadata["fields"][0]
    values = dataset.arrays[field["array"]]
    return {"shape": field["shape"], "range": [float(values.min()), float(values.max())]}


def phenol_fields(executable, source, work, destination):
    wave = read_fchk(source)
    summary = {"reference": wave.metadata["source"], "fields": {}, "fragments_1based": FRAGMENTS}
    recipes = [
        ("igmh", ["20", "11", "2", "1-13", "14-26", "-10", "3", "2", "3", "6", "2", "n", "0", "0", "q"],
         ["dg_inter.cub", "sl2r.cub", "atmdg.txt", "IBSIW.txt"], IGM_SETTINGS),
        ("iri", ["20", "4", "-10", "3", "2", "3", "0", "0", "q"], ["func2.cub", "func1.cub"], IGM_SETTINGS),
        ("esp", ["12", "0", "1", "2", "9", "all", "-100,100", "40", "3", "-1", "-1", "q"], ["surfanalysis.pdb"], {}),
        ("aim", ["2", "2", "3", "4", "8", "-4", "6", "0", "-5", "6", "0", "7", "0", "-10", "q"],
         ["CPs.pdb", "paths.pdb", "CPprop.txt"], {}),
    ]
    for name, commands, files, settings in recipes:
        job = native(executable, source, work / name, commands, files, settings)
        if name in {"igmh", "iri"}:
            options = (dict(igmh_component="inter", igmh_fragments=FRAGMENTS,
                            igmh_declaration_source="Multiwfn 2026.9.20 native run; fragments 1–13 and 14–26")
                       if name == "igmh" else {"iri_exponent": 1.1})
            geometry_unit = "electron/bohr^4" if name == "igmh" else "electron^-0.1 bohr^-0.7"
            fields = pair_cubes(job / files[0], job / files[1], name.upper(), geometry_unit, "electron/bohr^3", **options)
            compare_sources(wave, fields)
            stats = [cube_range(read_cube(job / filename)) for filename in files[:2]]
            require(stats[0]["shape"] == stats[1]["shape"] and stats[1]["range"][0] < 0 < stats[1]["range"][1],
                    f"{name} geometry/color grid mismatch or no signed density values")
            report = dict(native_cube_stats=stats, shape=fields.metadata["fields"][0]["shape"])
            if name == "igmh":
                tables = parse_multiwfn(job / "stdout.log", name, wave, companion_path=job / "atmdg.txt",
                                        parameters={"fragments_1based": FRAGMENTS})
                report["contributions"] = {table["kind"]: len(table["rows"]) for table in tables}
        elif name == "esp":
            data = import_esp(wave, job / "surfanalysis.pdb", job / "stdout.log", SURFACE,
                              "kcal/mol", "kcal/mol", "angstrom^2")
            stats = data.metadata["analysis"]
            report = dict(extrema=len(stats["extrema"]), area_bins=len(stats["area_bins"]), area_sum=stats["area_sum"],
                          surface=SURFACE, area_unit="angstrom^2", value_unit="kcal/mol")
        else:
            data = import_aim(wave, *(job / name for name in files))
            report = {name: len(data.metadata["analysis"][name]) for name in ("critical_points", "paths", "properties")}
        retain(job, destination / name, files)
        summary["fields"][name] = report
    write_report(destination / "manifest.json", summary)
    return summary


def phenol_bader(executable, source, work, destination, spacings):
    wave = read_fchk(source)
    require(len(spacings) >= 2 and all(0 < right < left for left, right in zip(spacings, spacings[1:])),
            "Bader comparison requires at least two successively finer positive grid spacings")
    reports, previous, qualified = [], None, False
    for spacing in spacings:
        name = f"spacing-{spacing:.3f}"
        commands = ["17", "1", "1", "5", f"{spacing:g}", "7", "2", "1", "-10", "q"]
        job = native(executable, source, work / name, commands, ["stdout.log"], timeout=3600)
        table = parse_multiwfn(job / "stdout.log", "bader", wave,
                               parameters={"grid_spacing_bohr": spacing})[0]
        populations = {row["atom"]: row["electrons"] for row in table["rows"] if row["basin_type"] == "nuclear"}
        missing = sorted(set(range(1, 27)) - populations.keys())
        diagnostics = table["diagnostics"]
        report = dict(spacing_bohr=spacing, closure_error_e=diagnostics["closure_error"], populations=populations,
                      missing_atom_numbers_1based=missing, excluded_integrals=diagnostics["excluded_integrals"])
        if not missing and previous:
            report["max_population_shift_e"] = max(abs(populations[key] - previous[key]) for key in populations)
            qualified = abs(report["closure_error_e"]) < .1 and report["max_population_shift_e"] < .1
        retain(job, destination / name, [])
        reports.append(report)
        if qualified:
            break
        previous = populations if not missing else None
    report = dict(status="Passed" if qualified else "Failed", source=wave.metadata["source"], results=reports,
                  comparison_limit_e=.1, scope="Qualitative, mixed-grid integrated electron populations")
    write_report(destination / "manifest.json", report)
    return report


def phenol_nocv(executable, source, fragments, work, destination):
    wave = read_fchk(source)
    for index, path in enumerate(fragments):
        fragment = read_fchk(path)
        atoms = slice(13 * index, 13 * (index + 1))
        np.testing.assert_array_equal(fragment.arrays["atomic_numbers"], wave.arrays["atomic_numbers"][atoms])
        np.testing.assert_allclose(fragment.arrays["positions"], wave.arrays["positions"][atoms], atol=2e-7, rtol=0)
        require(fragment.metadata["electron_count"] == 50 and fragment.metadata["method"] == wave.metadata["method"]
                and fragment.metadata["basis_name"] == wave.metadata["basis_name"], "Frozen fragment wavefunction identity differs")
    relative = [os.path.relpath(path.resolve(), work.resolve()) for path in fragments]
    norba = wave.metadata["orbitals"]["norba"]
    commands = ["23", "2", *relative, "-2", "-4", "ets-nocv.txt", "-5", "1", "7", "1", "nocv-pair1.cub", "q",
                "6", "1", "nocv-orb1.cub", "6", str(norba), "nocv-orb-negative.cub", "-10", "q"]
    outputs = ["ets-nocv.txt", "nocv-pair1.cub", "nocv-orb1.cub", "nocv-orb-negative.cub"]
    job = native(executable, source, work, commands, outputs)
    table = import_ets(wave, job / "ets-nocv.txt", "kcal/mol")
    pair = table.metadata["analysis"]["pairs"][0]
    deformation = import_nocv(job / "nocv-pair1.cub", table, 1, "Total", "electron/bohr^3")
    field = deformation.metadata["fields"][0]
    signed = deformation.arrays[field["array"]]
    orbital_values = [read_cube(job / name).arrays["cube_0"] for name in outputs[2:]]
    estimate = pair["positive_eigenvalue"] * orbital_values[0] ** 2 + pair["negative_eigenvalue"] * orbital_values[1] ** 2
    error = float(np.max(abs(estimate - signed)))
    require(error < 3e-6, "Native NOCV pair density differs from its two signed orbital components")
    retain(job, destination, outputs)
    report = dict(status="Passed", source=wave.metadata["source"], fragment_fchk_sha256=[sha(path) for path in fragments],
                  approximation="Actual complex Kohn–Sham matrix reconstruction; frozen phenol fragments",
                  pair_count=len(table.metadata["analysis"]["pairs"]), pair_density_max_error=error,
                  pair_integral_e=float(signed.sum() * abs(np.linalg.det(field["steps"])) / BOHR_ANGSTROM ** 3))
    write_report(destination / "manifest.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("pna", "phenol-fields", "phenol-bader", "phenol-nocv"))
    parser.add_argument("executable", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--fragments", type=Path, nargs=2)
    parser.add_argument("--spacings", type=float, nargs="+", default=[.2, .15, .12, .10])
    args = parser.parse_args()
    functions = {"pna": pna_analysis, "phenol-fields": phenol_fields, "phenol-bader": phenol_bader,
                 "phenol-nocv": phenol_nocv}
    positional = [args.executable, args.source, args.work, args.destination]
    if args.kind == "phenol-nocv":
        if not args.fragments:
            parser.error("phenol-nocv requires two frozen fragment FCHK files")
        positional.insert(2, args.fragments)
    if args.kind == "phenol-bader":
        positional.append(args.spacings)
    print(json.dumps(functions[args.kind](*positional)))


if __name__ == "__main__":
    main()
