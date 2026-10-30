"""Import precomputed quantitative analyses without solving or renormalizing them.

Native readers target Multiwfn 2026.9.20 output. Scientific identity is explicitly
assigned to a static reference; source atom order is checked before localization.
"""
from __future__ import annotations

import copy
import csv
import hashlib
import json
import math
from pathlib import Path
import re

NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[EeDd][-+]?\d+)?"


def _number(value):
    result = float(value.replace("D", "E").replace("d", "e"))
    if not math.isfinite(result):
        raise ValueError("Nonfinite quantitative result")
    return result


def _read(path):
    path = Path(path)
    if path.stat().st_size > 64 * 1024**2:
        raise MemoryError("Analysis text exceeds 64 MiB")
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("gb18030")
    return text.splitlines(), dict(filename=path.name, sha256=hashlib.sha256(raw).hexdigest(),
                                  format="Multiwfn quantitative output", parser="qcblender.quantitative_analysis 1")


def _reference(reference):
    from .association import require_static_geometry
    require_static_geometry(reference)
    return dict(source_sha256=reference.metadata["source"]["sha256"],
                atomic_numbers=reference.arrays["atomic_numbers"].tolist(),
                positions_angstrom=reference.arrays["positions"].tolist(),
                association="user_assigned_static_reference")


def _target(atom, ref):
    if type(atom) is not int or not 1 <= atom <= len(ref["atomic_numbers"]):
        raise ValueError("Source atom index outside reference")
    return dict(atoms=[atom - 1], position_angstrom=ref["positions_angstrom"][atom - 1])


def _set(kind, title, method, columns, rows, source, ref, lines, parameters, diagnostics=None, suffix=""):
    if not rows:
        raise ValueError("No native records found for " + kind)
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate native record identity")
    return dict(id=f"{kind}:{source['sha256'][:16]}{suffix}", kind=kind, title=title, method=method,
                columns=[dict(key=k, label=label, unit=unit) for k, label, unit in columns],
                rows=rows, source=source, reference=ref,
                evidence=[dict(filename=source["filename"], sha256=source["sha256"],
                               line_start=1, line_end=len(lines), raw="\n".join(lines))],
                parameters=copy.deepcopy(parameters), diagnostics=diagnostics or {})


def _table(lines, header):
    """Read a whitespace numeric table after an exact recognizable native header."""
    start = next((i for i, line in enumerate(lines) if header in line), None)
    if start is None:
        raise ValueError("Missing native header: " + header)
    records = []
    for i in range(start + 1, len(lines)):
        tokens = lines[i].split()
        if not tokens:
            if records:
                break
            continue
        if not re.fullmatch(r"-?\d+", tokens[0]):
            break
        records.append((i + 1, tokens))
    if not records:
        raise ValueError("Empty native table: " + header)
    return records


