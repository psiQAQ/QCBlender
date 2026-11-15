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
from qcblender.evaluate import evaluate_points
from qcblender.external_fields import pair_cubes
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
    wave, _, summary = stationary(source, FORMULA, 0, nbo=True)
    positions = wave.arrays["positions"]
    atoms = wave.arrays["atomic_numbers"]
    require(np.array_equal(atoms[:13], atoms[13:]) and atoms[0] == atoms[13] == 8,
            "Phenol dimer fragment order is inconsistent")
    require(not any(a < 13 <= b for a, b in wave.arrays["bonds"]), "Phenol fragment connectivity changed")
    carbons = [positions[start:start + 13][atoms[start:start + 13] == 6] for start in (0, 13)]
    centroids = [xyz.mean(axis=0) for xyz in carbons]
    normals = [np.linalg.svd(xyz - center, full_matrices=False)[2][-1] for xyz, center in zip(carbons, centroids, strict=True)]
    ohs = [next(b for a, b in wave.arrays["bonds"] if a == start and atoms[b] == 1) for start in (0, 13)]
    native_nbo = (source / "output.log").read_text(encoding="ascii", errors="replace").split("Natural Bond Orbitals (Summary)")[1]
    units = re.findall(r"(?m)^\s*Total unit\s+(\d+)\s+", native_nbo)
    require(units == ["1", "2"], "Expected both native phenol NBO molecular units")
    summary["nbo"].update(producer="Gaussian NBO 3.1", molecular_units=len(units), frequency_job_number=2)
    summary.pop("total_energy_hartree")  # No dimer energy ranking or inferred binding energy.
    summary.update(fragments_1based=FRAGMENTS,
                   ring_plane_angle_degrees=float(np.degrees(np.arccos(np.clip(abs(normals[0] @ normals[1]), 0, 1)))),
                   ring_centroid_separation_angstrom=float(np.linalg.norm(centroids[1] - centroids[0])),
                   o_to_other_oh_h_angstrom=[float(np.linalg.norm(positions[0] - positions[ohs[1]])),
                                            float(np.linalg.norm(positions[13] - positions[ohs[0]]))],
                   oh_hydrogen_atom_numbers_1based=[int(h) + 1 for h in ohs],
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


def igmh_components(wave, job):
    reports = {}
    for component, filename in [("inter", "dg_inter.cub"), ("intra", "dg_intra.cub"), ("total", "dg.cub")]:
        fields = pair_cubes(job / filename, job / "sl2r.cub", "IGMH", "electron/bohr^4", "electron/bohr^3",
                            igmh_component=component, igmh_fragments=FRAGMENTS,
                            igmh_declaration_source="Multiwfn 2026.9.20 native run; fragments 1–13 and 14–26")
        compare_sources(wave, fields)
        reports[component] = dict(filename=filename, **cube_range(read_cube(job / filename)))
    return reports


def pna_esp(executable, source, work, destination):
    wave = read_fchk(source)
    surface_commands = ["12", "0", "1", "2", "9", "all", "-100,100", "40", "3", "-1", "-1", "q"]
    surface = native(executable, source, work / "surface", surface_commands, ["surfanalysis.pdb"])
    data = import_esp(wave, surface / "surfanalysis.pdb", surface / "stdout.log", SURFACE,
                      "kcal/mol", "kcal/mol", "angstrom^2")
    # The ESP grid reads the density Cube's exact affine grid; menu 1 would instead
    # generate an independent low-quality grid in this installed Multiwfn version.
    commands = ["5", "1", "-10", f"{3 / BOHR_ANGSTROM:.12f}", "4", f"{.15 / BOHR_ANGSTROM:.12f}",
                "2", "0", "5", "12", "8", "density.cub", "2", "0", "q"]
    grids = native(executable, source, work / "grids", commands, ["density.cub", "totesp.cub"], timeout=1800)
    density, potential = [read_cube(grids / filename) for filename in ("density.cub", "totesp.cub")]
    first, second = [entry.metadata["fields"][0] for entry in (density, potential)]
    compare_sources(wave, density)
    compare_sources(wave, potential)
    for key in ("shape", "origin", "steps"):
        np.testing.assert_array_equal(first[key], second[key])
    checks = {}
    for filename, cube, quantity, unit in [("density.cub", density, "electron_number_density", "electron/bohr^3"),
                                           ("totesp.cub", potential, "electrostatic_potential", "hartree/e")]:
        field = cube.metadata["fields"][0]
        values = cube.arrays[field["array"]]
        indices = np.linspace(0, values.size - 1, 12, dtype=int)
        ijk = np.array(np.unravel_index(indices, values.shape)).T
        points = np.asarray(field["origin"]) + ijk @ np.asarray(field["steps"])
        direct, valid = evaluate_points(wave, points, quantity)
        require(valid.all(), "Native grid check selected an excluded nuclear point")
        np.testing.assert_allclose(values.ravel()[indices], direct, rtol=2e-5, atol=1e-6)
        checks[filename] = dict(quantity=quantity, unit=unit, **cube_range(cube),
                                direct_sample_count=len(indices),
                                direct_sample_max_error=float(abs(values.ravel()[indices] - direct).max()))
    require(density.arrays[first["array"]].min() >= 0, "Negative total electron density")
    require(potential.arrays[second["array"]].min() < 0 < potential.arrays[second["array"]].max(),
            "Expected positive and negative ESP samples for pNA")
    retain(surface, destination / "surface", ["surfanalysis.pdb"])
    retain(grids, destination / "grids", ["density.cub", "totesp.cub"])
    analysis = data.metadata["analysis"]
    report = dict(status="Passed", source=wave.metadata["source"], surface=SURFACE,
                  surface_value_unit="kcal/mol", surface_area_unit="angstrom^2",
                  extrema=len(analysis["extrema"]), area_bins=len(analysis["area_bins"]), area_sum=analysis["area_sum"],
                  spacing_angstrom=.15, extension_angstrom=3., fields=checks,
                  direct_sample_tolerances=dict(rtol=2e-5, atol=1e-6),
                  scope="Finite teaching grid and native molecular-surface quadrature; no grid-convergence claim")
    write_report(destination / "manifest.json", report)
    return report


def phenol_fields(executable, source, work, destination):
    wave = read_fchk(source)
    summary = {"reference": wave.metadata["source"], "fields": {}, "fragments_1based": FRAGMENTS}
    recipes = [
        ("igmh", ["20", "11", "2", "1-13", "14-26", "-10", "3", "2", "3", "6", "2", "n", "0", "0", "q"],
         ["dg_inter.cub", "sl2r.cub", "atmdg.txt", "IBSIW.txt", "dg_intra.cub", "dg.cub"], IGM_SETTINGS),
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
                report["components"] = igmh_components(wave, job)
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
    parser.add_argument("kind", choices=("pna", "pna-esp", "phenol-fields", "phenol-bader", "phenol-nocv"))
    parser.add_argument("executable", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--fragments", type=Path, nargs=2)
    parser.add_argument("--spacings", type=float, nargs="+", default=[.2, .15, .12, .10])
    args = parser.parse_args()
    functions = {"pna": pna_analysis, "pna-esp": pna_esp, "phenol-fields": phenol_fields, "phenol-bader": phenol_bader,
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
