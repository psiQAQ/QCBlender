"""Frozen-frontier-orbital reactivity descriptors with explicit applicability.

These are orbital-energy/composition approximations, not delta-SCF ionization
energies, relaxed electron affinities, or finite-difference charge Fukui values.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re

import numpy as np

from .association import require_static_geometry
from .data import Dataset
from .result_tables import make_result_set

APPROXIMATION = "Frozen canonical frontier orbitals; no orbital relaxation or N+/-1 calculations"
NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[EeDd][-+]?\d+)?"


def _source(path):
    path = Path(path)
    if path.stat().st_size > 64 * 1024**2:
        raise MemoryError("Reactivity evidence exceeds 64 MiB")
    raw = path.read_bytes()
    return raw.decode("utf-8"), dict(filename=path.name, sha256=hashlib.sha256(raw).hexdigest())


def _fchk_array(lines, label):
    index = next((i for i, line in enumerate(lines) if re.match(r"^" + re.escape(label) + r"\s+R\s+N=", line)), None)
    if index is None:
        raise ValueError("FCHK lacks " + label)
    count = int(re.search(r"N=\s*(\d+)", lines[index])[1])
    values = []
    for line in lines[index + 1:]:
        if len(values) >= count:
            break
        values.extend(float(v.replace("D", "E")) for v in line.split())
    if len(values) != count or not np.isfinite(values).all():
        raise ValueError("Incomplete/nonfinite FCHK " + label)
    return values, index + 1


def canonical_fchk_evidence(path, log_path=None):
    """Check native SCF provenance plus a matching Gaussian eigenvalue listing.

    FCHK alone yields ``candidate``. Verification requires its normal-terminated
    companion log, a single-point restricted SCF route with no orbital-replacement
    request, and all serialized orbital energies matching the log at its printed
    precision. This establishes source-declared canonical SCF identity; it is not
    an independent diagonalization of the Fock operator.
    """
    text, source = _source(path)
    lines = text.splitlines()
    result = dict(status="candidate", source=source, reasons=[],
                  scope="Native default canonical SCF provenance; not independent Fock diagonalization",
                  evidence=[dict(**source, line_start=1, line_end=min(12, len(lines)), raw="\n".join(lines[:12]))])
    if len(lines) < 2:
        result["reasons"].append("FCHK header is incomplete")
        return result
    header = lines[1].split()
    route_index = next((i for i, line in enumerate(lines) if re.match(r"^Route\s+C\s+N=", line)), None)
    route_lines = []
    if route_index is not None:
        for line in lines[route_index + 1:]:
            if re.match(r"^.{40}\s+[IRC]\s", line):
                break
            route_lines.append(line.strip())
    route = " ".join(route_lines)
    result.update(route=route, method=header[1] if len(header) > 1 else None)
    for label, key in [("Number of electrons", "electron_count"), ("Number of alpha electrons", "alpha_electrons"),
                       ("Number of beta electrons", "beta_electrons")]:
        match = re.search(r"(?m)^" + label + r"\s+I\s+(\d+)\s*$", text)
        if match:
            result[key] = int(match[1])
        else:
            result["reasons"].append("FCHK lacks explicit " + label)
    if not header or header[0] != "SP":
        result["reasons"].append("Initial qualification requires a native single-point FCHK")
    if len(header) < 2 or not header[1].startswith("R") or header[1].startswith("RO"):
        result["reasons"].append("Native method is not restricted closed-shell SCF")
    if not route or re.search(r"\b(?:guess|pop|density|nbo|nto|natural|local|save|alter|read)\b", route, re.I):
        result["reasons"].append("Missing native route or an unsupported orbital-source/replacement request")
    if not any(re.match(r"^Total SCF Density\s+R\s+N=", line) for line in lines):
        result["reasons"].append("FCHK has no explicit SCF density field")
    try:
        energies, line = _fchk_array(lines, "Alpha Orbital Energies")
        coefficients, coefficient_line = _fchk_array(lines, "Alpha MO coefficients")
        if len(coefficients) % len(energies):
            raise ValueError("FCHK orbital coefficients do not match the energy count")
        matrix = np.asarray(coefficients, dtype="<f8").reshape(len(energies), -1).T.copy()
        result.update(orbital_energies_hartree=energies, energy_line=line, coefficient_line=coefficient_line,
                      coefficient_shape=list(matrix.shape), coefficients_sha256=hashlib.sha256(matrix.tobytes()).hexdigest())
    except ValueError as error:
        result["reasons"].append(str(error))
        return result
    if log_path is None:
        result["reasons"].append("Matching native Gaussian log is required to verify canonical SCF provenance")
        return result
    log, log_source = _source(log_path)
    result["companion_source"] = log_source
    listing, previous = [], None
    listing_lines = []
    for index, line in enumerate(log.splitlines(), 1):
        match = re.search(r"Alpha\s+(occ\.|virt\.) eigenvalues --\s*(.*)", line)
        if not match:
            continue
        if match[1] == "occ." and previous == "virt.":
            listing, listing_lines = [], []
        listing.extend(float(v) for v in match[2].split())
        listing_lines.append(index)
        previous = match[1]
    done = re.findall(r"SCF Done:\s*E\(([^)]+)\)\s*=\s*(" + NUMBER + ")", log)
    if len(done) != 1 or done[0][0].casefold() != str(result["method"]).casefold():
        result["reasons"].append("Companion log must contain one SCF result with the same method")
    if lines[0].strip() not in log or "Normal termination of Gaussian" not in log:
        result["reasons"].append("Companion log lacks matching title or normal termination")
    if "Population analysis using the SCF Density" not in log:
        result["reasons"].append("Companion eigenvalues do not have an explicit SCF-density context")
    if len(listing) != len(energies) or not np.allclose(listing, energies, atol=5.1e-6, rtol=0):
        result["reasons"].append("Companion SCF eigenvalues differ from serialized FCHK orbitals")
    result["evidence"].append(dict(**log_source, line_numbers=listing_lines,
                                   raw="\n".join(log.splitlines()[i - 1] for i in listing_lines)))
    if not result["reasons"]:
        result["status"] = "verified"
        result["basis"] = header[2] if len(header) > 2 else None
    return result


def composition_run_evidence(path):
    """Read the generator's immutable Multiwfn run receipt as identity evidence."""
    text, source = _source(path)
    record = json.loads(text)
    if not isinstance(record, dict) or record.get("returncode") != 0 or record.get("timed_out"):
        raise ValueError("Composition receipt is not a successful analysis run")
    input_sha = record.get("input_sha256")
    outputs = record.get("outputs")
    if not isinstance(input_sha, str) or not re.fullmatch(r"[0-9a-f]{64}", input_sha) or not isinstance(outputs, dict):
        raise ValueError("Composition receipt lacks input/output SHA-256 identities")
    hashes = []
    for name, item in outputs.items():
        if isinstance(item, dict) and re.fullmatch(r"[0-9a-f]{64}", str(item.get("sha256", ""))):
            hashes.append(item["sha256"])
    return dict(source=source, input_sha256=input_sha, output_sha256=hashes,
                commands=record.get("commands", []), raw=text)