def parse_multiwfn(path, kind, reference, *, method=None, parameters=None, companion_path=None):
    """Return result_sets for a native log/table bound to ``reference``.

    ``parameters`` declares fragment members (``fragments_1based``), surface
    definition and numerical quality where the standalone output lacks them.
    ``companion_path`` supplies IGMH atmdg.txt when ``path`` is its stdout.log.
    Methods are explicit for standalone charge/bond matrices; they are never
    inferred from a filename. Missing/nonfinite subregion moments stay None.
    """
    parameters = copy.deepcopy(parameters or {})
    lines, source = _read(path)
    ref = _reference(reference)
    text = "\n".join(lines)
    count = re.search(r"Atoms:\s*(\d+),", text)
    if count and int(count[1]) != len(ref["atomic_numbers"]):
        raise ValueError("Multiwfn atom count differs from static reference")
    if kind == "atomic_property":
        if method not in ("Mulliken", "Hirshfeld", "ADCH"):
            raise ValueError("Declare Mulliken, Hirshfeld or ADCH method")
        pattern = (r"Atom\s+(\d+)\((\w+)\s*\)\s+Population:\s*(" + NUMBER + r")\s+Net charge:\s*(" + NUMBER + ")"
                   if method == "Mulliken" else r"Atom\s+(\d+)\((\w+)\s*\):\s*(" + NUMBER + ")")
        records = list(re.finditer(pattern, text))
        if method != "Mulliken":
            marker = text.rfind("Final atomic charges:")
            if marker < 0:
                raise ValueError("Missing final charge table")
            records = list(re.finditer(pattern, text[marker:]))
        rows = []
        from periodictable import elements
        for match in records:
            atom = int(match[1])
            target = _target(atom, ref)
            if match[2] != elements[int(ref["atomic_numbers"][atom - 1])].symbol:
                raise ValueError("Native charge element differs from static reference atom order")
            rows.append(dict(id=f"atom:{atom}", atom=atom, element=match[2],
                             value=_number(match[4] if method == "Mulliken" else match[3]),
                             target=target))
        if len(rows) != len(ref["atomic_numbers"]):
            raise ValueError("Charge table must cover each reference atom exactly once")
        return [_set(kind, method + " atomic charge", method,
                     [("atom", "Source atom", "1-based"), ("element", "Element", "symbol"), ("value", "Charge", "e")],
                     rows, source, ref, lines, parameters,
                     dict(charge_sum=sum(r["value"] for r in rows),
                          native_normalization="Normalize sum of atomic populations" in text))]
    if kind == "bond_order":
        if method not in ("Mayer", "Wiberg-Lowdin", "Fuzzy"):
            raise ValueError("Declare Mayer, Wiberg-Lowdin or Fuzzy method")
        # Multiwfn prints blocked matrices with up to five columns in each block.
        matrix, columns = {}, []
        for line in lines:
            tokens = line.split()
            if tokens and all(re.fullmatch(r"\d+", token) for token in tokens):
                columns = [int(token) for token in tokens]
            elif columns and len(tokens) == len(columns) + 1 and re.fullmatch(r"\d+", tokens[0]):
                for col, value in zip(columns, tokens[1:]):
                    matrix[int(tokens[0]), col] = _number(value)
        n = len(ref["atomic_numbers"])
        if set(matrix) != {(i, j) for i in range(1, n + 1) for j in range(1, n + 1)}:
            raise ValueError("Incomplete native bond matrix")
        rows = []
        for i in range(1, n + 1):
            for j in range(i + 1, n + 1):
                if abs(matrix[i, j] - matrix[j, i]) > 2e-8:
                    raise ValueError("Native bond matrix is asymmetric")
                rows.append(dict(id=f"pair:{i}:{j}", atom1=i, atom2=j, value=matrix[i, j],
                                 target=dict(atoms=[i - 1, j - 1])))
        return [_set(kind, method + " static bond orders", method,
                     [("atom1", "Atom 1", "1-based"), ("atom2", "Atom 2", "1-based"), ("value", "Bond order", "dimensionless")],
                     rows, source, ref, lines, parameters, dict(diagonal="Native valence sums; excluded from atom pairs"))]
    if kind == "orbital_composition":
        rows, sums, orbital = [], {}, None
        spinmap = {"Alpha&Beta": "restricted", "Alpha": "alpha", "Beta": "beta"}
        for line in lines:
            match = re.search(r"Orbital:\s*(\d+)\s+Energy\(a.u.\):\s*(" + NUMBER + r")\s+Occ:\s*(" + NUMBER + r")\s+Type:\s*(\S+)", line)
            if match:
                if match[4] not in spinmap:
                    raise ValueError("Unknown native orbital spin")
                orbital = (int(match[1]), spinmap[match[4]], _number(match[2]), _number(match[3]))
            rawsum = re.search(r"sum of contributions before normalization\s+(" + NUMBER + r")\s*%", line)
            if rawsum and orbital:
                sums[f"{orbital[1]}:{orbital[0]}"] = _number(rawsum[1])
            atom = re.fullmatch(r"\s*Atom\s+(\d+)\(\w+\s*\)\s*:\s*(" + NUMBER + r")\s*%\s*", line)
            if atom and orbital:
                index = int(atom[1]); target = _target(index, ref)
                target["orbital"] = dict(spin=orbital[1], source_number=orbital[0])
                rows.append(dict(id=f"{orbital[1]}:{orbital[0]}:atom:{index}", atom=index,
                                 orbital=orbital[0], spin=orbital[1], energy=orbital[2], occupation=orbital[3],
                                 percent=_number(atom[2]), target=target))
        for key in sums:
            group = [r for r in rows if f"{r['spin']}:{r['orbital']}" == key]
            if len(group) != len(ref["atomic_numbers"]):
                raise ValueError("Incomplete orbital atom composition")
        columns = [("orbital", "MO number", "1-based"), ("spin", "Spin", "channel"),
                   ("atom", "Source atom", "1-based"), ("energy", "MO energy", "hartree"),
                   ("occupation", "Occupation", "electron"), ("percent", "Native normalized contribution", "%")]
        result = _set(kind, "Hirshfeld MO composition", "Hirshfeld", columns, rows, source, ref, lines,
                      parameters, dict(native_raw_sum_percent=sums, normalization="Native normalized percentages; no importer renormalization"))
        fragments = parameters.get("fragments_1based", [])
        if fragments:
            fragrows = []
            for key in sums:
                group = [r for r in rows if f"{r['spin']}:{r['orbital']}" == key]
                for number, atoms in enumerate(fragments, 1):
                    for atom in atoms:
                        _target(atom, ref)
                    r = group[0]
                    fragrows.append(dict(id=f"{key}:fragment:{number}", fragment=number, orbital=r["orbital"], spin=r["spin"],
                                         percent=sum(x["percent"] for x in group if x["atom"] in atoms),
                                         target=dict(atoms=[a - 1 for a in atoms], orbital=dict(spin=r["spin"], source_number=r["orbital"]))))
            return [result, _set(kind, "Hirshfeld fragment MO composition", "Hirshfeld; sum of native atom percentages",
                                [("orbital", "MO number", "1-based"), ("spin", "Spin", "channel"),
                                 ("fragment", "Fragment", "1-based"), ("percent", "Contribution", "%")],
                                fragrows, source, ref, lines, parameters, suffix=":fragments")]
        return [result]
    if kind == "igmh":
        integrals = []
        for i, line in enumerate(lines, 1):
            match = re.search(r"Integral of (delta-g(?:_inter|_intra)?) over whole space:\s*(" + NUMBER + r")\s*a.u.", line)
            if match:
                integrals.append(dict(id=match[1], component=match[1], value=_number(match[2])))
        result = [_set("igmh_integrals", "IGMH space integrals", "IGMH", [("component", "Component", "identity"),
                       ("value", "Integral", "electron/bohr")], integrals, source, ref, lines, parameters)]
        if companion_path is None:
            raise ValueError("IGMH requires native atmdg.txt companion")
        pairlines, pairsource = _read(companion_path)
        fragment, atoms, pairs = None, [], []
        for line in pairlines:
            head = re.search(r"Atomic delta-g indices of fragment\s*(\d+)", line)
            if head:
                fragment = int(head[1])
            atom = re.search(r"Atom\s+(\d+)\s*:\s*(" + NUMBER + r")\s*\(\s*(" + NUMBER + r")\s*%", line)
            if atom:
                index = int(atom[1])
                atoms.append(dict(id=f"fragment:{fragment}:atom:{index}", fragment=fragment, atom=index,
                                  value=_number(atom[2]), percent=_number(atom[3]), target=_target(index, ref)))
            pair = re.fullmatch(r"\s*(\d+)\s+(\d+)\s*:\s*(" + NUMBER + r")\s*\(\s*(" + NUMBER + r")\s*%\s*\)\s*", line)
            if pair:
                a, b = int(pair[1]), int(pair[2]); _target(a, ref); _target(b, ref)
                pairs.append(dict(id=f"pair:{a}:{b}", atom1=a, atom2=b, value=_number(pair[3]),
                                  percent=_number(pair[4]), target=dict(atoms=[a - 1, b - 1])))
        total = re.search(r"Sum of all atomic pair delta-g indices:\s*(" + NUMBER + ")", "\n".join(pairlines))
        if not total:
            raise ValueError("Missing IGMH pair-integral denominator")
        diagnostics = dict(pair_sum_native=_number(total[1]), pair_sum_printed=sum(r["value"] for r in pairs),
                           percent_denominator="Sum of atomic pair delta-g indices; each fragment atom table sums to 100%; not delta-g_inter integral")
        result.append(_set("igmh_atoms", "IGMH atom contributions", "IGMH", [("fragment", "Fragment", "1-based"),
                           ("atom", "Atom", "1-based"), ("value", "Atomic delta-g index", "electron/bohr"), ("percent", "Contribution", "%")],
                           atoms, pairsource, ref, pairlines, parameters, diagnostics))
        result.append(_set("igmh_pairs", "IGMH atom-pair contributions", "IGMH", [("atom1", "Atom 1", "1-based"),
                           ("atom2", "Atom 2", "1-based"), ("value", "Pair delta-g index", "electron/bohr"), ("percent", "Contribution", "%")],
                           pairs, pairsource, ref, pairlines, parameters, diagnostics))
        return result
    if kind == "bader":
        correspondence = {int(a): int(b) for a, b in re.findall(r"Attractor\s+(\d+) corresponds to atom\s+(\d+)", text)}
        nna = {int(a) for a in re.findall(r"(?m)^\s*(\d+)\s*\(NNA\)\s*Charge:", text)}
        records = _table(lines, "#Basin        Integral(a.u.)")
        rows = []
        for line, tokens in records:
            basin = int(tokens[0])
            atom = correspondence.get(basin)
            if not atom and basin > 0 and basin not in nna:
                raise ValueError("Bader basin lacks a native nuclear or NNA assignment")
            role = "nuclear" if atom else "unassigned" if basin <= 0 else "non_nuclear_attractor"
            r = dict(id=f"basin:{basin}", basin=basin, atom=atom, basin_type=role,
                     electrons=_number(tokens[1]), volume=_number(tokens[2]), vdW_volume=_number(tokens[3]) if len(tokens) > 3 else None)
            if r["vdW_volume"] is None:
                r["missing_reasons"] = dict(vdW_volume="Native output has no density-threshold volume")
            if atom:
                r["target"] = _target(atom, ref)
            else:
                r.setdefault("missing_reasons", {})["atom"] = "No nuclear atom assigned in native output"
            rows.append(r)
        basin_sum = sum(r["electrons"] for r in rows)
        excluded = {}
        for label, basin, role in [("unassigned grids", 0, "unassigned"),
                                   ("the grids travelled to box boundary", -1, "escaped_box")]:
            match = re.search(r"Integral of " + label + r":\s*(" + NUMBER + ")", text)
            if match:
                value = _number(match[1]); excluded[role] = value
                rows.append(dict(id=f"basin:{basin}", basin=basin, atom=None, basin_type=role,
                                 electrons=value, volume=None, vdW_volume=None,
                                 missing_reasons=dict(atom="Native record is not a nuclear basin", volume="Not printed by native integrator",
                                                      vdW_volume="Not printed by native integrator")))
        total = re.search(r"Sum of above integrals:\s*(" + NUMBER + ")", text)
        expected = re.search(r"Total/Alpha/Beta electrons:\s*(" + NUMBER + ")", text)
        if not total or not expected:
            raise ValueError("Bader import requires unnormalized integral closure and source electron count")
        if abs(basin_sum - _number(total[1])) > max(1e-7, len(records) * 1e-9):
            raise ValueError("Bader table does not close to the printed basin sum")
        if reference.metadata.get("electron_count") is not None and abs(reference.metadata["electron_count"] - _number(expected[1])) > 1e-6:
            raise ValueError("Bader source electron count differs from static reference")
        diagnostics = dict(electron_integral=_number(total[1]), expected_electrons=_number(expected[1]),
                           closure_error=_number(total[1]) - _number(expected[1]),
                           native_normalized_charges_ignored=True,
                           excluded_integrals=excluded,
                           accounted_integral=basin_sum + sum(excluded.values()),
                           unassigned_grid_count=[int(x) for x in re.findall(r"number of unassigned grids:\s*(\d+)", text)],
                           convergence=parameters.get("convergence", "Not supplied; no convergence claim"))
        return [_set(kind, "Bader basin electron integrals", "QTAIM; Multiwfn mixed-grid external integration",
                     [("basin", "Source basin", "index"), ("atom", "Source atom", "1-based"),
                      ("basin_type", "Basin type", "identity"), ("electrons", "Unnormalized electron integral", "electron"),
                      ("volume", "Basin box volume", "bohr^3"), ("vdW_volume", "Volume rho>0.001", "bohr^3")],
                     rows, source, ref, lines, parameters, diagnostics)]
    if kind in ("esp_summary", "surface_regions"):
        return _surface(lines, source, ref, parameters, kind)
    if kind == "surface_distribution":
        from .external_results import esp_area
        quantity, unit = parameters.get("quantity"), parameters.get("value_unit")
        if quantity not in ("ESP", "ALIE") or unit not in ("a.u.", "eV", "kcal/mol") or not parameters.get("surface_definition"):
            raise ValueError("Surface distribution needs ESP/ALIE, explicit value_unit and surface_definition")
        records = esp_area(path)
        rows = [dict(id=f"bin:{i}", begin=r["begin"], end=r["end"], center=r["center"], area=r["area"], percent=r["percentage"])
                for i, r in enumerate(records, 1)]
        return [_set(kind, quantity + " area distribution", "Multiwfn surface triangle area histogram",
                     [("begin", "Interval begin", unit), ("end", "Interval end", unit), ("center", "Interval center", unit),
                      ("area", "Area", "angstrom^2"), ("percent", "Whole-surface area fraction", "%")],
                     rows, source, ref, lines, parameters,
                     dict(area_sum=sum(r["area"] for r in rows), percentage_sum=sum(r["percent"] for r in rows),
                          denominator="Whole molecular surface, even when a fragment or restricted value range is requested"))]
    raise ValueError("Unsupported quantitative analysis kind: " + kind)


