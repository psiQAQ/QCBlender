"""Linked selection assertions in an owned Blender session, using real inputs."""
import json
from pathlib import Path
from types import SimpleNamespace

import bpy
import numpy as np


def check_linked_analysis(context, input_root, output):
    from qcblender.data import save_dataset, load_dataset
    from qcblender.readers import read_source
    from qcblender.blender import scientific_results as results
    from qcblender.blender.analysis_overlay import prepare_model, display_atoms, QCBLENDER_OT_analysis_overlay
    from qcblender.blender.linked_selection import choose, selected_atoms
    from qcblender.blender.views import atom_view
    from qcblender.blender.irc import cache_step
    from qcblender.irc import import_irc
    input_root, output = Path(input_root), Path(output)
    output.mkdir(parents=True, exist_ok=True)
    data = read_source(input_root / 'gaussian-v2/P02/water_neutral_nbo_opt_freq.log', job_index=1)
    save_dataset(data, output / 'modes')
    atom = atom_view(output / 'modes')
    context.view_layer.objects.active = atom
    atom.select_set(True)
    context.scene.qc_analysis.bound = atom
    context.scene.qc_analysis.kind = 'IR'
    results.refresh(atom)
    model = prepare_model(context.scene)
    row = model['records'][-1]
    choose(context, atom, row['table'], row['row'])
    assert atom.qc_settings.active_mode == row['target']['mode_index']
    assert atom.qc_results.selected == row['row']
    atom.qc_settings.active_mode = 0
    assert atom.qc_results.selected == model['records'][0]['row']
    context.scene.qc_analysis.kind = 'RAMAN'
    probe = SimpleNamespace(_closed=False, _signature=None, _hover='old IR intensity', _picking=False,
        _scene=context.scene, _viewport=SimpleNamespace(validate=lambda: None,
        window=SimpleNamespace(scene=context.scene), area=SimpleNamespace(tag_redraw=lambda: None)))
    assert QCBLENDER_OT_analysis_overlay.modal(probe, context, SimpleNamespace(type='TIMER')) == {'PASS_THROUGH'}
    assert probe._hover == '' and probe._error == '', 'Changing plots retained stale source readout'
    raman = prepare_model(context.scene)
    assert len(raman['records']) == len(model['records'])
    before = {key: value.copy() for key, value in data.arrays.items()}
    charge = next(table for table in results.tables(atom) if table['id'].startswith('native:charge:'))
    atom.qc_results.table = charge['id']
    atom.qc_results.descending = True
    context.scene.qc_analysis.kind = 'ATOMS'
    model = prepare_model(context.scene)
    row = model['records'][-1]
    choose(context, atom, row['table'], row['row'])
    assert selected_atoms(atom) == row['target']['atoms']
    positions, radii, visible = display_atoms(atom, context.scene)
    assert len(positions) == len(data.arrays['atomic_numbers']) and radii.min() > 0 and visible.all()
    other = model['records'][0]
    choose(context, atom, other['table'], other['row'], extend=True)
    assert set(selected_atoms(atom)) == set(row['target']['atoms'] + other['target']['atoms'])
    choose(context, atom, other['table'], other['row'], extend=True)
    assert selected_atoms(atom) == row['target']['atoms']
    saved = atom['qc_source_sha256']
    atom['qc_source_sha256'] = 'f' * 64
    try:
        choose(context, atom, row['table'], row['row'])
    except ValueError:
        pass
    else:
        raise AssertionError('Mismatched source selection was accepted')
    atom['qc_source_sha256'] = saved
    for key, value in load_dataset(output / 'modes').arrays.items():
        np.testing.assert_array_equal(value, before[key])
    path = import_irc(input_root / 'P04/steps.csv')
    save_dataset(path, output / 'irc')
    root = atom_view(output / 'irc')
    root['qc_irc'], root['qc_irc_step'] = True, 1
    cache_step(root, path, 1)
    context.view_layer.objects.active = root
    context.scene.qc_analysis.bound = root
    context.scene.qc_analysis.kind = 'IRC'
    results.refresh(root)
    results._tables[results.binding_key(root)] = results.result_sets(path)
    model = prepare_model(context.scene)
    choose(context, root, 'native:irc', '3')
    assert root['qc_irc_step'] == 3
    np.testing.assert_allclose([v.co[:] for v in root.data.vertices], path.arrays['irc_positions'][2], atol=1e-6)
    assert bpy.ops.qcblender.irc_step(direction='PREV') == {'FINISHED'}
    assert root.qc_results.selected == '2'
    assert bpy.ops.qcblender.irc_step(direction='GOTO', step=1) == {'FINISHED'}
    assert root.qc_results.selected == '1'
    assert model['plots'][0]['ranges'] == prepare_model(context.scene)['plots'][0]['ranges']
    report = dict(status='Passed', gaussian_modes=len(raman['records']), atom_selection='Passed',
        source_mismatch='Passed', irc_previous_and_goto='Passed', source_arrays_unchanged=True,
        changed_plot_clears_hover='Passed',
        atom_object=atom.name, irc_object=root.name)
    (output / 'selection.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    return report
