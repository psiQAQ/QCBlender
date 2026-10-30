"""Read a bound atom view's real calculation geometry on explicit operations."""
import bpy

from ..data import load_dataset
from ..geometry import scientific_geometry
from .source_browser import read_metadata


def writable_atom_mesh(obj):
    """Allow the owner's controlled vdW shell, but no other shared mesh users."""
    if obj.data.users == 1:
        return
    users = [item for item in bpy.data.objects if item.type == 'MESH' and item.data == obj.data]
    if obj.data.users != len(users) or obj not in users:
        raise ValueError('Atom edits require an independent mesh or its controlled vdW shell')
    for item in users:
        if item == obj:
            continue
        if (item.parent != obj or item.get('qc_view_kind') != 'vdw_shell'
                or item.get('qc_source_sha256') != obj.get('qc_source_sha256')
                or len(item.modifiers) != 1 or item.modifiers[0].type != 'NODES'
                or not item.modifiers[0].node_group or item.modifiers[0].node_group.get('qc_vdw_shell') != 1):
            raise ValueError('Atom edits require an independent mesh or its controlled vdW shell')


def current_geometry(obj, data=None):
    """Return (positions in source angstrom, provenance); never evaluated geometry."""
    if obj is None or obj.type != 'MESH' or obj.get('qc_view_kind') != 'atoms' or obj.mode != 'OBJECT':
        raise ValueError('Select a QC atom view in Object mode')
    metadata = read_metadata(obj)
    # read_metadata adds this UI count from the array manifest; it is not scientific metadata.
    metadata.pop('_atom_count', None)
    if data is None:
        data = load_dataset(bpy.path.abspath(obj['qc_dataset']))
    if (data.metadata != metadata or obj.get('qc_source_sha256') != metadata['source']['sha256']
            or obj.get('qc_source_job', -1) != metadata.get('selected_job', -1)):
        raise ValueError('Atom view source identity differs from its Dataset')
    numbers = data.arrays['atomic_numbers'].tolist()
    if len(obj.data.vertices) != len(numbers):
        raise ValueError('Atom mesh no longer matches the source calculation')
    for name, expected in (('qc_atom_id', list(range(len(numbers)))), ('qc_atomic_number', numbers)):
        attr = obj.data.attributes.get(name)
        if (attr is None or attr.domain != 'POINT' or attr.data_type != 'INT'
                or [value.value for value in attr.data] != expected):
            raise ValueError('Atom identities or ordering changed: ' + name)
    optimization = obj.get('qc_optimization_step')
    irc = bool(obj.get('qc_irc'))
    frame = obj.get('qc_trajectory_frame')
    if sum((optimization is not None, irc, frame is not None)) > 1:
        raise ValueError('Atom view has conflicting trajectory identities')
    if data.metadata.get('trajectory') and frame is None:
        raise ValueError('XYZ atom view is missing its current frame identity')
    kind = 'trajectory' if frame is not None else 'optimization' if optimization is not None else 'irc' if irc else 'source'
    step = frame if kind == 'trajectory' else optimization if kind == 'optimization' else obj.get('qc_irc_step') if irc else None
    positions, record = scientific_geometry(data, kind, step)
    record['dataset_sha256'] = obj['qc_dataset_sha256']
    return positions, record
