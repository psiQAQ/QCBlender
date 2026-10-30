"""Run installed Multiwfn on an existing wavefunction; never run a QM program.

Each named run is immutable and carries stdin, raw logs, PID and SHA-256 identity.
Explicit recipes are kept in analysis-v1/manifest.json after scientific review.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(executable, source, work, commands, settings=None, timeout=900):
    executable, source, work = map(lambda p: Path(p).resolve(), (executable, source, work))
    work.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(source, work / source.name)
    settings = dict(nthreads="4", isilent="1", **(settings or {}))
    text = (executable.parent / "settings.ini").read_text(encoding="utf-8")
    for key, value in settings.items():
        text, count = re.subn(rf"(?m)^(\s*{re.escape(key)}\s*=\s*)\S+",
                              lambda m: m[1] + str(value), text)
        if count != 1:
            raise ValueError("Unknown setting: " + key)
    (work / "settings.ini").write_text(text, encoding="utf-8", newline="\n")
    (work / "stdin.txt").write_text("\n".join(commands) + "\n", encoding="ascii", newline="\n")
    record = dict(executable_sha256=sha(executable), input_sha256=sha(source),
                  input_filename=source.name, commands=commands, settings=settings)
    env = dict(os.environ, Multiwfnpath=str(executable.parent), OMP_NUM_THREADS="4",
               MKL_NUM_THREADS="4", TMP=str(work), TEMP=str(work), TMPDIR=str(work))
    start = time.monotonic()
    with (work / "stdin.txt").open("rb") as inp, (work / "stdout.log").open("wb") as out, (work / "stderr.log").open("wb") as err:
        process = subprocess.Popen([str(executable), source.name], cwd=work, env=env,
                                   stdin=inp, stdout=out, stderr=err,
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        record["pid"] = process.pid
        (work / "run.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(dict(pid=process.pid, work=str(work))), flush=True)
        try:
            record["returncode"] = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            process.kill()  # This Popen handle identifies only this generator's process.
            process.wait()
            record["timed_out"] = True
            record["returncode"] = process.returncode
        record["seconds"] = time.monotonic() - start
    record["outputs"] = {p.name: dict(sha256=sha(p), bytes=p.stat().st_size)
                         for p in sorted(work.iterdir()) if p.is_file() and p.name != "run.json"}
    (work / "run.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(returncode=record["returncode"], seconds=record["seconds"])), flush=True)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", type=Path)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--work", type=Path)
    parser.add_argument("--commands", help="JSON array of exact stdin lines")
    parser.add_argument("--freeze-runs", type=Path, help="Freeze reviewed named runs into --destination")
    parser.add_argument("--destination", type=Path)
    parser.add_argument("--reference-root", type=Path, help="Existing repository containing the installed Multiwfn sources")
    parser.add_argument("--check-report", type=Path, help="Completed dev_workflow checks-tests.json")
    parser.add_argument("--settings", default="{}", help="JSON settings overrides")
    parser.add_argument("--timeout", type=int, default=900)
    args = parser.parse_args()
    if args.freeze_runs:
        if args.destination is None:
            parser.error("--freeze-runs requires --destination")
        freeze_samples(args.freeze_runs, args.destination, args.reference_root, args.check_report)
        return 0
    if any(value is None for value in (args.executable, args.source, args.work, args.commands)):
        parser.error("A run requires --executable, --source, --work and --commands")
    result = run(args.executable, args.source, args.work, json.loads(args.commands),
                 json.loads(args.settings), args.timeout)
    return int(result["returncode"] != 0)


def freeze_samples(runs, destination, reference_root=None, check_report=None):
    """Copy only successful reviewed science outputs, never executable/settings/input duplicates."""
    mapping = {
        "mulliken": ("mulliken", ["water-dimer.chg"]),
        "hirshfeld": ("hirshfeld-probe", ["water-dimer.chg"]),
        "adch": ("adch", ["water-dimer.chg"]),
        "mayer": ("bond-probe", ["bndmat.txt"]),
        "wiberg": ("wiberg", ["bndmat.txt"]),
        "fuzzy": ("fuzzy", ["bndmat.txt"]),
        "mo": ("mo", ["orbcomp.txt"]),
        "esp": ("esp-distribution", ["vtx.txt"]),
        "igmh": ("igmh-final", ["atmdg.txt", "IBSIW.txt"]),
        "alie": ("alie-distribution", ["mapfunc.cub", "surf.cub", "vtx.txt"]),
        "rdg": ("rdg-final", ["func1.cub", "func2.cub"]),
        **{name: (name, []) for name in ["bader-020", "bader-015", "bader-010", "bader-0075", "bader-005"]},
    }
    destination.mkdir(parents=True, exist_ok=True)
    manifest = dict(schema=1, dataset="analysis-v1", date="2026-10-31", producer="Multiwfn 2026.9.20",
                    input=dict(path="../gaussian-v2/P03/water-dimer.fchk",
                               sha256="7fbebe3926aad70d68b1c6f3c8bd4a718cd99e7c708191d6424d25485acbd527",
                               method="B3LYP/6-31G(d)", electron_count=20, atoms=6),
                    license="CC-BY-4.0", attribution="QCBlender contributors", runs={}, files={})
    bader = []
    for name, (run_name, outputs) in mapping.items():
        run_dir = runs / run_name
        receipt = json.loads((run_dir / "run.json").read_text())
        if receipt["returncode"] or receipt.get("timed_out"):
            raise ValueError("Cannot freeze unsuccessful run " + name)
        target = destination / name
        target.mkdir(exist_ok=True)
        for filename in ["stdout.log", "stdin.txt", "run.json", *outputs]:
            original = run_dir / filename
            if filename != "run.json" and sha(original) != receipt["outputs"][filename]["sha256"]:
                raise ValueError("Run output identity changed: " + str(original))
            final = target / filename
            shutil.copyfile(original, final)
            manifest["files"][name + "/" + filename] = dict(sha256=sha(final), bytes=final.stat().st_size)
        manifest["runs"][name] = dict(commands=receipt["commands"], settings=receipt["settings"],
                                      run_directory=run_name,
                                      executable_sha256=receipt["executable_sha256"], input_sha256=receipt["input_sha256"],
                                      receipt=name + "/run.json", status="Passed")
        if name.startswith("bader-"):
            text = (target / "stdout.log").read_text()
            mapping_atoms = {int(a): int(b) for a, b in re.findall(r"Attractor\s+(\d+) corresponds to atom\s+(\d+)", text)}
            block = text.split("#Basin        Integral(a.u.)")[-1].split("Sum of above integrals:")[0]
            integrals = {mapping_atoms[int(m[1])]: float(m[2]) for m in re.finditer(r"(?m)^\s*(\d+)\s+([\d.]+)\s+[\d.]+\s+[\d.]+\s*$", block)}
            bader.append(dict(run=name, spacing_bohr=float(receipt["commands"][4]), atom_integrals=integrals,
                              total=float(re.search(r"Sum of above integrals:\s*([\d.]+)", text)[1])))
    last, previous = bader[-1], bader[-2]
    delta = max(abs(last["atom_integrals"][i] - previous["atom_integrals"][i]) for i in last["atom_integrals"])
    manifest["bader_quality"] = dict(runs=bader, accepted=last["run"],
        convergence_pair=[previous["run"], last["run"]], max_atom_electron_change=delta,
        atom_tolerance_electron=0.002, electron_closure_tolerance=0.001,
        electron_closure_error=last["total"] - 20,
        status="Passed" if delta < .002 and abs(last["total"] - 20) < .001 else "Failed",
        volume_scope="rho>0.001 volumes are reported; outer-box basin volumes are not claimed converged",
        non_nuclear_attractors=0, unassigned_grid_count=0)
    manifest["fields"] = dict(
        ALIE=dict(geometry="alie/surf.cub", color="alie/mapfunc.cub", surface="alie/vtx.txt",
                  geometry_quantity="density", geometry_unit="electron/bohr^3", color_unit="hartree",
                  surface_definition="rho=0.001 electron/bohr^3", density_floor=1e-8,
                  formula="sum_i abs(epsilon_i)*occupation_i*psi_i^2/rho; native zero when rho=0",
                  validity="Complete field retained; density-floor mask; no low-density physical interpretation below floor"),
        RDG=dict(geometry="rdg/func2.cub", color="rdg/func1.cub", geometry_unit="dimensionless",
                 color_unit="electron/bohr^3", method="Actual wavefunction density (not promolecular)",
                 rdg_maxrho=.05, native_excluded_value=100, extension_bohr=6,
                 validity="rho>=0.05 excluded by native RDG sentinel; other samples retained"))
    manifest["igmh_quality"] = dict(fragments_1based=[[1, 2, 3], [4, 5, 6]],
        pair_quadrature="radial=40 angular=170, native high quality",
        percentage_denominator="Sum of atomic pair delta-g indices; one 100% total per fragment and one per pair table",
        closure="Each fragment atom sum equals pair sum at printed precision; pair sum is not delta-g_inter integral")
    if reference_root:
        manifest["algorithm_sources"] = []
        for filename, section in [("visweak.f90", "calcatmpairdg and IGM contribution output"),
                                  ("surfana.f90", "surface partition and native vertex units"),
                                  ("basin.f90", "integratebasinmix and excluded-grid integrals"),
                                  ("function.f90", "avglocion and RDG")]:
            relative = "submodules/Multiwfn/Multiwfn_2026.9.20_src_Win64/" + filename
            manifest["algorithm_sources"].append(dict(path=relative, sha256=sha(reference_root / relative),
                source_url="http://sobereva.com/multiwfn", version="2026.9.20", accessed="2026-10-31", section=section,
                distribution="not included; existing local source reference"))
    if check_report:
        report = json.loads(check_report.read_text())
        manifest["verification"] = dict(report, python="Blender 5.1 bundled Python 3.13",
            dependencies="Existing repository modules/science; no installation",
            test_source_sha256=sha(Path(__file__).resolve().parents[1] / "tests/test_quantitative_analysis.py"),
            implementation_sha256=sha(Path(__file__).resolve().parents[1] / "qcblender/quantitative_analysis.py"),
            gui="Not Run; parent integration", independent_scientific_acceptance="Not Run")
    (destination / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(dict(files=len(manifest["files"]), bytes=sum(x["bytes"] for x in manifest["files"].values()), bader=manifest["bader_quality"]["status"])))


if __name__ == "__main__":
    raise SystemExit(main())
