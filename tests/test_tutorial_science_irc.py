"""Regression checks for Gaussian's translated native IRC origin."""

import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from qcblender.data import BOHR_ANGSTROM
from tools.tutorial_science_irc import accepted_direction


class NativeIRCOriginTest(unittest.TestCase):
    def setUp(self):
        work = Path(__file__).resolve().parents[1] / '.tmp' / 'tests'
        work.mkdir(parents=True, exist_ok=True)
        self.directory = tempfile.TemporaryDirectory(dir=work)
        self.addCleanup(self.directory.cleanup)
        self.source = Path(self.directory.name)
        (self.source / 'run.json').write_text(json.dumps({'state': 'completed'}))
        (self.source / 'input.gjf').write_text('#p IRC=(LQA,RCFC,Forward)\n')
        (self.source / 'output.log').write_text(
            ''.join(f'Point Number: {i} Path Number: 1\n' for i in range(4))
            + 'PES minimum detected\nNormal termination of Gaussian 16\n')
        (self.source / 'result.fchk').write_text('Native arrays supplied by the parser fixture\n')
        self.positions = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]])
        self.wave = SimpleNamespace(arrays={'positions': self.positions},
                                    metadata={'energies': [{'value_hartree': -1.25}]})

    def direction(self, origin):
        geometries = np.repeat(origin[None, :, :], 4, axis=0) / BOHR_ANGSTROM
        fields = {'reference_energy_hartree': -1., 1: {
            'Geometries': geometries.ravel(),
            'Gradient at each geome': np.zeros(geometries.size),
            'Results for each geome': np.array([[-.25, 0.], [-.26, .1], [-.27, .2], [-.28, .3]]).ravel()}}
        with patch('tools.tutorial_science_irc.fchk_irc_fields', return_value=fields):
            return accepted_direction(self.source, self.wave, 'Forward')

    def test_translated_origin_is_same_ts_and_keeps_native_coordinates(self):
        offset = np.array([-.016632607, -.024166740, .053791784])
        native = self.positions + offset
        result = self.direction(native)
        np.testing.assert_allclose(result['geometry'][0], native, atol=1e-12)
        np.testing.assert_allclose(result['ts_origin_translation_angstrom'], offset, atol=1e-12)

    def test_translation_does_not_hide_a_changed_structure(self):
        native = self.positions + [2., -1., .5]
        native[1, 0] += .001
        with self.assertRaises(AssertionError):
            self.direction(native)


if __name__ == '__main__':
    unittest.main()