def _surface(lines, source, ref, parameters, kind):
    if not parameters.get("surface_definition"):
        raise ValueError("Declare surface definition and threshold")
    # Read only the first (whole molecule) block; fragment block is separate.
    start = next((i for i, x in enumerate(lines) if "Properties on the surface of this fragment:" in x), len(lines))
    whole = lines[:start]
    if kind == "esp_summary":
        rows = []
        for line in whole:
            if " (" not in line or ":" not in line:
                continue
            name = line.split(":", 1)[0].strip()
            if name not in {"Overall surface area", "Positive surface area", "Negative surface area", "Overall average value",
                            "Positive average value", "Negative average value", "Overall variance (sigma^2_tot)",
                            "Positive variance", "Negative variance", "Internal charge separation (Pi)", "Molecular polarity index (MPI)",
                            "Product of sigma^2_tot and nu"}:
                continue
            if name.endswith("area"):
                match = re.search(r"\(\s*(" + NUMBER + r")\s*Angstrom\^2", line); unit = "angstrom^2"
            else:
                match = re.search(r"\(\s*(" + NUMBER + r")\s*\(?kcal/mol", line)
                unit = "(kcal/mol)^2" if "variance" in name.lower() or "sigma" in name else "kcal/mol"
            if match:
                rows.append(dict(id=name, metric=name, value=_number(match[1]), unit=unit))
        for line in whole:
            for label, pattern, unit in [
                ("Volume", r"^\s*Volume:.*\(\s*(" + NUMBER + r")\s*Angstrom\^3", "angstrom^3"),
                ("Estimated density (M/V)", r"^\s*Estimated density.*:\s*(" + NUMBER + r")\s*g/cm\^3", "g/cm^3"),
                ("Minimal value", r"^\s*Minimal value:\s*(" + NUMBER + r")\s*kcal/mol", "kcal/mol"),
                ("Maximal value", r"Maximal value:\s*(" + NUMBER + r")\s*kcal/mol", "kcal/mol"),
                *[(name, r"^\s*" + re.escape(name) + r":\s*(" + NUMBER + ")", "dimensionless")
                  for name in ["Balance of charges (nu)", "Overall skewness", "Positive skewness", "Negative skewness"]],
                *[(name + suffix, r"^\s*" + re.escape(name) + r".*:\s*(" + NUMBER + r")\s*Angstrom\^2" if not suffix else
                   r"^\s*" + re.escape(name) + r".*:\s*" + NUMBER + r"\s*Angstrom\^2\s*\(\s*(" + NUMBER + r")\s*%",
                   "angstrom^2" if not suffix else "%")
                  for name in ["Nonpolar surface area", "Polar surface area"] for suffix in ["", " fraction"]],
            ]:
                match = re.search(pattern, line)
                if match:
                    rows.append(dict(id=label, metric=label, value=_number(match[1]), unit=unit))
        return [_set(kind, "ESP whole-surface metrics", "Multiwfn quantitative surface analysis",
                     [("metric", "Metric", "identity"), ("value", "Native value", "see unit column"), ("unit", "Unit", "unit")],
                     rows, source, ref, lines, parameters)]
    area = _table(lines, "All/Positive/Negative area (Ang^2)  Minimal value")
    moments = dict((int(t[0]), t[1:]) for _, t in _table(lines, "All/Positive/Negative average       All/Positive/Negative variance"))
    rows = []
    for line, tokens in area:
        atom = int(tokens[0]); values = tokens[1:] + moments[atom]
        keys = ["area", "positive_area", "negative_area", "minimum", "maximum", "average", "positive_average", "negative_average", "variance", "positive_variance", "negative_variance"]
        if len(values) != len(keys):
            raise ValueError("Unexpected native surface region columns")
        row = dict(id=f"atom:{atom}", atom=atom, target=_target(atom, ref))
        for key, value in zip(keys, values):
            if value.lower() == "nan":
                row[key] = None
                row.setdefault("missing_reasons", {})[key] = "Native moment undefined on zero-area sign subregion"
            else:
                row[key] = _number(value)
        rows.append(row)
    denominator = sum(r["area"] for r in rows)
    for r in rows:
        r["percent"] = 100 * r["area"] / denominator
    columns = [("atom", "Source atom", "1-based"), ("percent", "Whole-surface area fraction", "%")]
    columns.extend((key, key.replace("_", " ").title(), "angstrom^2" if "area" in key else "(kcal/mol)^2" if "variance" in key else "kcal/mol") for key in keys)
    result = _set(kind, "ESP atom surface regions", "Multiwfn Voronoi-like surface partition", columns,
                  rows, source, ref, lines, parameters, dict(area_denominator_angstrom2=denominator,
                  partition="Triangle centroid nearest atom; imolsurparmode=1, unless explicitly overridden by supplied settings"))
    if start < len(lines):
        fragments = parameters.get("fragments_1based")
        if not fragments or len(fragments) != 1:
            raise ValueError("Native fragment surface output requires its one explicit fragment membership")
        fragment = fragments[0]
        for atom in fragment:
            _target(atom, ref)
        # Sum area and area-weighted mean from the original atom partition.
        selected = [r for r in rows if r["atom"] in fragment]
        area_sum = sum(r["area"] for r in selected)
        fragment_rows = [dict(id="fragment:1", fragment=1, area=area_sum, percent=area_sum / denominator * 100,
                              average=sum(r["area"] * r["average"] for r in selected) / area_sum,
                              target=dict(atoms=[a - 1 for a in fragment]))]
        return [result, _set(kind, "ESP fragment surface region", "Multiwfn atom partition; aggregate",
                            [("fragment", "Fragment", "1-based"), ("area", "Area", "angstrom^2"),
                             ("percent", "Whole-surface area fraction", "%"), ("average", "Area-weighted average ESP", "kcal/mol")],
                            fragment_rows, source, ref, lines, parameters, dict(denominator="Whole molecular surface area"), suffix=":fragment")]
    return [result]


