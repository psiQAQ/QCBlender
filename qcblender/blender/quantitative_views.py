"""Display complete external fields using the existing native mapping graph."""
import json


def paired_analysis_view(directory, data, parent):
    import numpy as np
    from .native_volume import check_field_cache
    from .views import field_view
    from .scalars import add_mapping
    from .graph import view_modifier
    from .node_identity import socket_name
    for field in data.metadata['fields']:
        check_field_cache(directory, field)
    geometry = field_view(directory, parent, 0)
    color = field_view(directory, parent, 1)
    color.hide_set(True)
    color.hide_render = True
    field = data.metadata['fields'][1]
    values = data.arrays[field['array']][data.arrays[field['valid_mask']]]
    if not len(values):
        raise ValueError('The declared field domain contains no valid color samples')
    minimum, maximum = float(np.min(values)), float(np.max(values))
    if maximum <= minimum:
        maximum = minimum + max(1e-8, abs(minimum) * 1e-6)
    geometry['qc_analysis'] = json.dumps(data.metadata['analysis'])
    add_mapping(geometry, color, minimum, maximum)
    modifier = view_modifier(geometry)
    threshold = next((s for s in modifier.node_group.interface.items_tree if s.item_type == 'SOCKET'
                      and s.in_out == 'INPUT' and socket_name(s) == 'Isovalue'), None)
    if threshold:
        modifier[threshold.identifier] = .001 if data.metadata['analysis']['kind'] == 'ALIE' else .5
    geometry.update_tag()
    return geometry, color
