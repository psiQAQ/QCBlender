"""Check tutorial package boundaries without Blender or scientific runtimes."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from tools.workspace_paths import temporary_tests_root
from unittest import mock
from test_tutorial_dataset import identity, write_fixture
from tools.prepare_validation_data import prepare
from tools.tutorial_dataset import load_dataset


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    'verify_tutorial_workspace', ROOT / 'validation/agent/tools/verify_workspace.py')
workspace = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(workspace)


class TutorialWorkspace(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='tutorial-workspace-', dir=temporary_tests_root(ROOT))
        self.addCleanup(self.temporary.cleanup)
        self.materials = Path(self.temporary.name) / 'validation'
        for part in workspace.PUBLIC_PARTS:
            (self.materials / part).mkdir(parents=True)
        self.write('human/SOP.md', '# Tutorial\n\n![View](screenshots/view.png)\n'
                   '![Render](renders/P01-mo.png)\n[Topic](topics/01-example.md)\n')
        self.write('human/topics/01-example.md', '# Example\n\n![Same view](../screenshots/view.png)\n')

    def write(self, relative, text):
        path = self.materials / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8', newline='\n')
        return path

    def supply_images(self):
        # The checker verifies package paths and file presence, not image pixels.
        self.write('human/screenshots/view.png', 'image fixture')
        self.write('human/renders/P01-mo.png', 'image fixture')

    def versioned_materials(self):
        write_fixture(self.materials.parent)
        prepare(self.materials.parent)
        candidate = self.materials / 'shared/install/current.zip'
        with zipfile.ZipFile(candidate, 'w') as archive:
            archive.writestr('blender_manifest.toml', 'id="fixture"\n')
        return dict(path='validation/shared/install/current.zip', **identity(candidate.read_bytes()))

    def test_versioned_current_inputs_allow_owned_p02_and_verified_history(self):
        install = self.versioned_materials()
        report = workspace.check_materials(self.materials, install)
        self.assertEqual(report['dataset_id'], 'gaussian-v1')
        self.assertEqual(report['historical_inputs'], 2)
        self.assertIn('gaussian-v1/P02/water.out', report['public_members'])
        old = self.materials / 'shared/data/public/P01/old.fchk'
        old.write_bytes(b'User-modified historical input')
        with self.assertRaisesRegex(ValueError, 'mismatch'):
            workspace.check_materials(self.materials, install)
        self.assertEqual(old.read_bytes(), b'User-modified historical input')

    def test_portable_copy_contains_only_current_inputs_documents_and_installer(self):
        install = self.versioned_materials()
        self.supply_images()
        self.write('agent/private.json', 'Agent receipt')
        self.write('shared/data/local/private.out', 'Restricted input')
        self.write('work/human/user.blend', 'User project')
        selected = load_dataset(self.materials.parent)
        workspace.check_materials(self.materials, install)
        detached = self.materials / 'work/portable'
        workspace.copy_public_materials(self.materials, detached, install, selected)
        report = workspace.check_materials(detached, install, selected)
        self.assertEqual(report['historical_inputs'], 0)
        self.assertTrue((detached / 'shared/data/public/gaussian-v1/P02/water.out').is_file())
        self.assertTrue((detached / 'shared/data/public/gaussian-v1/tutorial-samples.json').is_file())
        self.assertFalse((detached / 'shared/data/public/P01').exists())
        self.assertFalse((detached / 'shared/data/public/tutorial-samples.json').exists())
        self.assertFalse((detached / 'shared/data/local').exists())
        self.assertFalse((detached / 'agent').exists())
        self.assertFalse((detached / 'work').exists())
        self.assertEqual(workspace.check_documents(detached, require_images=True)['images_supplied'], 2)

    def test_screenshots_and_renders_are_counted_once_with_compatible_fields(self):
        self.supply_images()
        report = workspace.check_documents(self.materials, require_images=True)
        self.assertEqual(report['images_supplied'], 2)
        self.assertEqual(len(report['image_slots']), 2)
        self.assertEqual(report['images_missing'], [])
        self.assertEqual(report['screenshots_supplied'], 1)
        self.assertEqual(report['screenshot_slots'], [{'path': 'human/screenshots/view.png', 'present': True}])
        self.assertTrue(report['require_images'])
        self.assertEqual(report['human_execution'], 'Not Run')
        self.assertNotIn('work', workspace.PUBLIC_PARTS)

    def test_repository_version_overview_is_preserved_but_not_a_portable_member(self):
        install = self.versioned_materials()
        self.supply_images()
        overview = self.write('shared/data/public/gaussian-v1/README.md',
                              '# Repository history\n[Evidence](../../../agent/reports/history.md)\n')
        selected = load_dataset(self.materials.parent)
        workspace.check_materials(self.materials, install)
        workspace.check_documents(self.materials, require_images=True)
        detached = self.materials.parent/'detached'
        workspace.copy_public_materials(self.materials, detached, install, selected)
        self.assertTrue(overview.is_file())
        self.assertFalse((detached/'shared/data/public/gaussian-v1/README.md').exists())
        workspace.check_documents(detached, require_images=True, dataset=selected)

    def test_linked_historical_images_are_retained_without_counting_as_current_figures(self):
        self.supply_images()
        self.write('human/renders/P01-final.png', 'current render fixture')
        historical = self.write('human/screenshots/old-view.png', 'historical screenshot fixture')
        self.write('human/SOP.md', '# Tutorial\n\n![View](screenshots/view.png)\n'
                   '![Current render](renders/P01-final.png)\n'
                   '[Historical render](renders/P01-mo.png)\n[Topic](topics/01-example.md)\n')
        self.write('human/topics/01-example.md', '# Example\n\n'
                   '[Historical view](../screenshots/old-view.png)\n')
        report = workspace.check_documents(self.materials, require_images=True)
        self.assertEqual(report['image_slots'], [
            {'path': 'human/renders/P01-final.png', 'present': True},
            {'path': 'human/screenshots/view.png', 'present': True}])
        self.assertEqual(report['images_supplied'], 2)
        self.assertEqual(report['screenshots_supplied'], 1)
        self.assertEqual(historical.read_text(encoding='utf-8'), 'historical screenshot fixture')
        self.assertEqual((self.materials / 'human/renders/P01-mo.png').read_text(encoding='utf-8'),
                         'image fixture')

    def test_step_headings_and_legacy_steps_are_counted_with_toc_links(self):
        self.write('human/SOP.md', '# Tutorial\n\n[Install](#step-01)\n'
                   '[Import](#step-02)\n\n<a id="step-01"></a>\n'
                   '### 1. 安装插件\n\nOpen preferences.\n\n'
                   '<a id="step-02"></a>\n### 2. 导入分子\n\nChoose a file.\n')
        self.write('human/topics/01-example.md', '# Example\n\n1. Legacy operation.\n')
        report = workspace.check_documents(self.materials)
        self.assertEqual(report['numbered_operations'], 3)
        self.assertEqual(report['links'], 2)

    def test_source_hash_fields_and_commands_are_valid_tutorial_inputs(self):
        self.write('human/topics/01-example.md',
                   '# Source declaration\n\n```json\n'
                   '{"files": {"tensor": {"path": "AICD.txt", '
                   '"sha256": "<张量文件 SHA-256>"}}}\n```\n\n'
                   '用 `Get-FileHash -Algorithm SHA256 -LiteralPath .\\AICD.txt` '
                   '取得哈希并填写来源声明。\n')
        report = workspace.check_documents(self.materials)
        self.assertEqual(report['human_execution'], 'Not Run')

    def test_source_hashes_do_not_exempt_technical_acceptance_workflows(self):
        for instruction in ('填写校验结果', '签署验收表', 'RECORD-TEMPLATE',
                            'Passed', 'Failed', 'Not Run'):
            with self.subTest(instruction=instruction):
                self.write('human/topics/01-example.md',
                           '# Source declaration\n\n`sha256` / `Get-FileHash`\n\n'
                           '<details>\n<summary>记录</summary>\n\n'
                           f'{instruction}\n\n</details>\n')
                with self.assertRaisesRegex(ValueError, 'technical result workflow'):
                    workspace.check_documents(self.materials)

    def test_all_episode_guides_can_link_to_course_screenshots(self):
        self.supply_images()
        episodes = 'B01 B02 B03 B04 A01 A02 A03 A04 A05 A06 A07 A08 S01 S02 S03 S04 S05 S06'.split()
        for episode in episodes:
            self.write(f'human/lessons/{episode}.md', f'# {episode}\n\n![View](../screenshots/view.png)\n')
        report = workspace.check_documents(self.materials, require_images=True)
        self.assertEqual(report['markdown_files'], 2 + len(episodes))
        self.assertEqual(report['images_supplied'], 2)
        self.assertEqual(report['links'], 4 + len(episodes))

    def test_b01_can_quote_the_addon_diagnostic_status(self):
        diagnostic = '运行科学环境检查，七项模块均显示 `Passed` 后即可继续。\n'
        screenshot = '../screenshots/course-B01-runtime-check-passed.png'
        self.write('human/screenshots/course-B01-runtime-check-passed.png', 'image fixture')
        diagnostic += f'![诊断通过]({screenshot})\n'
        self.write('human/lessons/B01.md', diagnostic)
        workspace.check_documents(self.materials)
        for workflow in ('验收结果：`Passed`', '| 复核 | 七项模块均显示 `Passed` |',
                         '填写验收结果并签署。', 'RECORD-TEMPLATE', 'Not Run',
                         f'![验收：Passed]({screenshot})'):
            with self.subTest(workflow=workflow):
                self.write('human/lessons/B01.md', diagnostic + workflow)
                with self.assertRaisesRegex(ValueError, 'technical result workflow'):
                    workspace.check_documents(self.materials)
        self.write('human/lessons/B01.md', diagnostic)
        self.write('human/lessons/B02.md', diagnostic)
        with self.assertRaisesRegex(ValueError, 'technical result workflow'):
            workspace.check_documents(self.materials)

    def test_missing_images_are_preparation_placeholders_but_fail_strict_gate(self):
        report = workspace.check_documents(self.materials)
        self.assertEqual(report['images_supplied'], 0)
        self.assertEqual(report['images_missing'], ['human/renders/P01-mo.png', 'human/screenshots/view.png'])
        self.assertFalse(report['require_images'])
        with self.assertRaisesRegex(FileNotFoundError, 'Missing required tutorial images:.*P01-mo.png'):
            workspace.check_documents(self.materials, require_images=True)
        self.supply_images()
        (self.materials / 'human/screenshots/view.png').unlink()
        with self.assertRaisesRegex(FileNotFoundError, 'human/screenshots/view.png'):
            workspace.check_documents(self.materials, require_images=True)

    def test_native_spectrum_svg_is_a_portable_tutorial_image(self):
        sop = self.materials / 'human/SOP.md'
        self.write('human/SOP.md', sop.read_text(encoding='utf-8')
                   + '\n![Spectrum](renders/spectrum-passed.svg)\n')
        self.write('human/renders/spectrum-passed.svg',
                   '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"/>')
        report = workspace.check_documents(self.materials)
        self.assertIn({'path': 'human/renders/spectrum-passed.svg', 'present': True},
                      report['image_slots'])

    def test_work_reference_is_rejected_even_when_image_exists(self):
        self.write('work/human/P01/P01-mo.png', 'user render')
        self.write('human/SOP.md', '![Render](../work/human/P01/P01-mo.png)\n')
        with self.assertRaisesRegex(ValueError, 'Link leaves public package'):
            workspace.check_documents(self.materials)

    def test_image_must_use_a_supported_name_in_human_asset_directories(self):
        for link in ('../shared/data/public/image.png', 'topics/image.png', 'renders/image.html'):
            with self.subTest(link=link):
                self.write('human/SOP.md', f'![Image]({link})\n')
                with self.assertRaisesRegex(ValueError, 'Unsupported tutorial image path'):
                    workspace.check_documents(self.materials)

    def test_unknown_and_scientific_work_files_are_rejected_without_changes(self):
        for relative in ('human/user.blend', 'human/user.blend1', 'human/metadata.json',
                         'human/results.csv', 'human/source.cube', 'human/notes.txt',
                         'human/extra.md', 'human/screenshots/export.csv',
                         'human/renders/project.blend', 'human/lessons/A09.md', 'human/lessons/B05.md',
                         'human/lessons/S07.md', 'human/lessons/b01.md', 'human/lessons/S01.MD',
                         'human/lessons/README.md', 'human/lessons/.gitkeep'):
            with self.subTest(relative=relative):
                path = self.write(relative, 'user-owned bytes')
                try:
                    with self.assertRaisesRegex(ValueError, 'Unexpected human resource'):
                        workspace.check_documents(self.materials)
                    self.assertEqual(path.read_text(encoding='utf-8'), 'user-owned bytes')
                finally:
                    path.unlink()

    def test_extra_directories_are_rejected_including_empty_project_data(self):
        for relative in ('human/project.qcdata', 'human/exports', 'human/P01',
                         'human/screenshots/project.qcdata', 'human/renders/extra', 'human/lessons/old'):
            with self.subTest(relative=relative):
                path = self.materials / relative
                path.mkdir(parents=True)
                try:
                    with self.assertRaisesRegex(ValueError, 'Unexpected human directory'):
                        workspace.check_documents(self.materials)
                    self.assertTrue(path.is_dir())
                finally:
                    path.rmdir()

    def test_unreferenced_image_is_rejected_instead_of_silently_dropped(self):
        path = self.write('human/renders/unknown.png', 'user-owned image')
        with self.assertRaisesRegex(ValueError, 'Unreferenced human images: renders/unknown.png'):
            workspace.check_documents(self.materials)
        self.assertEqual(path.read_text(encoding='utf-8'), 'user-owned image')

    def test_asset_directory_gitkeep_files_are_valid_preparation_placeholders(self):
        self.write('human/screenshots/.gitkeep', '')
        self.write('human/renders/.gitkeep', '')
        report = workspace.check_documents(self.materials)
        self.assertEqual(report['images_supplied'], 0)
        self.assertEqual(len(report['image_slots']), 2)

    def test_public_copy_is_not_created_when_document_gate_fails(self):
        self.write('agent/current-install.json', json.dumps({'sha256': 'candidate-fixture'}))
        for name, options in (('work-file', []), ('missing-images', ['--require-images'])):
            with self.subTest(gate=name):
                report_path = self.materials / f'agent/reports/{name}.json'
                detached = self.materials / f'work/{name}'
                extra = self.write('human/user.blend', 'user-owned project') if name == 'work-file' else None
                argv = ['verify_workspace.py', '--root', str(self.materials.parent),
                        '--report', str(report_path), '--portable-dir', str(detached), *options]
                # Isolate installer/input identity and Git from the copy-order unit test.
                with mock.patch.object(workspace, 'check_materials', return_value={}), \
                        mock.patch.object(workspace.subprocess, 'check_output', return_value='fixture-commit\n'), \
                        mock.patch('sys.argv', argv):
                    with self.assertRaises((ValueError, FileNotFoundError)):
                        workspace.main()
                self.assertFalse(detached.exists())
                report = json.loads(report_path.read_text(encoding='utf-8'))
                self.assertEqual(report['status'], 'Failed')
                self.assertIn('Unexpected human resource' if extra else 'Missing required tutorial images',
                              report['error'])
                if extra is not None:
                    self.assertEqual(extra.read_text(encoding='utf-8'), 'user-owned project')
                    extra.unlink()


if __name__ == '__main__':
    unittest.main()