def assess_fmo(data, *, canonical_evidence=None, degeneracy_tolerance_hartree=1e-5):
    """Return applicability and concrete unavailable reasons without computing scalars."""
    reasons = []
    if not np.isfinite(degeneracy_tolerance_hartree) or degeneracy_tolerance_hartree <= 0:
        raise ValueError("Frontier degeneracy tolerance must be finite and positive")
    try:
        require_static_geometry(data)
    except ValueError as error:
        reasons.append(str(error))
    evidence = canonical_evidence if canonical_evidence is not None else data.metadata.get("canonical_orbitals", {})
    if not isinstance(evidence, dict) or evidence.get("status") != "verified":
        reasons.append("Canonical SCF source provenance is not verified")
    elif evidence.get("source", {}).get("sha256") != data.metadata.get("source", {}).get("sha256"):
        reasons.append("Canonical evidence belongs to a different wavefunction source")
    orbitals = data.metadata.get("orbitals", {})
    occ = np.asarray(data.arrays.get("mo_occs", []), dtype=float)
    energies = np.asarray(data.arrays.get("mo_energies", []), dtype=float)
    if orbitals.get("kind") != "restricted" or abs(data.metadata.get("spin_polarization", 0)) > 1e-8:
        reasons.append("Only closed-shell restricted orbitals are applicable")
    if "mo_occs_aminusb" in data.arrays and np.any(np.abs(data.arrays["mo_occs_aminusb"]) > 1e-8):
        reasons.append("Open-shell spin occupations are not applicable")
    if occ.ndim != 1 or energies.shape != occ.shape or len(occ) < 2 or not np.isfinite(occ).all() or not np.isfinite(energies).all():
        reasons.append("Finite complete orbital energy/occupation arrays are required")
        return dict(status="unavailable", reasons=reasons)
    if not np.all(np.isclose(occ, 0, atol=1e-8, rtol=0) | np.isclose(occ, 2, atol=1e-8, rtol=0)):
        reasons.append("Fractional or singly occupied orbitals are not applicable")
    if data.metadata.get("electron_count") is None or abs(float(occ.sum()) - data.metadata["electron_count"]) > 1e-8:
        reasons.append("Orbital occupations do not close to the declared electron count")
    if isinstance(evidence, dict) and (evidence.get("electron_count") != data.metadata.get("electron_count") or
            evidence.get("alpha_electrons") != evidence.get("beta_electrons")):
        reasons.append("Canonical evidence does not establish the same closed-shell electron count")
    nocc = int(np.count_nonzero(occ > 1))
    if nocc == 0 or nocc == len(occ) or not np.allclose(occ[:nocc], 2, atol=1e-8, rtol=0) or not np.allclose(occ[nocc:], 0, atol=1e-8, rtol=0):
        reasons.append("A contiguous occupied 2 / virtual 0 canonical frontier is required")
        return dict(status="unavailable", reasons=reasons)
    if np.any(np.diff(energies) < -1e-10):
        reasons.append("Canonical orbital energies are not in ascending source order")
    if isinstance(evidence, dict) and evidence.get("orbital_energies_hartree") is not None:
        original = np.asarray(evidence["orbital_energies_hartree"], dtype=float)
        if original.shape != energies.shape or not np.allclose(original, energies, atol=1e-10, rtol=0):
            reasons.append("Current orbital energies differ from canonical source evidence")
    if isinstance(evidence, dict) and evidence.get("coefficients_sha256"):
        coefficients = np.asarray(data.arrays.get("mo_coeffs", []), dtype="<f8")
        if list(coefficients.shape) != evidence["coefficient_shape"] or hashlib.sha256(coefficients.tobytes()).hexdigest() != evidence["coefficients_sha256"]:
            reasons.append("Current orbital coefficients differ from canonical source evidence")
    if (nocc > 1 and abs(energies[nocc - 1] - energies[nocc - 2]) <= degeneracy_tolerance_hartree or
            nocc + 1 < len(occ) and abs(energies[nocc + 1] - energies[nocc]) <= degeneracy_tolerance_hartree):
        reasons.append("Degenerate frontier subspace requires an explicit ensemble treatment; no arbitrary orbital is selected")
    if energies[nocc] - energies[nocc - 1] <= degeneracy_tolerance_hartree:
        reasons.append("HOMO-LUMO gap is nonpositive or degenerate at the declared tolerance")
    return dict(status="unavailable" if reasons else "available", reasons=reasons,
                homo=dict(spin="restricted", source_number=nocc, energy_hartree=float(energies[nocc - 1])),
                lumo=dict(spin="restricted", source_number=nocc + 1, energy_hartree=float(energies[nocc])),
                degeneracy_tolerance_hartree=degeneracy_tolerance_hartree,
                canonical_evidence=deepcopy(evidence))


