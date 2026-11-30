import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from qcblender.data import save_dataset, load_dataset
from qcblender.evidence import preserve_evidence
from qcblender.readers import read_source, inspect_source
from qcblender.result_tables import result_sets
from qcblender.result_workflow import import_results, export_results
from tools.workspace_paths import temporary_tests_root

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'validation/shared/data/public'


class ResultWorkflowTests(unittest.TestCase):
    def test_native_orbital_levels_and_view_options_preserve_csv(self):
        root = self.directory()
        data = read_source(PUBLIC / 'gaussian-v2/P03/water-dimer.fchk')
        save_dataset(data, root / 'dataset')
        digest = hashlib.sha256((root / 'dataset/manifest.json').read_bytes()).hexdigest()
        request = dict(dataset=str(root / 'dataset'), dataset_sha256=digest,
            kind='table', table_id='native:orbitals', output_directory=str(root),
            plot=dict(x_key='spin', y_key='energy', kind='levels'))
        all_output = Path(export_results(request)['output_directory'])
        request['plot'].update(label_mode='FRONTIER', energy_window=[-.8, .3])
        view_output = Path(export_results(request)['output_directory'])
        self.assertEqual((all_output / 'table.csv').read_bytes(), (view_output / 'table.csv').read_bytes())
        snapshot = json.loads((view_output / 'metadata.json').read_text(encoding='utf-8'))
        self.assertEqual(snapshot['source_row_count'], snapshot['exported_row_count'])
        self.assertEqual(snapshot['plot']['y_range'], [-.8, .3])
        self.assertIn('hartree', (view_output / 'plot.svg').read_text(encoding='utf-8'))

    def directory(self):
        tmp = tempfile.TemporaryDirectory(dir=temporary_tests_root(ROOT))
        self.addCleanup(tmp.cleanup)
        return Path(tmp.name)

    def test_mayer_export_selects_source_pairs_from_full_reaction_path(self):
        from qcblender.irc import import_irc, import_irc_mayer

        root = self.directory()
        case = PUBLIC / 'tutorial-series-v1/da-endo-irc'
        data = import_irc_mayer(import_irc(case / 'steps.csv'), case / 'mayer.csv')
        self.assertEqual(data.arrays['mayer_orders'].shape, (42, 190))
        save_dataset(data, root / 'path')
        digest = hashlib.sha256((root / 'path/manifest.json').read_bytes()).hexdigest()
        request = dict(dataset=str(root / 'path'), dataset_sha256=digest, kind='mayer',
                       parameters={'source_pairs': '8-2, 3-11'}, output_directory=str(root))
        output = Path(export_results(request)['output_directory'])
        with (output / 'curve.csv').open(encoding='utf-8', newline='') as source:
            rows = list(csv.DictReader(source))
        result = json.loads((output / 'metadata.json').read_bytes())
        self.assertEqual(result['parameters'], request['parameters'])
        self.assertEqual([s['label'] for s in result['plot']['series']], ['Atoms 2–8', 'Atoms 3–11'])
        self.assertEqual(len(rows), 84)
        self.assertEqual([(r['series'], float(r['y'])) for r in rows if r['x'] == '23'],
                         [('Atoms 2–8', 0.453644238929), ('Atoms 3–11', 0.453635286181)])
        self.assertTrue(all(r['y_unit'] == 'dimensionless' for r in rows))
        svg = ''.join(ET.parse(output / 'plot.svg').getroot().itertext())
        for label in ('Atoms 2–8', 'Atoms 3–11'):
            self.assertIn(label, svg)
        for value in ('2-8, 8-2', '2:8', '1-99'):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'Mayer'):
                export_results(dict(request, parameters={'source_pairs': value}))

    def test_source_dispatch_native_raman_and_orca_units(self):
        gaussian = read_source(PUBLIC / 'gaussian-v2/P02/water_neutral_nbo_opt_freq.log', 1)
        self.assertEqual(len(gaussian.metadata['result_sets'][0]['rows']), 3)
        for name in ('orca5-dvb-raman.out', 'orca6-dvb-raman.out', 'orca6-dvb-ir.out'):
            path = PUBLIC / 'orca-v1' / name
            self.assertIn('ORCA', inspect_source(path)['jobs'][0]['route'])
            data = read_source(path)
            tables = result_sets(data)
            raw = [t for t in tables if t['id'].startswith('native:orca-spectrum:')]
            self.assertTrue(raw)
            self.assertEqual(raw[0]['source']['sha256'], hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertIn('mode_index', raw[0]['rows'][0]['target'])

    def test_real_analysis_attach_filter_export_and_portable_source(self):
        root = self.directory()
        source = PUBLIC / 'gaussian-v2/P03/water-dimer.fchk'
        native = PUBLIC / 'analysis-v1/mo/stdout.log'
        reference = read_source(source)
        data = import_results(reference, dict(kind='orbital_composition', source=str(native), parameters={}))
        self.assertNotIn('result_sets', reference.metadata)
        self.assertIn('mo_coeffs', data.arrays)
        preserve_evidence(data, [source, native], root / 'dataset')
        save_dataset(data, root / 'dataset')
        table = data.metadata['result_sets'][0]
        digest = hashlib.sha256((root / 'dataset/manifest.json').read_bytes()).hexdigest()
        report = export_results(dict(dataset=str(root / 'dataset'), dataset_sha256=digest,
            kind='table', table_id=table['id'], selection=dict(sort_by='percent', descending=True),
            output_directory=str(root), plot=dict(x_key='atom', y_key='percent', kind='bar', categorical=True)))
        output = Path(report['output_directory'])
        rows = list(csv.reader((output / 'table.csv').open(encoding='utf-8', newline='')))
        self.assertEqual(len(rows), 13)  # all 12 rows, not an eight-row UI page
        snapshot = json.loads((output / 'metadata.json').read_text(encoding='utf-8'))
        self.assertEqual(snapshot['exported_row_count'], 12)
        self.assertEqual(snapshot['table']['source']['sha256'], hashlib.sha256(native.read_bytes()).hexdigest())
        ET.parse(output / 'plot.svg')
        self.assertEqual(len(load_dataset(root / 'dataset').metadata['evidence_assets']), 2)
        with self.assertRaisesRegex(ValueError, 'already attached'):
            import_results(data, dict(kind='orbital_composition', source=str(native)))

    def test_spectrum_export_retains_parameters_and_native_peaks(self):
        root = self.directory()
        data = read_source(PUBLIC / 'gaussian-v2/P02/water_neutral_nbo_opt_freq.log', 1)
        save_dataset(data, root / 'dataset')
        digest = hashlib.sha256((root / 'dataset/manifest.json').read_bytes()).hexdigest()
        report = export_results(dict(dataset=str(root / 'dataset'), dataset_sha256=digest, kind='raman',
            parameters=dict(frequency_scale=.95, laser_nm=633, temperature_kelvin=300), output_directory=str(root)))
        output = Path(report['output_directory'])
        metadata = json.loads((output / 'metadata.json').read_text())['spectrum']
        self.assertEqual(metadata['parameters']['laser_nm'], 633)
        self.assertEqual(metadata['peaks'][0]['frequency_cm1'], 2170.0464)
        ET.parse(output / 'plot.svg')
        alternate = export_results(dict(dataset=str(root / 'dataset'), dataset_sha256=digest, kind='raman',
            parameters=dict(frequency_scale=.95, laser_nm=633, temperature_kelvin=300),
            plot_options=dict(show_sticks=False, reverse_x=False), output_directory=str(root)))
        for name in ('peaks.csv', 'curve.csv'):
            self.assertEqual((output / name).read_bytes(), (Path(alternate['output_directory']) / name).read_bytes())
        with self.assertRaisesRegex(ValueError, 'changed after'):
            export_results(dict(dataset=str(root / 'dataset'), dataset_sha256='bad', output_directory=str(root)))

    def test_mo_link_rejects_a_different_calculation(self):
        reference = read_source(PUBLIC / 'gaussian-v2/P03/water-dimer.fchk')
        reference.arrays['mo_energies'] = reference.arrays['mo_energies'] + 1
        with self.assertRaisesRegex(ValueError, 'MO energy differs'):
            import_results(reference, dict(kind='orbital_composition', source=str(PUBLIC / 'analysis-v1/mo/stdout.log')))

    def test_fmo_and_citations_keep_source_and_local_identity(self):
        root = self.directory()
        fchk = PUBLIC / 'gaussian-v2/P03/water-dimer.fchk'
        mo = PUBLIC / 'analysis-v1/mo/stdout.log'
        receipt = PUBLIC / 'analysis-v1/mo/run.json'
        data = import_results(read_source(fchk), dict(kind='fmo', wavefunction_path=str(fchk),
            companion_path=str(fchk.with_suffix('.log')), source=str(mo), receipt_path=str(receipt)))
        self.assertEqual(data.metadata['fmo']['local_status']['status'], 'available')
        self.assertEqual(len(data.metadata['result_sets'][-1]['rows']), 6)
        self.assertIn('mo_coeffs', data.arrays)
        preserve_evidence(data, [fchk, fchk.with_suffix('.log'), mo, receipt], root / 'dataset')
        save_dataset(data, root / 'dataset')
        digest = hashlib.sha256((root / 'dataset/manifest.json').read_bytes()).hexdigest()
        exported = export_results(dict(dataset=str(root / 'dataset'), dataset_sha256=digest,
            kind='citations', output_directory=str(root)))
        checklist = json.loads((Path(exported['output_directory']) / 'citations-checklist.json').read_text(encoding='utf-8'))
        self.assertEqual(next(e for e in checklist['entries'] if e['id']=='koopmans1934')['status'], 'verified')
        self.assertTrue((Path(exported['output_directory']) / 'references.ris').is_file())
