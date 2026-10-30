from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

import numpy as np

from qcblender.data import Dataset, save_dataset, load_dataset
from qcblender.quantitative_analysis import parse_multiwfn
from qcblender.reactivity import (assess_fmo, canonical_fchk_evidence, composition_run_evidence,
                                  fmo_analysis)
from qcblender.readers import read_fchk

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "validation/shared/data/public"


class ReactivityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = PUBLIC / "gaussian-v2/P03/water-dimer.fchk"
        cls.reference = read_fchk(cls.path)
        cls.evidence = canonical_fchk_evidence(cls.path, cls.path.with_suffix(".log"))
        cls.compositions = parse_multiwfn(PUBLIC / "analysis-v1/mo/stdout.log", "orbital_composition", cls.reference)
        cls.receipt = composition_run_evidence(PUBLIC / "analysis-v1/mo/run.json")

    def copied(self):
        return Dataset(deepcopy(self.reference.metadata), {k: v.copy() for k, v in self.reference.arrays.items()})

    def test_real_p03_canonical_source_requires_matching_native_log(self):
        alone = canonical_fchk_evidence(self.path)
        self.assertEqual(alone["status"], "candidate")
        self.assertIn("Matching native Gaussian log", alone["reasons"][-1])
        self.assertEqual(self.evidence["status"], "verified", self.evidence["reasons"])
        self.assertEqual(self.evidence["method"], "RHF")
        self.assertIn("SCF=Tight", self.evidence["route"])
        self.assertEqual(assess_fmo(self.reference, canonical_evidence=self.evidence)["status"], "available")
        self.assertEqual(assess_fmo(self.reference)["status"], "unavailable")

    def test_real_p03_global_formulas_and_negative_affinity_are_preserved(self):
        result = fmo_analysis(self.reference, canonical_evidence=self.evidence)
        values = {r["metric"]: r["value"] for r in result.metadata["result_sets"][0]["rows"]}
        eh, el = self.reference.arrays["mo_energies"][[9, 10]]
        self.assertAlmostEqual(values["I"], -eh)
        self.assertAlmostEqual(values["A"], -el)
        self.assertLess(values["A"], 0)
        self.assertAlmostEqual(values["mu"], (eh + el) / 2)
        self.assertAlmostEqual(values["chi"], -(eh + el) / 2)
        self.assertAlmostEqual(values["eta"], el - eh)
        self.assertAlmostEqual(values["S"], 1 / (el - eh))
        self.assertAlmostEqual(values["omega"], ((eh + el) / 2) ** 2 / (2 * (el - eh)))
        self.assertIn("no same-method reference", result.metadata["result_sets"][0]["diagnostics"]["NNu"])
        self.assertEqual(result.metadata["analysis"]["local_status"]["status"], "unavailable")
        self.assertFalse(result.metadata["charges"])

    def test_real_hirshfeld_local_values_match_native_frontier_percentages(self):
        result = fmo_analysis(self.reference, canonical_evidence=self.evidence,
                              composition_sets=self.compositions, composition_receipt=self.receipt)
        self.assertEqual(result.metadata["analysis"]["local_status"]["status"], "available")
        table = result.metadata["result_sets"][1]
        native = self.compositions[0]["rows"]
        for row in table["rows"]:
            atom = row["atom"]
            homo = next(r for r in native if r["atom"] == atom and r["orbital"] == 10)
            lumo = next(r for r in native if r["atom"] == atom and r["orbital"] == 11)
            self.assertEqual(row["f_minus"], homo["percent"] / 100)
            self.assertEqual(row["f_plus"], lumo["percent"] / 100)
            self.assertEqual(row["dual"], lumo["percent"] / 100 - homo["percent"] / 100)
            self.assertEqual(row["f_zero"], (homo["percent"] / 100 + lumo["percent"] / 100) / 2)
            self.assertEqual(row["target"]["atoms"], [atom - 1])
        self.assertNotEqual(table["diagnostics"]["f_plus_sum"], 1)
        self.assertEqual(table["diagnostics"]["native_composition_diagnostics"]["lumo"]["native_raw_sum_percent"]["restricted:11"], 100.007137)

    def test_missing_or_mismatched_receipt_disables_only_local_values(self):
        for receipt in [None, dict(self.receipt, input_sha256="0" * 64), dict(self.receipt, output_sha256=[])]:
            result = fmo_analysis(self.reference, canonical_evidence=self.evidence,
                                  composition_sets=self.compositions, composition_receipt=receipt)
            self.assertEqual(len(result.metadata["result_sets"]), 1)
            self.assertEqual(result.metadata["analysis"]["local_status"]["status"], "unavailable")
            self.assertTrue(result.metadata["analysis"]["local_status"]["reasons"])

    def test_actual_open_shell_p01_is_rejected(self):
        oxygen = read_fchk(PUBLIC / "gaussian-v2/P01/o2-uhf.fchk")
        status = assess_fmo(oxygen, canonical_evidence=self.evidence)
        self.assertEqual(status["status"], "unavailable")
        self.assertTrue(any("closed-shell" in reason for reason in status["reasons"]))
        with self.assertRaisesRegex(ValueError, "FMO unavailable"):
            fmo_analysis(oxygen, canonical_evidence=self.evidence)

    def test_fractional_occupation_frontier_degeneracy_and_changed_energies_rejected(self):
        fractional = self.copied()
        fractional.arrays["mo_occs"][9] = 1.5
        self.assertTrue(any("Fractional" in reason for reason in assess_fmo(fractional, canonical_evidence=self.evidence)["reasons"]))
        for a, b in [(8, 9), (10, 11), (9, 10)]:
            degenerate = self.copied()
            degenerate.arrays["mo_energies"][b] = degenerate.arrays["mo_energies"][a]
            reasons = assess_fmo(degenerate, canonical_evidence=self.evidence)["reasons"]
            self.assertTrue(any("egenerate" in reason for reason in reasons))
            self.assertTrue(any("source evidence" in reason for reason in reasons))
        changed = self.copied()
        changed.arrays["mo_coeffs"][0, 0] += .01
        self.assertTrue(any("coefficients differ" in reason for reason in assess_fmo(changed, canonical_evidence=self.evidence)["reasons"]))

    def test_local_different_orbital_identity_and_incomplete_atom_table(self):
        for modification in ("energy", "occupation", "atom"):
            tables = deepcopy(self.compositions)
            if modification == "atom":
                tables[0]["rows"].pop()
            else:
                tables[0]["rows"][0][modification] += 1
            result = fmo_analysis(self.reference, canonical_evidence=self.evidence,
                                  composition_sets=tables, composition_receipt=self.receipt)
            self.assertEqual(result.metadata["analysis"]["local_status"]["status"], "unavailable")

    def test_derived_result_serializes_without_reopening_original_paths(self):
        result = fmo_analysis(self.reference, canonical_evidence=self.evidence,
                              composition_sets=self.compositions, composition_receipt=self.receipt)
        work = ROOT / ".tmp/runs/ester-reactivity/serialization"
        work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=work) as temporary:
            save_dataset(result, temporary)
            reloaded = load_dataset(temporary)
            self.assertEqual(reloaded.metadata["result_sets"], result.metadata["result_sets"])
            self.assertEqual(reloaded.metadata["analysis"]["local_status"], result.metadata["analysis"]["local_status"])


if __name__ == "__main__":
    unittest.main()