def _local_rows(data, tables, assessment, receipt):
    if not receipt:
        raise ValueError("Local descriptors require a Multiwfn input/output identity receipt")
    if receipt.get("input_sha256") != data.metadata["source"]["sha256"]:
        raise ValueError("Composition receipt belongs to a different wavefunction")
    n = len(data.arrays["atomic_numbers"])
    frontiers, diagnostics, evidence = {}, {}, []
    for label in ("homo", "lumo"):
        number = assessment[label]["source_number"]
        candidates = []
        for table in tables:
            if table.get("kind") != "orbital_composition" or table.get("method") != "Hirshfeld":
                continue
            reference = table.get("reference", {})
            if reference.get("source_sha256") != data.metadata["source"]["sha256"]:
                continue
            if reference.get("atomic_numbers") != data.arrays["atomic_numbers"].tolist() or not np.allclose(reference.get("positions_angstrom", []), data.arrays["positions"], atol=1e-8, rtol=0):
                raise ValueError("Hirshfeld composition has a different static atom/coordinate identity")
            if table.get("source", {}).get("sha256") not in receipt.get("output_sha256", []):
                raise ValueError("Hirshfeld source is not an output of the same-wavefunction receipt")
            for row in table["rows"]:
                if row.get("orbital") == number and row.get("spin") == "restricted" and "atom" in row:
                    candidates.append(row)
            if candidates:
                diagnostics[label] = deepcopy(table.get("diagnostics", {}))
                evidence.extend(deepcopy(table.get("evidence", [])))
        if len(candidates) != n or {r.get("atom") for r in candidates} != set(range(1, n + 1)):
            raise ValueError("Hirshfeld frontier composition must contain each source atom exactly once")
        values = []
        for row in sorted(candidates, key=lambda r: r["atom"]):
            value = row.get("percent")
            if not isinstance(value, (float, int)) or not np.isfinite(value) or value < 0:
                raise ValueError("Finite nonnegative Hirshfeld percentages are required")
            if abs(row.get("energy", float("inf")) - assessment[label]["energy_hartree"]) > 5.1e-7:
                raise ValueError("Hirshfeld MO energy differs from canonical frontier")
            if row.get("occupation") != (2 if label == "homo" else 0):
                raise ValueError("Hirshfeld MO occupation differs from canonical frontier")
            values.append(float(value) / 100)
        frontiers[label] = values
    rows = []
    for index, (minus, plus) in enumerate(zip(frontiers["homo"], frontiers["lumo"]), 1):
        rows.append(dict(id=f"atom:{index}", atom=index, f_minus=minus, f_plus=plus,
                         f_zero=(minus + plus) / 2, dual=plus - minus,
                         target=dict(atoms=[index - 1], position_angstrom=data.arrays["positions"][index - 1].tolist())))
    return rows, dict(native_composition_diagnostics=diagnostics, f_minus_sum=sum(frontiers["homo"]),
                      f_plus_sum=sum(frontiers["lumo"]), normalization="Native percentages divided by 100; no importer renormalization"), evidence


