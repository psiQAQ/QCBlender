import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from qcblender.data import Dataset, save_dataset, load_dataset
from qcblender.evidence import preserve_evidence
from qcblender.project import copy_dataset
from qcblender.result_tables import make_result_set, select_rows, result_sets, format_cell


def fixture():
    return Dataset({'coordinate_unit':'angstrom','source':{'filename':'test'},'charges':[]},
        {'atomic_numbers':np.array([8,1],dtype=np.int32),'positions':np.array([[0.,0.,0.],[1.,0.,0.]])})


class ResultsTests(unittest.TestCase):
    def table(self):
        return make_result_set(id='charge',kind='atomic_property',title='Charge',method='test',
            source={'filename':'native.log'},columns=[{'key':'value','label':'Charge','unit':'e'}],
            rows=[{'id':'a','value':1.234567890123,'target':{'atoms':[0]}},
                  {'id':'b','value':None,'missing_reasons':{'value':'absent'}},
                  {'id':'c','value':-0.5,'target':{'atoms':[1]}}])

    def test_sorted_filtered_indexes_preserve_values_and_missing_last(self):
        table=self.table()
        self.assertEqual(select_rows(table,sort_by='value'),[2,0,1])
        self.assertEqual(select_rows(table,sort_by='value',descending=True),[0,2,1])
        self.assertEqual(select_rows(table,column='value',minimum=0),[0])
        self.assertEqual(format_cell(table['rows'][0]['value'],3),'1.23')
        self.assertEqual(table['rows'][0]['value'],1.234567890123)
        with self.assertRaises(ValueError):select_rows(table,minimum=0)

    def test_saved_contract_rejects_bad_identity_target_and_nonfinite(self):
        data=fixture();data.metadata['result_sets']=[self.table()]
        data.validate()
        data.metadata['result_sets'][0]['rows'][0]['target']['atoms']=[2]
        with self.assertRaises(ValueError):data.validate()
        data.metadata['result_sets'][0]['rows'][0]['target']['atoms']=[0]
        data.metadata['result_sets'][0]['rows'][0]['value']=float('nan')
        with self.assertRaises(ValueError):data.validate()

    def test_original_evidence_survives_copy_and_detects_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'original.log';source.write_bytes(b'native result\r\n')
            data=fixture();data.metadata['result_sets']=[self.table()]
            preserve_evidence(data,[source],root/'dataset')
            save_dataset(data,root/'dataset')
            copied=copy_dataset(root/'dataset',root/'project')
            source.unlink()
            loaded=load_dataset(copied)
            asset=copied/loaded.metadata['evidence_assets'][0]['path']
            self.assertEqual(asset.read_bytes(),b'native result\r\n')
            asset.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'checksum'):load_dataset(copied)

    def test_legacy_charge_and_orbital_adapter(self):
        data=fixture()
        data.arrays.update(mo_occs=np.array([2.,0.]),mo_energies=np.array([-.5,.1]),charge_test=np.array([-.8,.8]))
        data.metadata.update(orbitals={'kind':'restricted','norba':2,'norbb':2},charges=[{'method':'test','array':'charge_test','unit':'e'}])
        tables=result_sets(data)
        self.assertEqual(tables[0]['rows'][0]['occupation'],2.)
        self.assertEqual(tables[0]['rows'][0]['frontier'],'HOMO')
        self.assertEqual(tables[0]['rows'][1]['frontier'],'LUMO')
        self.assertEqual(tables[1]['rows'][1]['target'],{'atoms':[1]})


if __name__=='__main__':unittest.main()
