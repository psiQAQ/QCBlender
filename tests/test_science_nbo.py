"""Gaussian NBO summary and E(2) references."""
from pathlib import Path
import tempfile
import unittest

from qcblender.nbo import parse_nbo
from tools.workspace_paths import temporary_tests_root

ROOT = Path(__file__).resolve().parents[1]


class GaussianNBO(unittest.TestCase):
    def test_second_molecular_unit_supplies_e2_donor(self):
        text = (' Second Order Perturbation Theory Analysis of Fock Matrix in NBO Basis\n'
                ' 50. LP (2) O 14 /226. BD*(1) O 1 - H 8  8.36  0.91  0.080\n'
                ' Natural Bond Orbitals (Summary):\n'
                ' Molecular unit  1  (C6H6O)\n'
                ' 226. BD*(1) O 1 - H 8  0.02412  0.62979\n'
                ' Total unit  1   50.02636  (100.0000%)\n'
                ' Charge unit  1   -0.02636\n\n'
                ' Molecular unit  2  (C6H6O)\n'
                ' 50. LP (2) O 14  1.89014  -0.32551\n'
                ' Total unit  2   49.97364  (100.0000%)\n')
        with tempfile.TemporaryDirectory(dir=temporary_tests_root(ROOT)) as directory:
            path = Path(directory) / 'dimer.log'
            path.write_text(text, encoding='utf-8')
            result = parse_nbo(path, 0, 0)

        self.assertEqual([orbital['number'] for orbital in result['orbitals']], [226, 50])
        self.assertEqual([(row['donor'], row['acceptor'], row['e2_kcal_mol'])
                          for row in result['interactions']], [(50, 226, 8.36)])