def import_quantitative(reference, path, kind, **kwargs):
    """Create an independent analysis Dataset; parent handles UI/source assets."""
    from .analysis_data import analysis_dataset
    sets = parse_multiwfn(path, kind, reference, **kwargs)
    paths = [path] + ([kwargs["companion_path"]] if kwargs.get("companion_path") else [])
    result = analysis_dataset(reference, kind, paths, {})
    result.metadata["result_sets"] = sets
    result.metadata["evidence_assets"] = [dict(filename=s["source"]["filename"], sha256=s["source"]["sha256"]) for s in sets]
    result.validate()
    return result


def import_analysis_fields(reference, geometry_path, color_path, kind, *, density_floor=1e-8, rdg_maxrho=0.05):
    """Import ALIE-on-density or RDG/NCI paired native Cubes on one exact grid.

    The complete arrays are retained. ALIE is color (hartree), density is geometry
    (electron/bohr^3). RDG is geometry and sign(lambda2)rho is color. Masks record
    the declared effective domain; no solver or interpolation is performed.
    """
    import numpy as np
    from .association import compare_sources
    from .cube import read_cube
    from .data import Dataset
    _reference(reference)
    if kind not in ("ALIE", "RDG"):
        raise ValueError("Expected ALIE or RDG field pair")
    for value in (density_floor, rdg_maxrho):
        if not math.isfinite(value) or value <= 0:
            raise ValueError("Field domain cutoffs must be finite and positive")
    geometry, color = read_cube(geometry_path), read_cube(color_path)
    compare_sources(reference, geometry)
    compare_sources(geometry, color)
    if len(geometry.metadata["fields"]) != 1 or len(color.metadata["fields"]) != 1:
        raise ValueError("Expected one scalar per native Cube")
    g, c = geometry.metadata["fields"][0], color.metadata["fields"][0]
    if g["shape"] != c["shape"] or not np.allclose(g["origin"], c["origin"], rtol=0, atol=1e-6) or not np.allclose(g["steps"], c["steps"], rtol=0, atol=1e-6):
        raise ValueError("Analysis field grids differ; resampling is not inferred")
    arrays = dict(geometry.arrays)
    arrays["analysis_color"] = color.arrays[c["array"]].copy()
    domain = (arrays[g["array"]] >= density_floor if kind == "ALIE" else
              (np.abs(arrays["analysis_color"]) < rdg_maxrho) & (arrays[g["array"]] < 100))
    arrays[g["valid_mask"]] = arrays[g["valid_mask"]] & domain
    arrays["analysis_color_valid"] = color.arrays[c["valid_mask"]] & domain
    g = dict(g, role="geometry", quantity="density" if kind == "ALIE" else "rdg",
             unit="electron/bohr^3" if kind == "ALIE" else "dimensionless", interpretation="user_assigned")
    c = dict(c, role="color", array="analysis_color", valid_mask="analysis_color_valid",
             quantity="alie" if kind == "ALIE" else "sign_lambda2_rho",
             unit="hartree" if kind == "ALIE" else "electron/bohr^3", interpretation="user_assigned")
    metadata = copy.deepcopy(geometry.metadata)
    metadata.update(title=kind + " external native fields", fields=[g, c],
                    analysis=dict(kind=kind, reference=_reference(reference),
                                  geometry_source=geometry.metadata["source"], color_source=color.metadata["source"],
                                  domain=dict(density_floor=density_floor) if kind == "ALIE" else dict(rdg_maxrho=rdg_maxrho, native_sentinel=100),
                                  complete_arrays_retained=True))
    result = Dataset(metadata, arrays)
    result.validate()
    return result


