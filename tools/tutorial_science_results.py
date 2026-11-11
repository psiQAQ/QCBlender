"""Verify native tutorial jobs and derive application-ready scientific inputs."""

from __future__ import annotations

import argparse
from collections import Counter
from importlib.metadata import version
import json
from pathlib import Path
import shutil

import numpy as np
from iodata import load_one
from iodata.overlap import compute_overlap

from qcblender.data import orbital_selection
from qcblender.evaluate import evaluate_points
from qcblender.gaussian_log import inspect_log, read_log
from qcblender.nbo import parse_nbo
from qcblender.plot_data import spectrum_csv, spectrum_plot
from qcblender.readers import read_fchk, read_source
from qcblender.scientific_svg import render_svg
from qcblender.spectroscopy import spectrum


def require(condition, message):
    if not condition:
        raise ValueError(message)


def stationary(source, formula, imaginary_modes, *, nbo=False, raman=False):
    receipt = json.loads((source / "run.json").read_text(encoding="utf-8"))
    log_path, fchk_path = source / "output.log", source / "result.fchk"
    raw_log = log_path.read_text(encoding="ascii", errors="replace")
    jobs = inspect_log(log_path, include_nbo=nbo)["jobs"]
    require(receipt["state"] == "completed" and receipt["formchk_exit_code"] == 0, "Native job or formchk failed")
    require(len(jobs) == 2 and all(job["status"] == "normal" for job in jobs), "Opt and Freq both must end normally")
    optimization = raw_log.split("Normal termination of Gaussian 16", 1)[0]
    require("Optimization completed." in optimization, "Optimization did not converge before frequency calculation")
    log = read_source(log_path, job_index=1) if raman else read_log(log_path, job_index=1)
    wave = read_fchk(fchk_path)
    numbers = wave.arrays["atomic_numbers"]
    require(Counter(numbers) == formula, "Atomic composition disagrees with the intended compound")
    require(wave.metadata["charge"] == 0 and wave.metadata["spin_polarization"] == 0
            and wave.metadata["electron_count"] == int(numbers.sum()), "Expected neutral closed-shell wavefunction")
    require(log.metadata["charge"] == 0 and log.metadata["multiplicity"] == 1, "Expected neutral singlet frequency job")
    np.testing.assert_array_equal(log.arrays["atomic_numbers"], numbers)
    geometry_error = float(np.max(np.abs(log.arrays["positions"] - wave.arrays["positions"])))
    require(geometry_error < 1e-6, "Log and FCHK Cartesian coordinates disagree beyond printed precision")
    frequencies = log.arrays["mode_frequencies"]
    require(len(frequencies) == 3 * len(numbers) - 6 and np.isfinite(frequencies).all(), "Incomplete nonlinear normal modes")
    require(np.count_nonzero(frequencies < 0) == imaginary_modes and not np.any(frequencies == 0),
            f"Expected {imaginary_modes} imaginary modes, got {frequencies[frequencies <= 0].tolist()}")

    mol = load_one(str(fchk_path), fmt="fchk")
    overlap = compute_overlap(mol.obasis, mol.atcoords)
    density_overlap = mol.one_rdms["scf"] @ overlap
    trace_error = float(abs(np.trace(density_overlap) - mol.nelec))
    orthogonal_error = float(abs(mol.mo.coeffs.T @ overlap @ mol.mo.coeffs - np.eye(mol.mo.norb)).max())
    require(trace_error < 2e-6 and orthogonal_error < 2e-6, "FCHK density trace or MO overlap disagrees")
    report = {"status": "Passed", "calculation": "Gaussian 16 C.01 gas phase", "frequency_job_number": 2,
              "route": jobs[1]["route"], "method": wave.metadata["method"], "basis": wave.metadata["basis_name"],
              "charge": 0, "multiplicity": 1, "electron_count": int(mol.nelec), "atoms": numbers.tolist(),
              "total_energy_hartree": wave.metadata["energies"][0]["value_hartree"],
              "log_fchk_max_cartesian_difference_angstrom": geometry_error, "density_trace_error_e": trace_error,
              "mo_overlap_max_error": orthogonal_error, "frequencies_cm1": frequencies.tolist(),
              "imaginary_modes": int(imaginary_modes), "seconds": receipt["wall_seconds"],
              "source": {"log": log.metadata["source"], "fchk": wave.metadata["source"]},
              "parser_versions": {name: version(name) for name in ("cclib", "qc-iodata", "numpy")}}
    if nbo:
        require(jobs[1]["nbo_blocks"] == 1, "Frequency job must contain one NBO analysis")
        nbo_data = parse_nbo(log_path, 1, 0)
        require(bool(nbo_data["interactions"]), "NBO donor–acceptor E(2) results missing")
        report["nbo"] = {"block_number": 1, "orbitals": len(nbo_data["orbitals"]),
                         "second_order_interactions": len(nbo_data["interactions"])}
    return wave, log, report


