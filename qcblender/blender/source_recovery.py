"""Grouped source health diagnostics using existing identity-preserving recovery."""
import json
import textwrap

import bpy
from bpy.props import StringProperty

from ..i18n import iface, ui_layout


class QCBLENDER_OT_check_project_sources(bpy.types.Operator):
    bl_idname = 'qcblender.check_project_sources'
    bl_label = 'Check Project Sources'
    bl_description = 'Check the datasets, attached scientific evidence and field cache files used by objects in the current scene'
    def execute(self, context):
        from ..data import load_dataset
        from ..evidence import evidence_assets
        from .source_browser import binding_key, read_metadata
        from .native_volume import check_field_cache
        groups = {}
        for obj in context.scene.objects:
            if not obj.get('qc_dataset'):
                continue
            key = binding_key(obj)
            if key not in groups:
                record = dict(source=obj.get('qc_source_filename', 'Unknown source'), objects=[],
                              path=key[0], manifest_sha256=key[1], status='Passed', reason='')
                groups[key] = record
                try:
                    read_metadata(obj)
                    data = load_dataset(key[0])
                    evidence_assets(data, key[0])
                    for field in data.metadata.get('fields', []):
                        check_field_cache(key[0], field)
                except (ValueError, OSError, KeyError, MemoryError, RuntimeError) as error:
                    record.update(status='Failed', reason=str(error))
            groups[key]['objects'].append(obj.name)
        context.scene['qc_source_recovery'] = json.dumps(list(groups.values()), ensure_ascii=False)
        return {'FINISHED'}


class QCBLENDER_OT_recovery_target(bpy.types.Operator):
    bl_idname = 'qcblender.recovery_target'
    bl_label = 'Select Affected Object'
    bl_description = 'Reveal and select the object listed in the source check so its dataset binding can be inspected or recovered'
    object_name: StringProperty()
    def execute(self, context):
        obj = context.scene.objects.get(self.object_name)
        if obj is None:
            self.report({'ERROR'}, 'The affected object no longer exists; check sources again')
            return {'CANCELLED'}
        bpy.ops.object.select_all(action='DESELECT')
        obj.hide_set(False)
        obj.select_set(True)
        context.view_layer.objects.active = obj
        return {'FINISHED'}


class QCBLENDER_PT_source_recovery(bpy.types.Panel):
    bl_label = 'Project Source Recovery'
    bl_idname = 'QCBLENDER_PT_source_recovery'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'QCBlender'
    bl_options = {'DEFAULT_CLOSED'}
    def draw(self, context):
        layout = ui_layout(self.layout)
        layout.operator('qcblender.check_project_sources')
        records = json.loads(context.scene.get('qc_source_recovery', '[]'))
        width = max(18, int(context.region.width / 8))
        for record in records:
            box = layout.box()
            box.label(text=iface('Source status: {status}', status=record['status']))
            for line in textwrap.wrap(record['source'], width=width):
                box.label(text=line)
            box.label(text=iface('Affected objects: {count}', count=len(record['objects'])))
            if record['reason']:
                for line in textwrap.wrap(record['reason'], width=width):
                    box.label(text=line)
            button = box.operator('qcblender.recovery_target', text=', '.join(record['objects'][:3]))
            button.object_name = record['objects'][0]
        if context.object and context.object.get('qc_dataset'):
            layout.operator('qcblender.relocate_dataset')
            layout.operator('qcblender.rebuild_cache')