def parse_surface_samples(path, reference, *, quantity, surface_definition):
    """Read complete Multiwfn vtx.txt values with positions; not area weights."""
    if quantity not in ("ALIE", "ESP") or not surface_definition.strip():
        raise ValueError("Declare ALIE/ESP and the surface definition")
    lines, source = _read(path)
    ref = _reference(reference)
    if not lines or not re.fullmatch(r"\s*\d+\s*", lines[0]):
        raise ValueError("Surface vertex file lacks its native point count")
    rows = []
    for index, line in enumerate(lines[1:], 1):
        if not line.strip():
            continue
        values = [_number(v) for v in line.split()]
        if len(values) != 6:
            raise ValueError("Expected X/Y/Z bohr, mapped a.u., eV, kcal/mol")
        rows.append(dict(id=f"vertex:{index}", vertex=index, value=values[3], value_ev=values[4], value_kcal_mol=values[5],
                         target=dict(position_angstrom=[v * 0.529177210903 for v in values[:3]])))
    if len(rows) != int(lines[0]):
        raise ValueError("Surface point count differs from native declaration")
    return _set("surface_samples", quantity + " complete surface samples", "Multiwfn mapped surface vertices",
                [("vertex", "Vertex", "1-based"), ("value", quantity, "hartree" if quantity == "ALIE" else "a.u."),
                 ("value_ev", quantity, "eV"), ("value_kcal_mol", quantity, "kcal/mol")],
                rows, source, ref, lines, dict(surface_definition=surface_definition),
                dict(sampling="Vertices are not uniform or area weighted; do not treat their histogram as an area distribution"))


