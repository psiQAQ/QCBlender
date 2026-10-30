from copy import deepcopy
import json
from pathlib import Path
import unittest

import numpy as np

from qcblender.citations import citation_bundle, citation_checklist, citation_registry
from qcblender.data import Dataset
from qcblender.evaluate import Grid, evaluate_field
from qcblender.quantitative_analysis import import_quantitative, parse_multiwfn
from qcblender.reactivity import canonical_fchk_evidence, composition_run_evidence, fmo_analysis
from qcblender.readers import read_fchk

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "validation/shared/data/public"


class CitationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = PUBLIC / "gaussian-v2/P03/water-dimer.fchk"
        cls.reference = read_fchk(cls.path)

    def by_id(self, checklist):
        return {entry["id"]: entry for entry in checklist["entries"]}

    def test_source_parser_is_used_without_inferring_installed_libraries(self):
        checklist = citation_checklist(self.reference)
        entries = self.by_id(checklist)
        self.assertEqual(entries["iodata2021"]["status"], "verified")
        self.assertEqual(entries["gaussian16"]["status"], "candidate")
        self.assertNotIn("gbasis2024", entries)
        self.assertNotIn("multiwfn2012", entries)
        self.assertNotIn("cclib2008", entries)
        self.assertTrue(any(item["kind"] == "basis_set" for item in checklist["unmapped"]))
        metadata = deepcopy(self.reference.metadata)
        metadata["installed_packages"] = ["gbasis", "cclib", "Multiwfn"]
        modified = Dataset(metadata, self.reference.arrays)
        self.assertEqual(citation_checklist(modified), checklist)

    def test_actual_evaluated_field_backend_is_mapped_with_fork_identity(self):
        grid = Grid(np.array([-3., -3., -3.]), np.eye(3), (2, 2, 2))
        evaluated = evaluate_field(self.reference, grid, "electron_number_density")
        entry = self.by_id(citation_checklist(evaluated))["gbasis2024"]
        self.assertEqual(entry["status"], "verified")
        self.assertTrue(entry["evidence"][0]["backend"].startswith("qc-gbasis "))

    def test_true_mapped_native_analysis_and_candidate_bibliography_remain_distinct(self):
        hirshfeld = import_quantitative(self.reference, PUBLIC / "analysis-v1/hirshfeld/stdout.log", "atomic_property", method="Hirshfeld")
        adch = import_quantitative(self.reference, PUBLIC / "analysis-v1/adch/stdout.log", "atomic_property", method="ADCH")
        checklist = citation_checklist([hirshfeld, adch])
        entries = self.by_id(checklist)
        self.assertEqual(entries["hirshfeld1977"]["status"], "verified")
        self.assertEqual(entries["adch2012"]["status"], "candidate")
        self.assertEqual(entries["adch2012"]["usage_status"], "verified")
        self.assertEqual(entries["multiwfn2012"]["status"], "verified")
        self.assertEqual(entries["multiwfn2024"]["status"], "candidate")
        bundle = citation_bundle(checklist)
        self.assertNotIn("adch2012", bundle["references.bib"])
        self.assertIn("adch2012", bundle["citations-checklist.json"])
        self.assertIn("10.1007/BF00549096", bundle["references.bib"])
        self.assertIn("DO  - 10.1007/BF00549096", bundle["references.ris"])
        self.assertIn("adch2012", citation_bundle(checklist, include_candidates=True)["references.bib"])

    def test_real_fmo_mapping_keeps_approximation_and_hardness_conventions(self):
        composition = parse_multiwfn(PUBLIC / "analysis-v1/mo/stdout.log", "orbital_composition", self.reference)
        result = fmo_analysis(self.reference, canonical_evidence=canonical_fchk_evidence(self.path, self.path.with_suffix(".log")),
                              composition_sets=composition, composition_receipt=composition_run_evidence(PUBLIC / "analysis-v1/mo/run.json"))
        entries = self.by_id(citation_checklist(result))
        for key in ("hardness1983", "electrophilicity1999", "koopmans1934", "dual2005", "hirshfeld1977"):
            self.assertEqual(entries[key]["status"], "verified")
        self.assertIn("eta=I-A", " ".join(entries["hardness1983"]["notes"]))
        self.assertIn("virtual affinities", " ".join(entries["koopmans1934"]["notes"]))

    def test_static_bond_methods_are_not_collapsed_and_unknowns_get_no_doi(self):
        datasets = []
        for name, method in [("mayer", "Mayer"), ("wiberg", "Wiberg-Lowdin"), ("fuzzy", "Fuzzy")]:
            datasets.append(import_quantitative(self.reference, PUBLIC / ("analysis-v1/" + name + "/bndmat.txt"), "bond_order", method=method))
        entries = self.by_id(citation_checklist(datasets))
        self.assertEqual(entries["mayer1983"]["status"], "verified")
        self.assertEqual(entries["fuzzy2004"]["status"], "verified")
        self.assertEqual(entries["wiberg1968"]["status"], "candidate")
        unknown = deepcopy(datasets[0])
        unknown.metadata["result_sets"][0]["method"] = "Unmapped test method"
        checklist = citation_checklist(unknown)
        self.assertTrue(any(r["kind"] == "bond_order" for r in checklist["unmapped"]))
        self.assertNotIn("mayer1983", self.by_id(checklist))

    def test_registry_sources_and_export_json_ris_bibtex_are_consistent(self):
        registry = citation_registry()
        for key, record in registry["entries"].items():
            self.assertIn(record["bibliography_status"], ("verified", "candidate"))
            self.assertTrue(record["url"].startswith("https://"))
            self.assertTrue(record["verification"])
        checklist = citation_checklist(self.reference)
        bundle = citation_bundle(checklist)
        self.assertEqual(json.loads(bundle["citations-checklist.json"]), checklist)
        self.assertEqual(bundle["references.ris"].count("TY  -"), bundle["references.ris"].count("ER  -"))
        self.assertIn("@article{iodata2021,", bundle["references.bib"])
        self.assertIn("[candidate] gaussian16", bundle["citations-checklist.txt"])
        self.assertEqual(citation_bundle(checklist), bundle)


if __name__ == "__main__":
    unittest.main()
