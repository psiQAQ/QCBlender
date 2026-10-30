"""Keep the contour timer's implicit hide operations in the current view layer."""
import ast
from pathlib import Path
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]


def load_function(path, name, namespace):
    tree = ast.parse(path.read_text(encoding='utf-8'))
    function = next(node for node in tree.body
                    if isinstance(node, ast.FunctionDef) and node.name == name)
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(path), 'exec'), namespace)
    return namespace[name]


class ChartObject(dict):
    def __init__(self, name, context, **properties):
        super().__init__(properties)
        self.name = name
        self.context = context
        self.children = []
        self.hide_render = False
        self.hidden = False

    def hide_get(self):
        return self.hidden

    def hide_set(self, hidden):
        if not any(obj is self for obj in self.context.view_layer.objects):
            raise RuntimeError(f"Object '{self.name}' is not in View Layer 'ViewLayer'")
        self.hidden = hidden


class ContourWatchScopeTests(unittest.TestCase):
    def setUp(self):
        self.context = SimpleNamespace(view_layer=SimpleNamespace(objects=[]))
        self.charts = []
        self.labels = []
        for name in ('current', 'other-scene'):
            chart = ChartObject(name, self.context, qc_view_kind='analysis', qc_result_pin=True)
            label = ChartObject(name + '-label', self.context,
                                qc_result_label=True, qc_layer_restore_viewport=True)
            chart.children.append(label)
            self.charts.append(chart)
            self.labels.append(label)
        self.context.view_layer.objects = [self.charts[0], self.labels[0]]
        bpy = SimpleNamespace(context=self.context,
                              data=SimpleNamespace(objects=[*self.charts, *self.labels]))
        namespace = {'bpy': bpy, '__package__': 'qcblender.blender'}
        self.watch = load_function(ROOT / 'qcblender/blender/charts.py', '_watch_contours', namespace)
        layers = ModuleType('qcblender.blender.layers')
        layers.sync_chart_children = load_function(
            ROOT / 'qcblender/blender/layers.py', 'sync_chart_children', {})
        self.modules = patch.dict('sys.modules', {'qcblender.blender.layers': layers})
        self.modules.start()
        self.addCleanup(self.modules.stop)

    def test_timer_updates_current_labels_without_touching_other_scene(self):
        self.assertEqual(self.watch(), .5)
        self.assertTrue(self.labels[0].hidden)
        self.assertNotIn('qc_layer_restore_viewport', self.labels[0])
        self.assertFalse(self.labels[1].hidden)
        self.assertTrue(self.labels[1]['qc_layer_restore_viewport'])

    def test_switching_view_layer_updates_new_current_labels(self):
        self.assertEqual(self.watch(), .5)
        self.context.view_layer = SimpleNamespace(objects=[self.charts[1], self.labels[1]])
        self.assertEqual(self.watch(), .5)
        self.assertTrue(self.labels[1].hidden)
        self.assertNotIn('qc_layer_restore_viewport', self.labels[1])
        self.assertTrue(self.labels[0].hidden)


if __name__ == '__main__':
    unittest.main()