def parse_property_table(path, reference, *, method, property_name, unit, target_kind="atoms", atom_index_base=1):
    """Explicit CSV interchange for arbitrary scalar atomic properties/static bonds.

    Headers: atom,value[,missing_reason] or atom1,atom2,value[,missing_reason].
    The declaration supplies the scientific meaning, method and unit. Empty
    values need a reason. This does not reinterpret the data as Dataset charges.
    """
    if any(not isinstance(v, str) or not v.strip() for v in (method, property_name, unit)):
        raise ValueError("Explicit method, property and unit are required")
    if target_kind not in ("atoms", "pairs") or type(atom_index_base) is not int or atom_index_base not in (0, 1):
        raise ValueError("Declare atoms/pairs and 0/1-based source atom indexing")
    lines, source = _read(path)
    source["format"] = "declared-quantitative-csv"
    ref = _reference(reference)
    table = csv.DictReader(lines)
    atomkeys = ["atom"] if target_kind == "atoms" else ["atom1", "atom2"]
    if set(table.fieldnames or []) not in (set([*atomkeys, "value"]), set([*atomkeys, "value", "missing_reason"])):
        raise ValueError("Unexpected quantitative CSV headers")
    rows = []
    for index, item in enumerate(table, 2):
        if None in item or any(item.get(key) is None for key in [*atomkeys, "value"]):
            raise ValueError(f"Unexpected CSV field count on line {index}")
        try:
            atoms = [int(item[key]) + (1 - atom_index_base) for key in atomkeys]
        except (ValueError, TypeError) as error:
            raise ValueError(f"Invalid source atom index on CSV line {index}") from error
        for atom in atoms:
            _target(atom, ref)
        if len(atoms) == 2 and atoms[0] == atoms[1]:
            raise ValueError("Static bond pairs require distinct atoms")
        identity = atoms if target_kind == "atoms" else sorted(atoms)
        row = dict(id=":".join(map(str, identity)), **dict(zip(atomkeys, atoms)),
                   target=dict(atoms=[atom - 1 for atom in atoms]))
        if item["value"].strip():
            row["value"] = _number(item["value"])
        else:
            reason = item.get("missing_reason", "").strip()
            if not reason:
                raise ValueError("Empty CSV value requires missing_reason")
            row.update(value=None, missing_reasons=dict(value=reason))
        rows.append(row)
    return _set("atomic_property" if target_kind == "atoms" else "bond_order", property_name, method,
                [*[(key, key.title(), "1-based") for key in atomkeys], ("value", property_name, unit)],
                rows, source, ref, lines, dict(source_atom_index_base=atom_index_base, declaration="user_supplied"))
