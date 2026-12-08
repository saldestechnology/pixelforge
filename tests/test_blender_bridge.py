"""Pure-Python parts of the Blender bridge (no bpy needed)."""
import numpy as np
import pytest

pytest.importorskip("skimage")
from pixelforge import blender_bridge as bb
from pixelforge.sculpt import Model


def test_coordinate_map_is_a_proper_rotation():
    assert np.isclose(np.linalg.det(bb.M_BL), 1.0)
    assert np.allclose(bb.to_bl([0, 1, 0]), [0, 0, 1])      # pixelforge up -> Blender up


def test_frame_is_orthonormal_with_y_along_direction():
    o, X, Y, Z = bb.frame([1, 2, 3], [0.2, 1, 0], [0, 0, 1])
    B = np.stack([X, Y, Z], 1)
    assert np.allclose(B.T @ B, np.eye(3), atol=1e-5)
    assert np.allclose(Y, np.array([0.2, 1, 0]) / np.linalg.norm([0.2, 1, 0]), atol=1e-5)
    assert np.allclose(bb.to_local(np.array([o + 2 * Y]), (o, X, Y, Z)), [[0, 2, 0]], atol=1e-5)


def _two_bone_model():
    m = Model()
    m.at(bone="upper", part="body").capsule((0, 0, 0), (0, 1, 0), 0.2, 0.18, "skin", k=0.05)
    m.at(bone="lower").capsule((0, 1, 0), (0.8, 1.4, 0), 0.18, 0.15, "skin", k=0.05)
    m.at(bone="lower").sphere((0.85, 1.45, 0), 0.24, "metal")
    return m


def test_mesh_weights_and_materials():
    m = _two_bone_model()
    v, f = bb.mesh_from_model(m, (-0.4, -0.4, -0.4), (1.2, 1.8, 0.4), voxel=0.04)
    assert len(v) > 100 and f.max() < len(v)
    bones, w = bb.vertex_bone_weights(m, v)
    assert bones == ["lower", "upper"] and np.allclose(w.sum(-1), 1)
    low = v[:, 1] < 0.3                                  # vertices near the base follow the upper bone
    assert w[low, bones.index("upper")].mean() > 0.9
    names = bb.face_materials(m, v, f)
    assert {"skin", "metal"} <= set(names)