def freeze_pna(source, destination):
    wave, modes, report = stationary(source, Counter({6: 6, 7: 2, 8: 2, 1: 6}), 0, nbo=True, raman=True)
    atoms = wave.arrays["atomic_numbers"]
    require(atoms.tolist() == [6] * 6 + [7] * 2 + [8] * 2 + [1] * 6,
            "Unexpected source atom ordering for the para substitution check")
    bonds = {tuple(pair) for pair in wave.arrays["bonds"]}
    expected_bonds = {(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (0, 5), (0, 6), (3, 7),
                      (7, 8), (7, 9), (1, 10), (2, 11), (4, 12), (5, 13), (6, 14), (6, 15)}
    require(bonds == expected_bonds, "Optimized geometry disagrees with neutral p-nitroaniline connectivity")
    report["frontier"] = {name: orbital_selection(wave, "alpha", name) for name in ("HOMO", "LUMO")}
    xyz = wave.arrays["positions"]
    ring_center = xyz[:6].mean(axis=0)
    normal = np.linalg.svd(xyz[:6] - ring_center, full_matrices=False)[2][-1]
    samples = np.vstack((xyz[:10] + .45 * normal, xyz[:10] - .45 * normal))
    field_checks = {}
    for name, entry in report["frontier"].items():
        values, valid = evaluate_points(wave, samples, "orbital_amplitude", orbital=entry["source_number"])
        require(valid.all() and values.min() < 0 < values.max(), f"Expected signed {name} orbital samples")
        field_checks[name] = [float(values.min()), float(values.max())]
    report["orbital_sample_bounds_bohr_minus_3_over_2"] = field_checks
    report["raman_response"] = modes.metadata["modes"]["raman_response"]

    spectra = {kind: spectrum(modes, kind, {"frequency_scale": 1, "fwhm_cm1": 16, "line_shape": "gaussian",
                                         "laser_nm": 532, "temperature_kelvin": 298.15}) for kind in ("ir", "raman")}
    for kind, result in spectra.items():
        require(all(row["excluded_reason"] is None for row in result["peaks"]), f"Incomplete native {kind} mode data")
        strongest = max(result["peaks"], key=lambda row: row["strength"])
        report[f"{kind}_spectrum"] = {"peaks": len(result["peaks"]), "parameters": result["parameters"],
                                     "strongest_source_mode": strongest["source_number"],
                                     "strongest_frequency_cm1": strongest["frequency_cm1"]}

    destination.mkdir(parents=True, exist_ok=False)
    for name, target in [("output.log", "p-nitroaniline.log"), ("result.fchk", "p-nitroaniline.fchk"),
                         ("input.gjf", "p-nitroaniline.gjf")]:
        shutil.copyfile(source / name, destination / target)
    for kind, result in spectra.items():
        for suffix, contents in [("spectrum.csv", spectrum_csv(result)), ("modes.csv", spectrum_csv(result, peaks=True)),
                                 ("spectrum.svg", render_svg(spectrum_plot(result)))]:
            (destination / f"{kind}-{suffix}").write_text(contents, encoding="utf-8", newline="\n")
    (destination / "manifest.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    print(json.dumps(freeze_pna(args.source, args.destination)))


if __name__ == "__main__":
    main()
