"""Independent display copies for discrete source-step rendering."""
from contextlib import contextmanager

import bpy


@contextmanager
def independent_display_scene(scene):
    """Copy mutable display data and remap internal IDs; Dataset paths stay read-only.

    Collection copies preserve render exclusions. Mesh sharing inside the copy
    (the controlled vdW shell) is retained, without sharing with the input scene.
    """
    output = scene.copy()
    objects, collections, data, trees = {}, {}, {}, {}
    old_window_scene = bpy.context.window.scene if bpy.context.window else None
    old_frame, old_subframe = scene.frame_current, scene.frame_subframe
    try:
        for obj in scene.objects:
            duplicate = obj.copy()
            objects[obj] = duplicate
            if obj.data is not None:
                if obj.data not in data:
                    data[obj.data] = obj.data.copy()
                duplicate.data = data[obj.data]

        def copy_tree(tree):
            if tree in trees:
                return trees[tree]
            duplicate = tree.copy()
            trees[tree] = duplicate
            for node in duplicate.nodes:
                if node.type == 'GROUP' and node.node_tree:
                    node.node_tree = copy_tree(node.node_tree)
                for socket in node.inputs:
                    value = getattr(socket, 'default_value', None)
                    if isinstance(value, bpy.types.Object) and value in objects:
                        socket.default_value = objects[value]
            return duplicate

        def copy_collection(collection):
            if collection in collections:
                return collections[collection]
            duplicate = collection.copy()
            collections[collection] = duplicate
            for obj in tuple(duplicate.objects):
                duplicate.objects.unlink(obj)
                duplicate.objects.link(objects[obj])
            for child in tuple(duplicate.children):
                duplicate.children.unlink(child)
                duplicate.children.link(copy_collection(child))
            return duplicate

        for obj in tuple(output.collection.objects):
            output.collection.objects.unlink(obj)
            output.collection.objects.link(objects[obj])
        for child in tuple(output.collection.children):
            output.collection.children.unlink(child)
            output.collection.children.link(copy_collection(child))
        for original, duplicate in objects.items():
            duplicate.parent = objects.get(original.parent)
            duplicate.matrix_world = original.matrix_world.copy()
            if original.instance_collection in collections:
                duplicate.instance_collection = collections[original.instance_collection]
            for key in duplicate.keys():
                value = duplicate[key]
                if isinstance(value, bpy.types.Object) and value in objects:
                    duplicate[key] = objects[value]
                elif isinstance(value, str) and key in ('qc_projection_reference', 'qc_contour_child'):
                    linked = bpy.data.objects.get(value)
                    if linked in objects:
                        duplicate[key] = objects[linked].name
            if hasattr(duplicate, 'qc_settings'):
                for name in ('spectrum', 'volume', 'association_reference'):
                    value = getattr(original.qc_settings, name)
                    if value in objects:
                        setattr(duplicate.qc_settings, name, objects[value])
            for modifier in duplicate.modifiers:
                if modifier.type == 'NODES' and modifier.node_group:
                    modifier.node_group = copy_tree(modifier.node_group)
                for key in modifier.keys():
                    value = modifier[key]
                    if isinstance(value, bpy.types.Object) and value in objects:
                        modifier[key] = objects[value]
            for constraint in duplicate.constraints:
                value = getattr(constraint, 'target', None)
                if value in objects:
                    constraint.target = objects[value]
        # Preserve per-view-layer visibility, including excluded nested collections.
        def layer_flags(source, target):
            target.exclude, target.hide_viewport = source.exclude, source.hide_viewport
            target.holdout, target.indirect_only = source.holdout, source.indirect_only
            by_collection = {c.collection: c for c in target.children}
            for child in source.children:
                copied = by_collection.get(collections.get(child.collection))
                if copied:
                    layer_flags(child, copied)
        for source_layer, target_layer in zip(scene.view_layers, output.view_layers):
            layer_flags(source_layer.layer_collection, target_layer.layer_collection)
            for original, duplicate in objects.items():
                if original.name in source_layer.objects and duplicate.name in target_layer.objects:
                    duplicate.hide_set(original.hide_get(view_layer=source_layer), view_layer=target_layer)
        output.camera = objects.get(scene.camera)
        if output.camera:
            evaluated = scene.camera.evaluated_get(bpy.context.evaluated_depsgraph_get())
            output.camera.animation_data_clear()
            output.camera.data.animation_data_clear()
            output.camera.constraints.clear()
            output.camera.parent = None
            output.camera.matrix_world = evaluated.matrix_world.copy()
        if hasattr(output, 'qc_analysis'):
            output.qc_analysis.bound = objects.get(scene.qc_analysis.bound)
        if bpy.context.window:
            bpy.context.window.scene = output
        with bpy.context.temp_override(scene=output, view_layer=output.view_layers[0]):
            bpy.context.view_layer.update()
            yield output, objects
    finally:
        if bpy.context.window and old_window_scene is not None:
            bpy.context.window.scene = old_window_scene
        bpy.data.scenes.remove(output)
        for duplicate in objects.values():
            bpy.data.objects.remove(duplicate, do_unlink=True)
        for duplicate in collections.values():
            bpy.data.collections.remove(duplicate)
        for duplicate in trees.values():
            bpy.data.node_groups.remove(duplicate, do_unlink=True)
        for duplicate in data.values():
            if duplicate.users == 0:
                for name in ('meshes', 'curves', 'cameras', 'lights', 'volumes', 'metaballs'):
                    container = getattr(bpy.data, name)
                    if duplicate.name in container and container.get(duplicate.name) == duplicate:
                        container.remove(duplicate)
                        break
        scene.frame_set(old_frame, subframe=old_subframe)
