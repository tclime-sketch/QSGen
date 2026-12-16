import random

import pytest

from qsgen.model import WIDGETS
from qsgen.visuals import ICONS, allocate_zones


def test_every_widget_has_a_font_independent_symbol():
    assert WIDGETS.keys() <= ICONS.keys()


@pytest.mark.parametrize("available,left,center,right,gap,expected", [
    (1000, 300, 100, 100, 20, (300, 100, 100)),
    (1000, 700, 0, 100, 20, (700, 0, 100)),
    (100, 100, 0, 100, 10, (45, 0, 45)),
    (1000, 0, 1000, 0, 20, (0, 1000, 0)),
    (1000, 800, 100, 50, 20, (430, 100, 50)),
])
def test_allocation_uses_spare_space(available, left, center, right, gap, expected):
    result = allocate_zones(available, left, center, right, gap)
    assert (result.left, result.center, result.right) == expected


def test_allocation_never_overlaps_or_goes_negative():
    randomizer = random.Random(42)
    for _ in range(500):
        available, left, center, right = [randomizer.uniform(0, 2000) for _ in range(4)]
        gap = randomizer.uniform(0, 100)
        result = allocate_zones(available, left, center, right, gap)
        assert 0 <= result.left <= left
        assert 0 <= result.center <= center
        assert 0 <= result.right <= right
        assert result.center + 2 * result.left <= available + 0.001
        assert result.center + 2 * result.right <= available + 0.001
