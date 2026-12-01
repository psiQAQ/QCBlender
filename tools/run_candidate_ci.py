"""Run serial native qualification, then assemble the exact public candidate."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.candidate_artifacts import REQUIRED_REPORTS, assemble
from tools.package_identity import extension_filename, extension_manifest, file_record, source_identity


def run_command(name, command, *, root, env, output, commands):
    """Keep command evidence and timings on success, nonzero exit and launch failure."""
    log = output / 'logs' / (name + '.log')
    command = [str(value) for value in command]
    started_at = datetime.now(timezone.utc).isoformat()
    started = perf_counter()
    exit_code = None
    print(f'Starting {name}', flush=True)
    try:
        with log.open('wb') as stream:
            process = subprocess.run(command, cwd=root, env=env, stdout=stream, stderr=subprocess.STDOUT)
        exit_code = process.returncode
    finally:
        elapsed = round(perf_counter() - started, 3)
        commands.append(dict(name=name, command=command, exit_code=exit_code,
                             started_at=started_at, completed_at=datetime.now(timezone.utc).isoformat(),
                             elapsed_seconds=elapsed, log=log.relative_to(output).as_posix(),
                             log_sha256=file_record(log)['sha256']))
        (output / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n', encoding='utf-8')
        print(f'Finished {name}: {elapsed:.3f}s, exit_code={exit_code}', flush=True)
        if summary := env.get('GITHUB_STEP_SUMMARY'):
            with open(summary, 'a', encoding='utf-8') as stream:
                if len(commands) == 1:
                    stream.write('### Candidate command timings\n\n| Command | Seconds | Exit code |\n| --- | ---: | --- |\n')
                stream.write(f'| {name} | {elapsed:.3f} | {exit_code} |\n')
    if exit_code:
        raise RuntimeError(f'{name} failed with exit code {exit_code}; see {log}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--blender', type=Path, required=True)
    parser.add_argument('--site', type=Path, default=ROOT / 'modules/science')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'outputs/candidate-ci')
    parser.add_argument('--work-dir', type=Path, help='Temporary profiles and installed environments; defaults to .tmp/runs/candidate-ci/<run-id>')
    parser.add_argument('--run-id', type=int, required=True)
    parser.add_argument('--channel', choices=('alpha', 'preview'), default='alpha')
    media_source = parser.add_mutually_exclusive_group()
    media_source.add_argument('--tutorial-media-root', type=Path)
    media_source.add_argument('--approved-tutorial-zip', type=Path)
    args = parser.parse_args()
    commit, _ = source_identity()
    # Fail before native builds if any required public tutorial input is unresolved.
    from tools.tutorial_bundle import inventory, media_members
    inventory(ROOT)
    media = media_members(ROOT, extension_manifest()['version'])
    if bool(media) != (args.tutorial_media_root is not None or args.approved_tutorial_zip is not None):
        raise ValueError('The final tutorial media manifest and one approved media source must be supplied together')
    import numpy as np
    lock = json.loads((ROOT / 'dependencies.lock.json').read_text(encoding='utf-8'))
    if '.'.join(str(v) for v in sys.version_info[:2]) != lock['target']['python'] or np.__version__ != lock['host_provided']['numpy']:
        raise RuntimeError('Run candidate qualification with the locked Blender Python and host NumPy')
    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    work = (args.work_dir or ROOT / '.tmp/runs/candidate-ci' / str(args.run_id)).resolve()
    work.mkdir(parents=True, exist_ok=False)
    reports, logs = out / 'reports', out / 'logs'
    reports.mkdir()
    logs.mkdir()
    env = os.environ.copy()
    profile = work / 'profile'
    for key, path in {
            'BLENDER_USER_RESOURCES': profile, 'BLENDER_USER_CONFIG': profile / 'config',
            'BLENDER_USER_EXTENSIONS': profile / 'extensions', 'BLENDER_USER_DATAFILES': profile / 'datafiles',
            'BLENDER_USER_CACHE': work / 'cache', 'TEMP': work / 'process-temp', 'TMP': work / 'process-temp'}.items():
        path.mkdir(parents=True, exist_ok=True)
        env[key] = str(path)
    env.update(PYTHONNOUSERSITE='1', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
    env.pop('PYTHONPATH', None)
    commands = []

    def run(name, command):
        run_command(name, command, root=ROOT, env=env, output=out, commands=commands)

    def fresh_report(source, name, candidate=None):
        data = json.loads(Path(source).read_text(encoding='utf-8'))
        if data.get('status') != 'Passed' or data.get('source_commit') != commit:
            raise ValueError(name + ': missing current Passed report')
        if candidate is not None:
            if data.get('candidate_sha256') not in (None, candidate):
                raise ValueError(name + ': mismatched candidate report')
            data['candidate_sha256'] = candidate
        (reports / (name + '.json')).write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
        return data

    def native(name, scripts, script_args=(), blend=None):
        command = [args.blender, '--background']
        command.extend([blend] if blend else ['--factory-startup'])
        command.extend(['--offline-mode', '--disable-autoexec', '--python-exit-code', '1'])
        for script in scripts:
            command.extend(['--python', ROOT / 'tools' / script])
        if script_args:
            command.extend(['--', *script_args])
        run(name, command)

    run('stdlib', [sys.executable, '-I', '-S', '-B', ROOT / 'tools/run_stdlib_tests.py',
                   '--output', reports / 'stdlib.json'])
    run('public-science', [sys.executable, '-I', '-B', ROOT / 'tools/run_science_tests.py',
                           '--site', args.site, '--suite', 'public-core', '--output', reports / 'public-science.json'])
    run('build-extension', [sys.executable, '-B', ROOT / 'tools/build_extension.py',
                            '--blender', args.blender, '--output-dir', out / 'dist'])
    candidate = out / 'dist' / extension_filename()
    candidate_sha = file_record(candidate)['sha256']
    helper_report = reports / 'node-helpers.json'
    native('node-helpers', ['verify_node_helpers.py'], ['--report', helper_report])
    fresh_report(helper_report, 'node-helpers')
    assets_report = reports / 'node-assets.json'
    # Moved projects contain two 64-character hashes in a single Windows path.
    qa = work / 'qa'
    native('extension-install', ['verify_extension.py'],
           ['--candidate', candidate, '--output-dir', qa])
    initial = fresh_report(qa / 'extension.json', 'extension-install', candidate_sha)
    native('node-assets', ['verify_node_assets.py'], ['--report', assets_report], qa / 'mo8.blend')
    fresh_report(assets_report, 'node-assets', candidate_sha)
    native('cold-original', ['verify_extension.py'],
           ['--candidate', candidate, '--output-dir', qa, '--reopen'], qa / 'mo8.blend')
    fresh_report(qa / 'extension.json', 'cold-original', candidate_sha)
    native('cold-moved', ['verify_extension.py'],
           ['--candidate', candidate, '--output-dir', qa, '--reopen'], initial['relocated_blend'])
    fresh_report(qa / 'extension.json', 'cold-moved', candidate_sha)
    reproduction = out / 'public-reproduction'
    reproduction_report = reports / 'reproduction.json'
    native('public-reproduction', ['verify_alpha_workflow.py'],
           ['--candidate', candidate, '--output-dir', reproduction, '--report', reproduction_report])
    first_reproduction = json.loads(reproduction_report.read_text(encoding='utf-8'))
    native('public-reproduction-cold', ['verify_alpha_workflow.py'],
           ['--candidate', candidate, '--output-dir', reproduction, '--report', reproduction_report, '--reopen'],
           first_reproduction['moved_blend'])
    tutorial = out / 'dist' / ('qcblender-tutorial-' + extension_filename().removeprefix('qcblender-'))
    tutorial_command = [sys.executable, '-B', ROOT / 'tools/tutorial_bundle.py', '--output', tutorial,
                        '--stage', work / '教程材料', '--report', reports / 'tutorial.json']
    if args.tutorial_media_root is not None:
        tutorial_command.extend(['--media-root', args.tutorial_media_root.resolve(strict=True)])
    if args.approved_tutorial_zip is not None:
        tutorial_command.extend(['--approved-zip', args.approved_tutorial_zip.resolve(strict=True)])
    run('tutorial', tutorial_command)
    repository_index = out / 'dist/index.json'
    run('repository-index', [sys.executable, '-B', ROOT / 'tools/repository_index.py',
                             '--blender', args.blender, '--candidate', candidate,
                             '--output', repository_index, '--scan-dir', work / 'repository-scan'])
    run('sample-package', [sys.executable, '-B', ROOT / 'tools/candidate_artifacts.py', 'check-samples',
                           '--output', reports / 'sample-package.json'])
    index = dict(candidate_sha256=candidate_sha, source_commit=commit, checks={})
    for name in REQUIRED_REPORTS:
        if name != 'qualification':
            record = file_record(reports / (name + '.json'), out)
            index['checks'][name] = dict(path=record['path'], sha256=record['sha256'], candidate_sha256=candidate_sha)
    index_path = out / 'evidence-index.json'
    index_path.write_text(json.dumps(index, indent=2) + '\n', encoding='utf-8')
    installed = profile / 'extensions/user_default/qcblender'
    run('qualification', [sys.executable, '-B', ROOT / 'tools/qualify_package.py', '--candidate', candidate,
                          '--evidence-index', index_path, '--installed-dir', installed,
                          '--output', reports / 'qualification.json'])
    result = assemble(candidate, None,
                      reproduction, reports, out / 'artifact', args.run_id, args.channel,
                      tutorial=tutorial, repository_index=repository_index)
    print(result['artifact_name'])


if __name__ == '__main__':
    main()
