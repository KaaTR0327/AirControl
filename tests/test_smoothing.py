from core.smoothing import Smoother, map_point, screen_point


def test_mapping_clamps_to_primary_screen():
    assert map_point((-1, 2), [0.2, 0.2, 0.8, 0.8], 1.5) == (0, 1)
    assert screen_point((0, 1), 1920, 1080) == (1, 1078)


def test_ema_and_dead_zone(settings):
    smoother = Smoother(settings)
    initial = smoother.update((0.5, 0.5), 0)
    assert smoother.update((0.5001, 0.5), 0.03) == initial
    first = smoother.update((0.75, 0.52), 0.06)
    assert initial[0] < first[0] < smoother.update((0.75, 0.52), 0.09)[0] < 1