def fmo_analysis(data, *, canonical_evidence=None, composition_sets=None, composition_receipt=None,
                 degeneracy_tolerance_hartree=1e-5):
    """Return an independent Dataset with global and, when eligible, local tables.

    Missing/invalid local provenance is an explicit local-unavailable diagnostic;
    it does not suppress an otherwise valid global table. Global inapplicability
    raises ValueError with the reasons returned by assess_fmo.
    """
    assessment = assess_fmo(data, canonical_evidence=canonical_evidence,
                            degeneracy_tolerance_hartree=degeneracy_tolerance_hartree)
    if assessment["status"] != "available":
        raise ValueError("FMO unavailable: " + "; ".join(assessment["reasons"]))
    eh, el = assessment["homo"]["energy_hartree"], assessment["lumo"]["energy_hartree"]
    ionization, affinity = -eh, -el
    mu = -(ionization + affinity) / 2
    eta = ionization - affinity
    values = [("I", ionization, "hartree", "-epsilon_H"), ("A", affinity, "hartree", "-epsilon_L"),
              ("mu", mu, "hartree", "-(I+A)/2"), ("chi", -mu, "hartree", "-mu"),
              ("eta", eta, "hartree", "I-A"), ("S", 1 / eta, "hartree^-1", "1/eta"),
              ("omega", mu * mu / (2 * eta), "hartree", "mu^2/(2*eta)")]
    source = dict(data.metadata["source"], derivation="qcblender.reactivity 1")
    reference = dict(source_sha256=source["sha256"], atomic_numbers=data.arrays["atomic_numbers"].tolist(),
                     positions_angstrom=data.arrays["positions"].tolist(), homo=assessment["homo"], lumo=assessment["lumo"])
    parameters = dict(approximation=APPROXIMATION, hardness_convention="eta=I-A (no factor 1/2)",
                      degeneracy_tolerance_hartree=degeneracy_tolerance_hartree,
                      negative_affinity="Negative orbital affinity is retained; it does not establish an anion bound state")
    evidence = assessment["canonical_evidence"]["evidence"]
    tables = [make_result_set(id="fmo:global:" + source["sha256"][:16], kind="fmo_global", title="Frozen-frontier global reactivity",
        method="Frozen canonical frontier orbital approximation", source=source, reference=reference, evidence=evidence,
        parameters=parameters, diagnostics=dict(NNu="Unavailable: no same-method reference molecule supplied; no reference is guessed"),
        columns=[dict(key=k, label=l, unit=u) for k, l, u in [("metric", "Metric", "identity"),
                 ("value", "Orbital approximation", "see unit column"), ("unit", "Unit", "unit"), ("formula", "Formula", "definition")]],
        rows=[dict(id=k, metric=k, value=v, unit=u, formula=f) for k, v, u, f in values])]
    local = dict(status="unavailable", reasons=["Same-source Hirshfeld HOMO/LUMO composition not supplied"])
    if composition_sets:
        try:
            rows, diagnostics, composition_evidence = _local_rows(data, composition_sets, assessment, composition_receipt)
            tables.append(make_result_set(id="fmo:local:" + source["sha256"][:16], kind="fmo_local", title="Frozen-frontier atom descriptors",
                method="Frozen Hirshfeld canonical frontier orbital approximation", source=source, reference=reference,
                parameters=parameters, diagnostics=diagnostics, evidence=composition_evidence,
                columns=[dict(key=k, label=l, unit=u) for k, l, u in [("atom", "Source atom", "1-based"),
                         ("f_minus", "f- = HOMO composition", "dimensionless"), ("f_plus", "f+ = LUMO composition", "dimensionless"),
                         ("f_zero", "f0", "dimensionless"), ("dual", "Delta f = f+ - f-", "dimensionless")]], rows=rows))
            local = dict(status="available", reasons=[], provenance=deepcopy(composition_receipt))
        except (ValueError, TypeError, KeyError) as error:
            local = dict(status="unavailable", reasons=[str(error)])
    metadata = dict(source=source, coordinate_unit="angstrom", title="Frozen-frontier reactivity",
                    method=data.metadata.get("method"), basis_name=data.metadata.get("basis_name"),
                    electron_count=data.metadata.get("electron_count"),
                    fields=[], charges=[], energies=[], result_sets=tables, diagnostics=[],
                    analysis=dict(kind="FMO", approximation=APPROXIMATION, global_status=assessment, local_status=local))
    result = Dataset(metadata, {key: np.array(data.arrays[key], copy=True) for key in ("atomic_numbers", "positions")})
    result.validate()
    return result
