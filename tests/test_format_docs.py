"""Documentation-only tests. They do not execute QCBlender or scientific algorithms."""
from __future__ import annotations
import copy
from html.parser import HTMLParser
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('format_docs',ROOT/'tools/generate_format_docs.py')
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class Inspector(HTMLParser):
    def __init__(self):
        super().__init__(); self.ids=[]; self.local=[]; self.tags=[]; self.capabilities=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs); self.tags.append(tag)
        if 'id' in attrs:self.ids.append(attrs['id'])
        if 'data-capability-id' in attrs:self.capabilities.append(attrs['data-capability-id'])
        if tag=='a' and attrs.get('href','').startswith('#'):self.local.append(attrs['href'][1:])

class FormatDocumentation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=module.load(ROOT)
    def mutable(self):return copy.deepcopy(self.data)
    def format(self,fid):return next(f for f in self.data['formats'] if f['id']==fid)
    def test_valid_registry(self):module.validate(self.data)
    def test_source_count(self):self.assertGreaterEqual(len(self.data['sources']),25)
    def test_core_entries(self):self.assertEqual({f['id'] for f in self.data['formats'] if f['group']=='current'},{'gaussian-fchk','gaussian-log','cube','xyz','orca-log','orca-hess'})
    def test_no_candidate_support(self):
        for f in self.data['formats']:
            if f['group']=='proposed':
                self.assertTrue(all(not module.bold(c) for c in f['capabilities']))
    def test_duplicate_format_rejected(self):
        d=self.mutable();d['formats'].append(copy.deepcopy(d['formats'][0]))
        with self.assertRaises(ValueError):module.validate(d)
    def test_duplicate_capability_rejected(self):
        d=self.mutable();d['formats'][0]['capabilities'].append(copy.deepcopy(d['formats'][0]['capabilities'][0]))
        with self.assertRaises(ValueError):module.validate(d)
    def test_missing_translation_rejected(self):
        d=self.mutable();del d['formats'][0]['name']['zh']
        with self.assertRaises(ValueError):module.validate(d)
    def test_missing_source_rejected(self):
        d=self.mutable();d['formats'][0]['sources']=['not-a-source']
        with self.assertRaises(ValueError):module.validate(d)
    def test_support_requires_evidence(self):
        d=self.mutable();d['formats'][0]['capabilities'][0]['evidence']=[]
        with self.assertRaises(ValueError):module.validate(d)
    def test_runtime_claim_rejected(self):
        d=self.mutable();d['evidence']['cube']['runtime_tested_in_this_audit']=True
        with self.assertRaises(ValueError):module.validate(d)
    def test_candidate_false_support_rejected(self):
        d=self.mutable();f=next(f for f in d['formats'] if f['group']=='proposed');f['capabilities'][0]['stages']['parse']='supported'
        with self.assertRaises(ValueError):module.validate(d)
    def test_unknown_stage_rejected(self):
        d=self.mutable();d['formats'][0]['capabilities'][0]['stages']['parse']='maybe'
        with self.assertRaises(ValueError):module.validate(d)
    def test_derived_is_not_stored(self):
        d=self.mutable();c=next(c for c in d['formats'][0]['capabilities'] if c['storage']=='derived');c['stages']['parse']='supported'
        with self.assertRaises(ValueError):module.validate(d)
    def test_fchk_vibrations_not_bold(self):
        c=next(c for c in self.format('gaussian-fchk')['capabilities'] if c['id']=='hessian')
        self.assertFalse(module.bold(c));self.assertEqual(c['stages']['parse'],'unsupported')
    def test_xyz_is_not_field(self):self.assertFalse(any('field' in c['domain'] for c in self.format('xyz')['capabilities']))
    def test_extxyz_separate(self):self.assertEqual(self.format('extxyz')['group'],'proposed')
    def test_pdb_is_not_generic(self):
        f=self.format('aim-pdb');self.assertEqual(f['group'],'specialized')
        self.assertFalse(module.bold(next(c for c in f['capabilities'] if c['id']=='protein')))
    def test_orca_input_does_not_imply_json_or_gbw_support(self):
        for fid in ('orca-log','orca-hess'):
            self.assertEqual(self.format(fid)['group'],'current')
            self.assertIsNone(self.format(fid)['roadmap'])
        for fid in ('orca-json','orca-gbw'):
            self.assertEqual(self.format(fid)['group'],'proposed')
            self.assertTrue(all(not module.bold(c) for c in self.format(fid)['capabilities']))
        self.assertIn('no optimization-frame importer', self.format('orca-log')['notes']['en'])

    def test_raman_parsing_and_stokes_conversion_are_separate(self):
        for fid in ('gaussian-log','orca-log','orca-hess'):
            derived=next(c for c in self.format(fid)['capabilities'] if c['id']=='spectra-derived')
            self.assertEqual(derived['storage'],'derived')
            self.assertEqual(derived['stages']['compute'],'conditional')
            self.assertIn('static response',derived['conditions']['en'])
        raman=next(c for c in self.format('gaussian-log')['capabilities'] if c['id']=='raman')
        self.assertTrue(module.bold(raman))
        self.assertEqual(raman['stages']['compute'],'not_applicable')
        hess=next(c for c in self.format('orca-hess')['capabilities'] if c['id']=='spectra')
        self.assertIn('remain unknown',hess['conditions']['en'])

    def test_readme_is_main_matrix_and_candidate_summary(self):
        for lang in ('en','zh'):
            text=module.readme(self.data,lang)
            self.assertNotIn('<details>',text)
            self.assertEqual(len([line for line in text.splitlines() if line.startswith('| ')]),8)
            for f in self.data['formats']:
                if f['group']=='proposed': self.assertIn(f"#{f['id']})",text)
            for group in ('specialized','conversion','output','project'):
                self.assertIn(f'#group-{group}',text)

    def test_all_capability_ids_reach_both_languages(self):
        expected={f"{f['id']}.{c['id']}" for f in self.data['formats'] for c in f['capabilities']}
        for lang in ('en','zh'):
            parser=Inspector();parser.feed(module.detail_html(self.data,lang))
            self.assertEqual(set(parser.capabilities),expected)
            self.assertEqual(len(parser.capabilities),len(expected))

    def test_generated_markdown_has_no_trailing_spaces(self):
        for rel,text in module.outputs(self.data,ROOT).items():
            if rel.endswith('.md'):
                self.assertTrue(all(line==line.rstrip() for line in text.splitlines()),rel)
    def test_bilingual_html_same_format_ids(self):
        sets=[]
        for lang in ('en','zh'):
            parser=Inspector();parser.feed(module.detail_html(self.data,lang));sets.append(set(parser.ids))
            self.assertEqual(len(parser.ids),len(set(parser.ids)))
            self.assertTrue(set(parser.local)<=set(parser.ids))
        self.assertEqual(*sets)
    def test_no_candidate_bold_in_detail(self):
        for lang in ('en','zh'):
            text=module.detail_html(self.data,lang).split('id="group-proposed"',1)[1].split('id="source-registry"',1)[0]
            self.assertNotIn('<strong>',text)
    def test_html_escapes_data(self):
        d=self.mutable();d['formats'][0]['notes']['en']='<script>alert(1)</script>'
        text=module.detail_html(d,'en');self.assertNotIn('<script>',text);self.assertIn('&lt;script&gt;',text)
    def test_https_only(self):
        d=self.mutable();d['sources']['xyz']['url']='javascript:alert(1)'
        with self.assertRaises(ValueError):module.validate(d)
    def test_generator_deterministic(self):self.assertEqual(module.outputs(self.data,ROOT),module.outputs(self.data,ROOT))
    def test_marker_replacement_preserves_surroundings(self):
        text='before\n'+module.BEGIN+'\nold\n'+module.END+'\nafter\n'
        result=module.replace_block(text,'new\n')
        self.assertEqual(result,'before\n'+module.BEGIN+'\nnew\n'+module.END+'\nafter\n')
    def test_marker_missing_refuses(self):
        with self.assertRaises(ValueError):module.replace_block('Existing README\n','new\n')
    def test_marker_duplicate_refuses(self):
        with self.assertRaises(ValueError):module.replace_block(module.BEGIN+module.BEGIN+module.END,'new')
    def test_marker_partial_refuses(self):
        with self.assertRaises(ValueError):module.replace_block(module.BEGIN,'new')
    def test_explicit_marker_initialization(self):
        self.assertEqual(module.replace_block('Existing README\n','new\n',initialize=True),'Existing README\n\n'+module.BEGIN+'\nnew\n'+module.END+'\n')
    def test_generated_outputs_are_current(self):
        for rel,text in module.outputs(self.data,ROOT).items():self.assertEqual((ROOT/rel).read_text(encoding='utf-8'),text,rel)
    def test_astrolocale_routes_exist(self):
        for rel in ['website/src/pages/formats/index.astro','website/src/pages/en/formats/index.astro']:
            self.assertTrue((ROOT/rel).exists())
    def test_no_unpinned_code_evidence(self):
        for e in self.data['evidence'].values():self.assertIn('/'+self.data['audit']['commit']+'/',e['url'])

    def test_extensions_link_to_primary_reference(self):
        self.assertIn('[`.xyz`](https://openbabel.org/docs/FileFormats/XYZ_cartesian_coordinates_format.html)',module.readme(self.data,'en'))
    def test_nbo_scope_does_not_claim_mo_mapping(self):
        f=self.format('nbo-log');self.assertIn('not canonical MO',f['notes']['en'])
    def test_no_executable_html_in_generated_fragments(self):
        for lang in ('en','zh'):
            text=module.detail_html(self.data,lang)
            self.assertNotIn('<script',text.lower());self.assertNotIn('javascript:',text.lower())
    def test_readme_cli_preserves_crlf_and_check_is_readonly(self):
        import contextlib,io
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            for rel in ['docs/formats/formats.json','website/src/styles/formats.css']:
                path=root/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes((ROOT/rel).read_bytes())
            content='before\n'+module.BEGIN+'\n'+module.END+'\nafter\n'
            (root/'README.md').write_bytes(content.replace('\n','\r\n').encode())
            (root/'README_zh.md').write_text(content)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(module.main(['--root',str(root),'--sync-readmes']),0)
                self.assertEqual(module.main(['--root',str(root),'--check-readmes']),0)
            en=(root/'README.md').read_bytes()
            self.assertTrue(en.startswith(b'before\r\n'));self.assertTrue(en.endswith(b'after\r\n'));self.assertNotIn(b'\r\r\n',en)
            (root/'README.md').write_bytes(en.replace(b'File formats and scientific data',b'STALE',1))
            before={str(p):p.read_bytes() for p in root.rglob('*') if p.is_file()}
            with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(module.main(['--root',str(root),'--check-readmes']),1)
            self.assertEqual(before,{str(p):p.read_bytes() for p in root.rglob('*') if p.is_file()})
    def test_readme_preflight_prevents_partial_write(self):
        import contextlib,io
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            for rel in ['docs/formats/formats.json','website/src/styles/formats.css']:
                path=root/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes((ROOT/rel).read_bytes())
            content='before\n'+module.BEGIN+'\n'+module.END+'\nafter\n'
            (root/'README.md').write_text(content)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(module.main(['--root',str(root),'--sync-readmes']),2)
            self.assertEqual((root/'README.md').read_text(),content)
            self.assertFalse((root/'docs/formats/generated/README.en.md').exists())

    def test_project_export_is_not_csv(self):
        self.assertEqual(self.format('project-pair')['capabilities'][0]['export_targets'],['blend_scene','qcdata_cache'])
    def test_wfn_primitive_representation(self):
        c=next(c for c in self.format('wfn')['capabilities'] if c['id']=='wf')
        self.assertIn('Primitive Gaussian',c['label']['en'])

if __name__=='__main__':unittest.main()
