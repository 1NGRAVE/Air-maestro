import numpy as np
from ma.vision.features import openness, slots, semantic_side
from ma.contracts import HandFrame


def test_scale():
    pts = np.random.default_rng(42).random((21,3))
    assert np.isclose(openness(pts), openness(pts*3+10))


def test_missing():
    coords, mask = slots(HandFrame(0,640,480,[]))
    assert not coords.any() and not mask.any()


def test_mirror():
    assert semantic_side('Right', True) == 'Right'
    assert semantic_side('Right', False) == 'Left'
