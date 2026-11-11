import unittest

import numpy as np

from qcblender.camera_layout import fit_camera_points


class CameraLayoutTests(unittest.TestCase):
    def test_orthographic_and_perspective_fit_leave_reserved_legend_region(self):
        points = np.asarray([(x, y, z) for x in (-8, 9) for y in (-5, 3) for z in (-8, -1)], float)
        for kind in ('ORTHO', 'PERSP'):
            for aspect in (16 / 9, 1, 9 / 16):
                frame = np.asarray([(-aspect, -.7, -1), (-aspect, 1.3, -1), (aspect, 1.3, -1), (aspect, -.7, -1)])
                plan = fit_camera_points(points, kind, frame, right_fraction=.28)
                moved = points - plan['offset']
                xy = moved[:, :2] / -moved[:, 2, None] if kind == 'PERSP' else moved[:, :2]
                edges = frame[:, :2] if kind == 'PERSP' else frame[:, :2] * plan['scale']
                normalized = (xy - edges.min(axis=0)) / np.ptp(edges, axis=0)
                self.assertGreaterEqual(normalized.min(), .05)
                self.assertLessEqual(normalized[:, 0].max(), .67)
                self.assertLessEqual(normalized[:, 1].max(), .95)
                self.assertGreater((-moved[:, 2]).min(), plan['clip_start'])
                self.assertLess((-moved[:, 2]).max(), plan['clip_end'])

    def test_explicit_reframe_can_reduce_an_oversized_orthographic_camera(self):
        plan = fit_camera_points([[-1, -1, -5], [1, 1, -3]], 'ORTHO',
            [[-100, -100, -1], [-100, 100, -1], [100, 100, -1], [100, -100, -1]])
        self.assertLess(plan['scale'], .02)
