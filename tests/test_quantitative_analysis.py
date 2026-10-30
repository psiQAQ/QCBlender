"""Native Multiwfn import acceptance against frozen P03 output, not CSV fixtures."""
import hashlib
import json
from pathlib import Path
import re
import tempfile
import unittest

import numpy as np

from qcblender.cube import read_cube
from qcblender.quantitative_analysis import (import_analysis_fields, import_quantitative,
                                            parse_multiwfn, parse_property_table, parse_surface_samples)
from qcblender.readers import read_fchk

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "validation/shared/data/public/analysis-v1"


class QuantitativeAnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference = read_fchk(ROOT / "validation/shared/data/public/gaussian-v2/P03/water-dimer.fchk")
        cls.manifest = json.loads((SAMPLES / "manifest.json").read_text())

    def parse(self, name, kind, **kwargs):
        return parse_multiwfn(SAMPLES / name / "stdout.log", kind, self.reference, **kwargs)

    def test_frozen_native_identity_and_bader_convergence(self):
        for filename, record in self.manifest["files"].items():
            self.assertEqual(hashlib.sha256((SAMPLES / filename).read_bytes()).hexdigest(), record["sha256"])
        quality = self.manifest["bader_quality"]
        self.assertEqual(quality["status"], "Passed")
        self.assertLess(quality["max_atom_electron_change"], .002)
        self.assertLess(abs(quality["electron_closure_error"]), .001)

    def test_atomic_properties_every_native_value_and_atom_order(self):
        for name, method in [("mulliken", "Mulliken"), ("hirshfeld", "Hirshfeld"), ("adch", "ADCH")]:
            result = self.parse(name, "atomic_property", method=method)[0]
            native = np.loadtxt(SAMPLES / name / "water-dimer.chg", usecols=(1, 2, 3, 4))
            np.testing.assert_allclose([r["value"] for r in result["rows"]], native[:, 3], atol=6e-9, rtol=0)
            np.testing.assert_allclose(self.reference.arrays["positions"], native[:, :3], atol=1e-6, rtol=0)
            np.testing.assert_allclose([r["target"]["position_angstrom"] for r in result["rows"]], self.reference.arrays["positions"])
            self.assertLess(abs(sum(r["value"] for r in result["rows"])), 1e-6)
        with self.assertRaisesRegex(ValueError, "Declare"):
            self.parse("adch", "atomic_property")

    def test_complete_bond_matrices_keep_small_and_negative_terms(self):
        expected = {"mayer": ("Mayer", .69106219), "wiberg": ("Wiberg-Lowdin", .87347775), "fuzzy": ("Fuzzy", .85747342)}
        for name, (method, first) in expected.items():
            result = parse_multiwfn(SAMPLES / name / "bndmat.txt", "bond_order", self.reference, method=method)[0]
            self.assertEqual(len(result["rows"]), 15)
            self.assertEqual(result["rows"][0]["target"]["atoms"], [0, 1])
            # Every imported off-diagonal must occur verbatim in native matrix.
            native = (SAMPLES / name / "bndmat.txt").read_text()
            for row in result["rows"]:
                self.assertIn(f"{row['value']:.8f}", native)
            self.assertAlmostEqual(result["rows"][0]["value"], first, places=8)
        mayer = parse_multiwfn(SAMPLES / "mayer/bndmat.txt", "bond_order", self.reference, method="Mayer")[0]
        self.assertTrue(any(r["value"] < 0 for r in mayer["rows"]))

    def test_hirshfeld_mos_native_normalization_and_fragments(self):
        results = self.parse("mo", "orbital_composition", parameters=dict(fragments_1based=[[1, 2, 3], [4, 5, 6]]))
        atom, fragments = results
        self.assertEqual(len(atom["rows"]), 12)
        self.assertEqual(len(fragments["rows"]), 4)
        self.assertEqual(atom["diagnostics"]["native_raw_sum_percent"], {"restricted:10": 100.000055, "restricted:11": 100.007137})
        self.assertEqual(atom["rows"][0]["percent"], 88.743)
        self.assertEqual(atom["rows"][0]["target"]["orbital"], dict(spin="restricted", source_number=10))
        self.assertAlmostEqual(fragments["rows"][0]["percent"], 99.915)
        self.assertNotEqual(sum(r["percent"] for r in atom["rows"] if r["orbital"] == 11), 100)

    def test_igmh_distinct_integrals_and_native_closures(self):
        integral, atoms, pairs = self.parse("igmh", "igmh", companion_path=SAMPLES / "igmh/atmdg.txt",
                                           parameters=dict(fragments_1based=[[1, 2, 3], [4, 5, 6]]))
        values = {r["component"]: r["value"] for r in integral["rows"]}
        self.assertAlmostEqual(values["delta-g"], values["delta-g_inter"] + values["delta-g_intra"], places=6)
        total = pairs["diagnostics"]["pair_sum_native"]
        self.assertEqual(total, .146956)
        self.assertNotAlmostEqual(total, values["delta-g_inter"], places=3)
        self.assertAlmostEqual(sum(r["value"] for r in pairs["rows"]), total, places=5)
        for fragment in (1, 2):
            self.assertAlmostEqual(sum(r["value"] for r in atoms["rows"] if r["fragment"] == fragment), total, places=5)

    def test_esp_metrics_regions_and_undefined_moments(self):
        parameters = dict(surface_definition="rho=0.001 electron/bohr^3", fragments_1based=[[1, 2, 3]])
        summary = self.parse("esp", "esp_summary", parameters=parameters)[0]
        values = {r["metric"]: r["value"] for r in summary["rows"]}
        self.assertEqual(values["Overall surface area"], 74.68083)
        self.assertEqual(values["Overall average value"], .19502)
        self.assertEqual(values["Minimal value"], -48.87982)
        self.assertEqual(values["Volume"], 49.51407)
        self.assertEqual(values["Nonpolar surface area fraction"], 23.61)
        atoms, fragment = self.parse("esp", "surface_regions", parameters=parameters)
        self.assertEqual(len(atoms["rows"]), 6)
        self.assertIsNone(atoms["rows"][0]["positive_average"])
        self.assertIn("positive_average", atoms["rows"][0]["missing_reasons"])
        self.assertAlmostEqual(sum(r["percent"] for r in atoms["rows"]), 100)
        self.assertAlmostEqual(fragment["rows"][0]["area"], 40.36305, places=5)
        self.assertAlmostEqual(fragment["rows"][0]["average"], -14.13045977, places=4)

    def test_bader_preserves_unnormalized_integrals_and_basin_identity(self):
        result = self.parse("bader-005", "bader", parameters=dict(convergence=self.manifest["bader_quality"]))[0]
        self.assertEqual(len(result["rows"]), 6)
        self.assertEqual(result["rows"][0]["target"]["atoms"], [4])
        self.assertEqual(result["rows"][0]["electrons"], .3966386962)
        self.assertAlmostEqual(sum(r["electrons"] for r in result["rows"]), 20.00003892, places=8)
        self.assertLess(abs(result["diagnostics"]["closure_error"]), .001)
        self.assertTrue(result["diagnostics"]["native_normalized_charges_ignored"])

    def test_complete_alie_surface_and_alie_rdg_native_fields(self):
        points = parse_surface_samples(SAMPLES / "alie/vtx.txt", self.reference, quantity="ALIE", surface_definition="rho=0.001 electron/bohr^3")
        native = np.loadtxt(SAMPLES / "alie/vtx.txt", skiprows=1)
        self.assertEqual(len(points["rows"]), len(native))
        np.testing.assert_array_equal([r["value"] for r in points["rows"]], native[:, 3])
        for kind, paths in [("ALIE", ("alie/surf.cub", "alie/mapfunc.cub")), ("RDG", ("rdg/func2.cub", "rdg/func1.cub"))]:
            result = import_analysis_fields(self.reference, SAMPLES / paths[0], SAMPLES / paths[1], kind)
            original = read_cube(SAMPLES / paths[1])
            np.testing.assert_array_equal(result.arrays["analysis_color"], original.arrays[original.metadata["fields"][0]["array"]])
            self.assertTrue(result.metadata["analysis"]["complete_arrays_retained"])
            self.assertFalse(np.all(result.arrays["analysis_color_valid"]))
        with self.assertRaisesRegex(ValueError, "grids differ"):
            import_analysis_fields(self.reference, SAMPLES / "alie/surf.cub", SAMPLES / "rdg/func1.cub", "ALIE")

    def test_dataset_adapter_keeps_result_set_evidence(self):
        result = import_quantitative(self.reference, SAMPLES / "adch/stdout.log", "atomic_property", method="ADCH")
        self.assertEqual(result.metadata["result_sets"][0]["method"], "ADCH")
        self.assertTrue(result.metadata["evidence_assets"])
        self.assertNotIn("charge_adch", result.arrays)

    def test_csv_interchange_from_actual_native_charge_output(self):
        work = ROOT / ".tmp/runs/ester-analysis/test-csv"
        work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=work) as temporary:
            path = Path(temporary) / "charges.csv"
            values = np.loadtxt(SAMPLES / "adch/water-dimer.chg", usecols=(4,))
            path.write_text("atom,value\n" + "\n".join(f"{i},{value}" for i, value in enumerate(values)), encoding="utf-8")
            result = parse_property_table(path, self.reference, method="ADCH", property_name="ADCH charge", unit="e", atom_index_base=0)
            np.testing.assert_array_equal([r["value"] for r in result["rows"]], values)
            self.assertEqual(result["rows"][0]["atom"], 1)
            path.write_text("atom,value,missing_reason\n1,,not evaluated\n", encoding="utf-8")
            missing = parse_property_table(path, self.reference, method="declared", property_name="Property", unit="explicit arbitrary unit")
            self.assertIsNone(missing["rows"][0]["value"])
            self.assertEqual(missing["rows"][0]["missing_reasons"]["value"], "not evaluated")
            path.write_text("atom,value\n1,nan\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Nonfinite"):
                parse_property_table(path, self.reference, method="declared", property_name="Property", unit="e")

    def test_synthetic_bader_nna_and_excluded_records_are_retained(self):
        # Synthetic variant tests parser record roles only; it is not a science sample.
        original = (SAMPLES / "bader-005/stdout.log").read_text()
        variant = re.sub(r"Attractor\s+6 corresponds to atom\s+6 \(H \)", "", original)
        variant += "\n 6 (NNA)   Charge: -0.396659 Volume: 18.617 Bohr^3\n"
        variant += " Integral of unassigned grids: 0.01000000\n Integral of the grids travelled to box boundary: 0.02000000\n"
        work = ROOT / ".tmp/runs/ester-analysis/test-bader"
        work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=work) as temporary:
            path = Path(temporary) / "synthetic.log"
            path.write_text(variant, encoding="utf-8")
            result = parse_multiwfn(path, "bader", self.reference)[0]
            self.assertEqual(result["rows"][5]["basin_type"], "non_nuclear_attractor")
            self.assertEqual([r["basin_type"] for r in result["rows"][-2:]], ["unassigned", "escaped_box"])
            self.assertEqual(result["diagnostics"]["excluded_integrals"], dict(unassigned=.01, escaped_box=.02))
            self.assertNotIn("target", result["rows"][-1])

    def test_real_surface_area_distributions_close_on_the_full_surface(self):
        for name, quantity, unit, area in [("alie", "ALIE", "eV", 74.70720), ("esp", "ESP", "kcal/mol", 74.68083)]:
            result = self.parse(name, "surface_distribution", parameters=dict(quantity=quantity, value_unit=unit,
                                surface_definition="rho=0.001 electron/bohr^3"))[0]
            self.assertEqual(len(result["rows"]), 40)
            self.assertAlmostEqual(result["diagnostics"]["area_sum"], area, delta=.002)
            self.assertAlmostEqual(result["diagnostics"]["percentage_sum"], 100, delta=.002)
            self.assertEqual(result["columns"][0]["unit"], unit)


if __name__ == "__main__":
    unittest.main()
