"""Compare tutorial-series-v1 scientific imports with the original local calculations.

Run with the QCBlender scientific Python environment as a module from the checkout.
Pass the private tutorial-rewrite directory and the locally prepared Ru XYZ.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from qcblender.aicd import import_aicd
from qcblender.data import orbital_selection
from qcblender.fmo_candidates import discover_fmo_inputs
from qcblender.irc import import_irc, import_irc_mayer
from qcblender.nbo import parse_nbo
from qcblender.quantitative_analysis import parse_multiwfn
from qcblender.reactivity import canonical_fchk_evidence, composition_run_evidence, fmo_analysis
from qcblender.readers import read_fchk, read_source
from qcblender.surface_projection import DEPTH_TOLERANCE, import_projection
from qcblender.xyz import read_xyz


def equal_arrays(original, public):
    """Compare every scientific array, including atom order, shapes and element types."""
    if original.arrays.keys() != public.arrays.keys():
        raise ValueError("Imported arrays have different names")
    for name, values in original.arrays.items():
        np.testing.assert_array_equal(public.arrays[name], values, strict=True, err_msg=name)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nbo_tables(logs):
    nbo_original, nbo_public = [parse_nbo(log, 1, 0) for log in logs]
    for key in ("orbitals", "interactions"):
        # Redacted log headers can change absolute line numbers, without changing source records.
        rows = [[{k: v for k, v in row.items() if k not in ("raw_line", "source_line")}
                 for row in result[key]] for result in (nbo_original, nbo_public)]
        require(rows[0] and rows[0] == rows[1], f"NBO {key} differs")
    return nbo_public


def frozen_frontier_rows(root, data):
    wave = root / 'canonical/p-nitroaniline-sp.fchk'
    composition = root / 'analysis/frontier-composition'
    paths = dict(wavefunction_path=str(wave), log_path=str(wave.with_suffix('.log')),
                 composition_path=str(composition / 'stdout.log'), receipt_path=str(composition / 'run.json'))
    matched = discover_fmo_inputs(data.metadata, root, paths)['status']
    require(set(matched) == set(paths) and all(s.startswith('Provided:') and 'unmatched' not in s for s in matched.values()),
            f'A02 reference files do not match in the frozen-frontier dialog: {matched}')
    result = fmo_analysis(data, canonical_evidence=canonical_fchk_evidence(wave, wave.with_suffix('.log')),
                          composition_sets=parse_multiwfn(composition / 'stdout.log', 'orbital_composition', data),
                          composition_receipt=composition_run_evidence(composition / 'run.json'))
    local = result.metadata['analysis']['local_status']
    require(local['status'] == 'available', f"Missing local frozen-frontier results: {local['reasons']}")
    return {table['kind']: table['rows'] for table in result.metadata['result_sets']}


def compare_charge_and_bond_tables(roots, molecules):
    results = {}
    for folder, method, kind in [('mulliken', 'Mulliken', 'atomic_property'), ('hirshfeld', 'Hirshfeld', 'atomic_property'),
                                 ('adch', 'ADCH', 'atomic_property'), ('mayer', 'Mayer', 'bond_order'),
                                 ('wiberg', 'Wiberg-Lowdin', 'bond_order'), ('fuzzy', 'Fuzzy', 'bond_order')]:
        charge = kind == 'atomic_property'
        name = 'stdout.log' if charge else 'bndmat.txt'
        rows = [parse_multiwfn(root / 'analysis' / folder / name, kind, data, method=method)[0]['rows']
                for root, data in zip(roots, molecules, strict=True)]
        require(rows[0] == rows[1] and len(rows[0]) == (16 if charge else 120), f'A02 {method} results differ')
        if charge:
            results[method] = {f'N{row["atom"]}': row['value'] for row in rows[1] if row['atom'] in (7, 8)}
        else:
            results[method] = {'C1-C2': next(row['value'] for row in rows[1] if row['target']['atoms'] == [0, 1])}
    return results


def pna(roots):
    roots = [root / "p-nitroaniline" for root in roots]
    frontier = []
    for name in ("p-nitroaniline.fchk", "canonical/p-nitroaniline-sp.fchk"):
        original, public = [read_fchk(root / name) for root in roots]
        equal_arrays(original, public)
        for key in ("method", "basis", "basis_name", "orbitals", "energies", "charge", "spin_polarization"):
            require(original.metadata[key] == public.metadata[key], f"{name}: {key}")
        frontier = [orbital_selection(public, "alpha", label)["source_number"] for label in ("HOMO", "LUMO")]
        require(frontier == [36, 37], f"{name}: frontier source numbers")
    native_rows, public_rows = [frozen_frontier_rows(root, data) for root, data in zip(roots, (original, public), strict=True)]
    require(public_rows == native_rows and len(public_rows['fmo_global']) == 7 and len(public_rows['fmo_local']) == 16,
            'A02 global or atom-specific frozen-frontier results differ')
    dual = {row['atom']: row['dual'] for row in public_rows['fmo_local']}
    np.testing.assert_allclose([dual[7], dual[8]], [-0.22327, 0.20691], rtol=0, atol=1e-10)
    atomic = compare_charge_and_bond_tables(roots, (original, public))
    logs = [root / "p-nitroaniline.log" for root in roots]
    original, public = [read_source(log, job_index=1) for log in logs]
    equal_arrays(original, public)
    mode_ids = public.metadata["modes"]["source_numbers"]
    require(mode_ids == original.metadata["modes"]["source_numbers"] == list(range(1, 43)), "Mode numbers")
    frequencies = public.arrays["mode_frequencies"]
    require(np.all(frequencies > 0), "Expected 42 positive frequencies")
    nbo = nbo_tables(logs)
    totals = {key: len(nbo[key]) for key in ("orbitals", "interactions")}
    return {"atoms": len(public.arrays["atomic_numbers"]), "alpha_HOMO_LUMO": frontier,
            "positive_modes": len(frequencies), "mode30_cm-1": float(frequencies[29]), "NBO": totals,
            "FMO": {"global_metrics": 7, "local_atoms": 16, "N7_dual": dual[7], "N8_dual": dual[8]},
            "A02_charge_and_bond": atomic}


def phenol(roots):
    results = {}
    for orientation in ("hbond", "stacked"):
        case = "phenol-dimer-" + orientation
        original, public = [read_xyz(root / case / "optimized.xyz") for root in roots]
        equal_arrays(original, public)
        positions = public.arrays["positions"]
        numbers = public.arrays["atomic_numbers"]
        require(len(numbers) == 26 and numbers[[0, 7, 13]].tolist() == [8, 1, 8], f"{case}: atom IDs")
        original_wave, public_wave = [read_fchk(root / case / "result.fchk") for root in roots]
        equal_arrays(original_wave, public_wave)
        np.testing.assert_array_equal(public_wave.arrays["atomic_numbers"], numbers)
        # The distributed XYZ records Cartesian coordinates to ten decimal places.
        np.testing.assert_allclose(public_wave.arrays["positions"], positions, rtol=0, atol=5.1e-11)
        oh, contact = positions[0] - positions[7], positions[13] - positions[7]
        distance = np.linalg.norm(contact)
        cosine = np.dot(oh, contact) / (np.linalg.norm(oh) * distance)
        angle = np.degrees(np.arccos(np.clip(cosine, -1, 1)))
        for filename in ("igmh/dg_inter.cub", "igmh/sl2r.cub", "iri/func2.cub", "iri/func1.cub"):
            grids = [read_source(root / (case + "-analysis") / filename) for root in roots]
            equal_arrays(*grids)
            require(grids[0].metadata["fields"] == grids[1].metadata["fields"], f"{case}: {filename} grid")
        results[orientation] = {"H8_O14_angstrom": round(float(distance), 6),
                                "O1_H8_O14_degrees": round(float(angle), 6), "matching_grids": 4}
    nbo = nbo_tables([root / "phenol-dimer-hbond/output.log" for root in roots])
    selected = [row["e2_kcal_mol"] for row in nbo["interactions"] if (row["donor"], row["acceptor"]) == (49, 226)]
    require(selected == [12.39], "H-bond NBO 49 to 226")
    results["hbond"]["NBO_49_to_226_kcal_mol"] = selected[0]
    return results


def da(roots):
    roots = [root / "da-endo-irc" for root in roots]
    paths = [import_irc(root / "steps.csv") for root in roots]
    equal_arrays(*paths)
    bonds = [import_irc_mayer(path, root / "mayer.csv") for path, root in zip(paths, roots, strict=True)]
    equal_arrays(*bonds)
    xyz = paths[1].arrays["irc_positions"]
    energies = paths[1].arrays["irc_energies"]
    require(len(xyz) == 42 and int(np.argmax(energies)) + 1 == 23, "Expected 42 IRC steps and TS23")
    pairs = bonds[1].arrays["mayer_pairs"].tolist()
    # Both axes below follow the two source-number pairs C2–C8 and C3–C11.
    orders = bonds[1].arrays["mayer_orders"][:, [pairs.index([2, 8]), pairs.index([3, 11])]]
    distances = np.linalg.norm(xyz[:, [1, 2]] - xyz[:, [7, 10]], axis=2)
    return {"steps": len(xyz), "Mayer_pairs_per_step": len(pairs),
            "source_pairs": [[2, 8], [3, 11]], "key_steps": {
                str(i + 1): {"energy_Eh": float(energies[i]), "distance_angstrom": distances[i].round(6).tolist(),
                             "Mayer": orders[i].round(6).tolist()} for i in (0, 22, 41)}}


def naphthalene(roots):
    roots = [root / "naphthalene-aicd" for root in roots]
    references = [read_fchk(root / "all/naphthalene.fchk") for root in roots]
    equal_arrays(*references)
    results = {}
    for component, expected in (("all", []), ("pi", [27, 31, 32, 33, 34])):
        datasets = [import_aicd(reference, root / component / "source.json")
                    for root, reference in zip(roots, references, strict=True)]
        equal_arrays(*datasets)
        for dataset in datasets:
            identity = dataset.metadata["analysis"]
            require(identity["component"] == component and identity["orbitals"] == expected,
                    f"AICD {component}: logged calculation or selected orbital numbers differ")
        results[component] = {"samples": identity["sample_count"], "selected_source_orbitals": expected}
    return results


def ru(source, xyz):
    reference = read_xyz(xyz)
    require(reference.metadata["source"]["sha256"] ==
            "5e1db3d93b708c6ce2678692e0f927f05f59ae71a61f08dbed00d8756923bebb", "Ru reference identity")
    data = import_projection(reference, source / "distmap.txt", source / "scan.json", source / "mwfn_log.txt",
                             source / "validity.csv")
    counts = data.metadata["analysis"]["counts"]
    depth = data.arrays["projection_depth"]
    require(counts == {"valid": 1406, "missed": 1095, "unknown": 0} and depth.shape == (61, 41), "Ru grid")
    require(abs(depth[30, 20] + 4.10) <= DEPTH_TOLERANCE, "Ru example point")
    checked = set()
    with (source / "independent-reference.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            i, j = int(row["ix"]), int(row["iy"])
            require(0 <= i < 61 and 0 <= j < 41 and (i, j) not in checked, "Ru grid indices")
            checked.add((i, j))
            require(abs(depth[i, j] - float(row["expected_depth_angstrom"])) <= DEPTH_TOLERANCE
                    and data.arrays["projection_state"][i, j] == int(row["sample_hits"]), f"Ru cell {i},{j}")
    require(len(checked) == depth.size, "Incomplete independent Ru grid")
    return {"grid": list(depth.shape), **counts, "depth_at_30_20_angstrom": float(depth[30, 20])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original", required=True, type=Path, help="Private tutorial-rewrite directory")
    parser.add_argument("--public", type=Path, default=Path("validation/shared/data/public/tutorial-series-v1"))
    parser.add_argument("--ru-reference", required=True, type=Path, help="Local 61-atom reference.xyz")
    parser.add_argument("--report", type=Path, help="Write the scientific comparison with its public manifest identity")
    args = parser.parse_args()
    roots = (args.original, args.public)
    report = {"p-nitroaniline": pna(roots), "phenol-dimers": phenol(roots), "da-endo-irc": da(roots),
              "naphthalene-aicd": naphthalene(roots), "ru-vdw": ru(args.public / "ru-vdw", args.ru_reference)}
    result = {"status": "Passed", "public_manifest_sha256": hashlib.sha256((args.public / 'manifest.json').read_bytes()).hexdigest(),
              "cases": report}
    encoded = json.dumps(result, indent=2, allow_nan=False) + '\n'
    if args.report:
        args.report.write_text(encoded, encoding='utf-8', newline='\n')
    print(encoded, end='')


if __name__ == "__main__":
    main()
