import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from typing import List, Tuple

import pytest

from domain.models.group import Group
from domain.models.point import Point
from domain.types.direction import Direction
from services.scatter import Scatter


def create_sorted(
    points: List[Point],
) -> Tuple[List[Tuple[int, float]], List[Tuple[int, float]]]:
    """
    Creates sorted coordinate lists for testing.

    Args:
        points: List of points to sort

    Returns:
        Tuple of (sorted_x, sorted_y) where each element is a list of (coordinate, point_id) tuples
    """
    sorted_x = sorted((p.id, p.x) for p in points)
    sorted_y = sorted((p.id, p.y) for p in points)
    return sorted_x, sorted_y


test_cases = [
    {
        "name": "0. Basic neighbor search - single neighbor in range",
        "center": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "points": [
            Point(x=1.0, y=0.0, direction=Direction.UP, id=1),
        ],
        "radius": 2.0,
        "sector_size": 6.0,
        "expected_neighbors": {0: 1},  # angle: point_id
        "expected_corrupted": False,
    },
    {
        "name": "1. No neighbors within search radius",
        "center": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "points": [
            Point(x=3.0, y=0.0, direction=Direction.UP, id=1),
        ],
        "radius": 2.0,
        "sector_size": 6.0,
        "expected_neighbors": {},
        "expected_corrupted": False,
    },
    {
        "name": "2. Multiple neighbors in different sectors",
        "center": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "points": [
            Point(x=1.0, y=0.0, direction=Direction.UP, id=1),  # 0°
            Point(x=0.0, y=1.0, direction=Direction.UP, id=2),  # 90°
            Point(x=-1.0, y=0.0, direction=Direction.UP, id=3),  # 180°
        ],
        "radius": 2.0,
        "sector_size": 6.0,
        "expected_neighbors": {0: 1, 90: 2, 180: 3},  # angle: point_id
        "expected_corrupted": False,
    },
    {
        "name": "3. Replace further neighbor with closer one in same sector",
        "center": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "points": [
            Point(x=2.0, y=0.0, direction=Direction.UP, id=1),
            Point(x=1.0, y=0.0, direction=Direction.UP, id=2),
        ],
        "radius": 3.0,
        "sector_size": 6.0,
        "expected_neighbors": {0: 2},  # angle: point_id
        "expected_corrupted": False,
    },
    {
        "name": "4. Empty points list",
        "center": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "points": [],
        "radius": 2.0,
        "sector_size": 6.0,
        "expected_neighbors": {},
        "expected_corrupted": False,
    },
    {
        "name": "5. Group ID preservation",
        "center": Point(x=0.0, y=0.0, direction=Direction.UP, id=0, group_id=5),
        "points": [
            Point(x=1.0, y=0.0, direction=Direction.UP, id=1),
        ],
        "radius": 2.0,
        "sector_size": 6.0,
        "expected_neighbors": {0: 1},
        "expected_corrupted": False,
        "expected_group_id": 5,
    },
    {
        "name": "6. Corruption check - closer neighbor with counter direction",
        "center": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "points": [
            Point(x=1.0, y=0.0, direction=Direction.DOWN, id=1),  # ближе
            Point(x=2.0, y=0.0, direction=Direction.UP, id=2),  # дальше
        ],
        "radius": 3.0,
        "sector_size": 6.0,
        "expected_neighbors": {0: 1},  # Только ближайший сосед в секторе
        "expected_corrupted": False,  # Не помечается как corrupted, так как только один сосед
    },
    {
        "name": "7. Corruption check - closer neighbor with same direction",
        "center": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "points": [
            Point(x=1.0, y=0.0, direction=Direction.UP, id=1),  # ближе
            Point(x=2.0, y=0.0, direction=Direction.DOWN, id=2),  # дальше
        ],
        "radius": 3.0,
        "sector_size": 6.0,
        "expected_neighbors": {0: 1},  # Только ближайший сосед в секторе
        "expected_corrupted": False,
    },
    {
        "name": "8. Corruption check - single counter direction neighbor",
        "center": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "points": [
            Point(x=1.0, y=0.0, direction=Direction.DOWN, id=1),
        ],
        "radius": 2.0,
        "sector_size": 6.0,
        "expected_neighbors": {0: 1},
        "expected_corrupted": False,
    },
    {
        "name": "9. Corruption check - single same direction neighbor",
        "center": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "points": [
            Point(x=1.0, y=0.0, direction=Direction.UP, id=1),
        ],
        "radius": 2.0,
        "sector_size": 6.0,
        "expected_neighbors": {0: 1},
        "expected_corrupted": False,
    },
]

coordinate_test_cases = [
    {
        "name": "0. Basic coordinate difference",
        "p1": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "p2": Point(x=1.0, y=1.0, direction=Direction.UP, id=1),
        "expected_dx": 1.0,
        "expected_dy": 1.0,
    },
    {
        "name": "1. Negative coordinate difference",
        "p1": Point(x=1.0, y=1.0, direction=Direction.UP, id=0),
        "p2": Point(x=0.0, y=0.0, direction=Direction.UP, id=1),
        "expected_dx": -1.0,
        "expected_dy": -1.0,
    },
    {
        "name": "2. Zero coordinate difference",
        "p1": Point(x=1.0, y=1.0, direction=Direction.UP, id=0),
        "p2": Point(x=1.0, y=1.0, direction=Direction.UP, id=1),
        "expected_dx": 0.0,
        "expected_dy": 0.0,
    },
]

distance_test_cases = [
    {
        "name": "0. Distance of 1 unit",
        "p1": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "p2": Point(x=1.0, y=0.0, direction=Direction.UP, id=1),
        "expected_distance": 1.0,
    },
    {
        "name": "1. Distance of sqrt(2) units",
        "p1": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "p2": Point(x=1.0, y=1.0, direction=Direction.UP, id=1),
        "expected_distance": 2**0.5,
    },
    {
        "name": "2. Zero distance",
        "p1": Point(x=1.0, y=1.0, direction=Direction.UP, id=0),
        "p2": Point(x=1.0, y=1.0, direction=Direction.UP, id=1),
        "expected_distance": 0.0,
    },
]

sector_test_cases = [
    {
        "name": "0. Sector at 0 degrees",
        "p1": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "p2": Point(x=1.0, y=0.0, direction=Direction.UP, id=1),
        "sector_size": 6.0,
        "expected_sector": 0,
    },
    {
        "name": "1. Sector at 90 degrees",
        "p1": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "p2": Point(x=0.0, y=1.0, direction=Direction.UP, id=1),
        "sector_size": 6.0,
        "expected_sector": 90,
    },
    {
        "name": "2. Sector at 180 degrees",
        "p1": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "p2": Point(x=-1.0, y=0.0, direction=Direction.UP, id=1),
        "sector_size": 6.0,
        "expected_sector": 180,
    },
    {
        "name": "3. Sector at 270 degrees",
        "p1": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "p2": Point(x=0.0, y=-1.0, direction=Direction.UP, id=1),
        "sector_size": 6.0,
        "expected_sector": 270,
    },
    {
        "name": "4. Sector at 45 degrees (rounded)",
        "p1": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "p2": Point(x=1.0, y=1.0, direction=Direction.UP, id=1),
        "sector_size": 6.0,
        "expected_sector": 42,
    },
]

# Добавляем новые тест-кейсы для проверки коррупции
corruption_test_cases = [
    {
        "name": "0. Point is corrupted - closer opposite direction neighbor",
        "center": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "neighbors": {
            0: Point(x=1.5, y=0.5, direction=Direction.UP, id=1),  # dist = 2
            6: Point(x=1.0, y=0.0, direction=Direction.DOWN, id=2),  # dist = 1
        },
        "expected_corrupted": True,
    },
    {
        "name": "1. Point is not corrupted - closer same direction neighbor",
        "center": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "neighbors": {
            0: Point(x=1.0, y=0.0, direction=Direction.UP, id=1),  # dist = 1
            6: Point(x=2.0, y=0.0, direction=Direction.DOWN, id=2),  # dist = 2
        },
        "expected_corrupted": False,
    },
    {
        "name": "2. Point is not corrupted - only same direction neighbors",
        "center": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "neighbors": {
            0: Point(x=1.0, y=0.0, direction=Direction.UP, id=1),
            6: Point(x=2.0, y=0.0, direction=Direction.UP, id=2),
        },
        "expected_corrupted": False,
    },
    {
        "name": "3. Point is not corrupted - only opposite direction neighbors",
        "center": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "neighbors": {
            0: Point(x=1.0, y=0.0, direction=Direction.DOWN, id=1),
            6: Point(x=2.0, y=0.0, direction=Direction.DOWN, id=2),
        },
        "expected_corrupted": False,
    },
    {
        "name": "4. Point is not corrupted - no neighbors",
        "center": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "neighbors": {},
        "expected_corrupted": False,
    },
    {
        "name": "5. Point is corrupted - equal distances but opposite is checked first",
        "center": Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
        "neighbors": {
            0: Point(x=1.0, y=0.0, direction=Direction.DOWN, id=1),  # dist = 1
            6: Point(x=1.0, y=0.0, direction=Direction.UP, id=2),  # dist = 1
        },
        "expected_corrupted": False,
    },
]


@pytest.mark.parametrize("case", test_cases, ids=[c["name"] for c in test_cases])
def test_point_scan(case):
    center = case["center"]
    points = [center] + case["points"]
    
    # Создаем scatter для тестирования нового метода scan
    scatter = Scatter(
        scan_radius=case["radius"],
        sector_size=case["sector_size"]
    )
    scatter.points = points
    scatter.sorted_x, scatter.sorted_y = create_sorted(points[1:])
    
    # Используем новый метод scan из класса Scatter
    scatter.scan(center)

    assert len(center.neighbors) == len(
        case["expected_neighbors"]
    ), "Wrong number of neighbors"
    actual_neighbors = {angle: n.id for angle, n in center.neighbors.items()}
    assert actual_neighbors == case["expected_neighbors"], "Wrong neighbors"
    assert center.is_corrupted == case["expected_corrupted"], "Wrong corruption status"
    if "expected_group_id" in case:
        assert (
            center.group_id == case["expected_group_id"]
        ), "Group ID was not preserved"


@pytest.mark.parametrize(
    "case", coordinate_test_cases, ids=[c["name"] for c in coordinate_test_cases]
)
def test_point_difference(case):
    dx, dy = case["p1"].difference(case["p2"])
    assert dx == case["expected_dx"], "Wrong dx"
    assert dy == case["expected_dy"], "Wrong dy"


@pytest.mark.parametrize(
    "case", distance_test_cases, ids=[c["name"] for c in distance_test_cases]
)
def test_point_distance(case):
    distance = case["p1"].distance(case["p2"])
    assert abs(distance - case["expected_distance"]) < 1e-10, "Wrong distance"


@pytest.mark.parametrize(
    "case", sector_test_cases, ids=[c["name"] for c in sector_test_cases]
)
def test_point_sector(case):
    sector = case["p1"].sector(case["p2"], case["sector_size"])
    assert sector == case["expected_sector"], "Wrong sector"


def test_invalid_sector_size():
    """22. Invalid sector size"""
    p1 = Point(x=0.0, y=0.0, direction=Direction.UP, id=0)
    p2 = Point(x=1.0, y=0.0, direction=Direction.UP, id=1)

    with pytest.raises(ValueError, match="Sector size must be greater than 0"):
        p1.sector(p2, 0.0)

    with pytest.raises(ValueError, match="Sector size must be greater than 0"):
        p1.sector(p2, -1.0)


@pytest.mark.parametrize(
    "case", corruption_test_cases, ids=[c["name"] for c in corruption_test_cases]
)
def test_corruption_check(case):
    """Test the corruption check logic"""
    center = case["center"]
    center.neighbors = case["neighbors"]

    center.corruption_check()
    assert center.is_corrupted == case["expected_corrupted"], (
        f"Wrong corruption status for {case['name']}\n"
        f"Expected: {case['expected_corrupted']}, Got: {center.is_corrupted}"
    )


regroup_test_cases = [
    {
        "name": "0. Add point to existing group",
        "setup": {
            "points": [
                Point(x=0.0, y=0.0, direction=Direction.UP, id=0, group_id=1),
                Point(x=1.0, y=0.0, direction=Direction.UP, id=1, group_id=1),
                Point(x=0.5, y=0.5, direction=Direction.UP, id=2),
            ],
            "scan_radius": 2.0,
            "sector_size": 6.0,
            "min_group_size": 2,
        },
        "point_index": 2,
        "expected_group_id": 1,
    },
    {
        "name": "3. Point stays ungrouped when no valid neighbors",
        "setup": {
            "points": [
                Point(x=0.0, y=0.0, direction=Direction.UP, id=0),
                Point(x=3.0, y=0.0, direction=Direction.UP, id=1),
            ],
            "scan_radius": 2.0,
            "sector_size": 6.0,
            "min_group_size": 2,
        },
        "point_index": 1,
        "expected_group_id": 0,
    },
    {
        "name": "4. Point at scan radius boundary",
        "setup": {
            "points": [
                Point(x=0.0, y=0.0, direction=Direction.UP, id=0, group_id=1),
                Point(x=2.0, y=0.0, direction=Direction.UP, id=1),
            ],
            "scan_radius": 2.0,
            "sector_size": 6.0,
            "min_group_size": 2,
        },
        "point_index": 1,
        "expected_group_id": 1,
    },
    {
        "name": "5. Point at sector boundary",
        "setup": {
            "points": [
                Point(x=0.0, y=0.0, direction=Direction.UP, id=0, group_id=1),
                Point(x=1.0, y=0.1051, direction=Direction.UP, id=1),  # ~6 degrees
            ],
            "scan_radius": 2.0,
            "sector_size": 6.0,
            "min_group_size": 2,
        },
        "point_index": 1,
        "expected_group_id": 1,
    },
    {
        "name": "6. Point with corrupted neighbor in group",
        "setup": {
            "points": [
                Point(x=0.0, y=0.0, direction=Direction.UP, id=0, group_id=1),
                Point(
                    x=1.0,
                    y=0.0,
                    direction=Direction.UP,
                    id=1,
                    group_id=1,
                    is_corrupted=True,
                ),
                Point(x=0.5, y=0.5, direction=Direction.UP, id=2),
            ],
            "scan_radius": 2.0,
            "sector_size": 6.0,
            "min_group_size": 2,
        },
        "point_index": 2,
        "expected_group_id": 1,
    },
]


@pytest.mark.parametrize(
    "case", regroup_test_cases, ids=[c["name"] for c in regroup_test_cases]
)
def test_regroup(case):
    # ARRANGE
    scatter = Scatter(
        scan_radius=case["setup"]["scan_radius"],
        sector_size=case["setup"]["sector_size"],
        min_group_size=case["setup"]["min_group_size"],
    )

    # Add points to scatter
    for point in case["setup"]["points"]:
        scatter.add_point(point)


group_test_cases = [
    {
        "name": "0. Point closer to opposite direction neighbor is not grouped",
        "initial points": [
            Point(x=0.2, y=0.0, direction=Direction.DOWN, id=0, group_id=-1),
            Point(x=0.2, y=0.1, direction=Direction.DOWN, id=1, group_id=-1),
            Point(x=0.3, y=0.15, direction=Direction.DOWN, id=2, group_id=-1),
            Point(x=0.3, y=0.25, direction=Direction.DOWN, id=3, group_id=-1),
            Point(x=0.33, y=0.31, direction=Direction.DOWN, id=3, group_id=-1),
            Point(x=0.3, y=0.3, direction=Direction.UP, id=4, group_id=-1),
            Point(x=0.32, y=0.31, direction=Direction.DOWN, id=4, group_id=-1),
        ],
        "want_scatter_points": [
            Point(x=0.2, y=0.0, direction=Direction.DOWN, id=0, group_id=0),
            Point(x=0.2, y=0.1, direction=Direction.DOWN, id=1, group_id=0),
            Point(x=0.3, y=0.15, direction=Direction.DOWN, id=2, group_id=0),
            Point(
                x=0.3,
                y=0.25,
                direction=Direction.DOWN,
                id=3,
                is_corrupted=True,
                group_id=-1,
            ),
            Point(x=0.33, y=0.31, direction=Direction.DOWN, id=3, group_id=-1),
            Point(x=0.3, y=0.3, direction=Direction.UP, id=4, group_id=-1),
            Point(x=0.32, y=0.31, direction=Direction.DOWN, id=4, group_id=-1),
        ],
    },
]


@pytest.mark.parametrize(
    "case", group_test_cases, ids=[c["name"] for c in group_test_cases]
)
def test_group(case):
    scatter = Scatter(
        scan_radius=0.4,
        sector_size=12,
        min_group_size=3,
    )

    for point in case["initial points"]:
        scatter.add_point(point)

    scatter.scan_all_points()

    scatter.visualize(
        "data/scatter/test/test_group/" + case["name"] + "/before_grouping.png",
        debug=True,
    )

    scatter.group()

    scatter.visualize(
        "data/scatter/test/test_group/" + case["name"] + "/after_grouping.png",
        debug=True,
    )

    for idx, point in enumerate(scatter.points):
        assert (
            point.x == case["want_scatter_points"][idx].x
        ), f"Point {idx} x-coordinate mismatch: {point.x} != {case['want_scatter_points'][idx].x}"

        assert (
            point.y == case["want_scatter_points"][idx].y
        ), f"Point {idx} y-coordinate mismatch: {point.y} != {case['want_scatter_points'][idx].y}"

        assert (
            point.group_id == case["want_scatter_points"][idx].group_id
        ), f"Point {idx} group_id mismatch: {point.group_id} != {case['want_scatter_points'][idx].group_id}"

        assert (
            point.direction == case["want_scatter_points"][idx].direction
        ), f"Point {idx} direction mismatch: {point.direction} != {case['want_scatter_points'][idx].direction}"

        assert (
            point.is_corrupted == case["want_scatter_points"][idx].is_corrupted
        ), f"Point {idx} is_corrupted mismatch: {point.is_corrupted} != {case['want_scatter_points'][idx].is_corrupted}"


regroup_integration_test_cases = [
    {
        "name": "0. Add point to existing group",
        "init_scatter": Scatter(
            min_group_size=3,
            scan_radius=0.1,
        ),
        "init_points": [
            Point(x=0.75, y=0.98, direction=Direction.DOWN, id=0, group_id=-1),
            Point(x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=-1),
            Point(x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=-1),
            Point(x=0.73, y=0.98, direction=Direction.DOWN, id=3, group_id=-1),
            Point(x=0.95, y=0.985, direction=Direction.DOWN, id=4, group_id=-1),
            Point(x=0.94, y=0.96, direction=Direction.DOWN, id=5, group_id=-1),
            Point(x=0.93, y=0.97, direction=Direction.DOWN, id=6, group_id=-1),
        ],
        "point": Point(x=0.93, y=0.985, direction=Direction.DOWN, id=7, group_id=-1),
        "expected_scatter": Scatter(
            min_group_size=3,
            scan_radius=0.1,
            points=[
                Point(x=0.75, y=0.98, direction=Direction.DOWN, id=0, group_id=0),
                Point(x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=0),
                Point(x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=0),
                Point(x=0.73, y=0.98, direction=Direction.DOWN, id=3, group_id=0),
                Point(x=0.95, y=0.985, direction=Direction.DOWN, id=4, group_id=1),
                Point(x=0.94, y=0.96, direction=Direction.DOWN, id=5, group_id=1),
                Point(x=0.93, y=0.97, direction=Direction.DOWN, id=6, group_id=1),
                Point(x=0.93, y=0.985, direction=Direction.DOWN, id=7, group_id=1),
            ],
            groups=[
                Group(
                    id=0,
                    direction=Direction.DOWN,
                    min_size=3,
                    points=[
                        Point(
                            x=0.75, y=0.98, direction=Direction.DOWN, id=0, group_id=0
                        ),
                        Point(
                            x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=0
                        ),
                        Point(
                            x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=0
                        ),
                        Point(
                            x=0.73, y=0.98, direction=Direction.DOWN, id=3, group_id=0
                        ),
                    ],
                ),
                Group(
                    id=1,
                    direction=Direction.DOWN,
                    min_size=3,
                    points=[
                        Point(
                            x=0.95, y=0.985, direction=Direction.DOWN, id=4, group_id=1
                        ),
                        Point(
                            x=0.94, y=0.96, direction=Direction.DOWN, id=5, group_id=1
                        ),
                        Point(
                            x=0.93, y=0.97, direction=Direction.DOWN, id=6, group_id=1
                        ),
                        Point(
                            x=0.93, y=0.985, direction=Direction.DOWN, id=7, group_id=1
                        ),
                    ],
                ),
            ],
        ),
    },
    {
        "name": "1. Add point that creates new group",
        "init_scatter": Scatter(
            min_group_size=4,
            scan_radius=0.1,
        ),
        "init_points": [
            Point(x=0.75, y=0.98, direction=Direction.DOWN, id=0, group_id=-1),
            Point(x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=-1),
            Point(x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=-1),
            Point(x=0.73, y=0.98, direction=Direction.DOWN, id=3, group_id=-1),
            Point(x=0.95, y=0.985, direction=Direction.DOWN, id=4, group_id=-1),
            Point(x=0.94, y=0.96, direction=Direction.DOWN, id=5, group_id=-1),
            Point(x=0.93, y=0.97, direction=Direction.DOWN, id=6, group_id=-1),
        ],
        "point": Point(x=0.93, y=0.985, direction=Direction.DOWN, id=7, group_id=-1),
        "expected_scatter": Scatter(
            min_group_size=5,
            scan_radius=0.1,
            points=[
                Point(x=0.75, y=0.98, direction=Direction.DOWN, id=0, group_id=0),
                Point(x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=0),
                Point(x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=0),
                Point(x=0.73, y=0.98, direction=Direction.DOWN, id=3, group_id=0),
                Point(x=0.95, y=0.985, direction=Direction.DOWN, id=4, group_id=1),
                Point(x=0.94, y=0.96, direction=Direction.DOWN, id=5, group_id=1),
                Point(x=0.93, y=0.97, direction=Direction.DOWN, id=6, group_id=1),
                Point(x=0.93, y=0.985, direction=Direction.DOWN, id=7, group_id=1),
            ],
            groups=[
                Group(
                    id=0,
                    direction=Direction.DOWN,
                    min_size=4,
                    points=[
                        Point(
                            x=0.75, y=0.98, direction=Direction.DOWN, id=0, group_id=0
                        ),
                        Point(
                            x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=0
                        ),
                        Point(
                            x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=0
                        ),
                        Point(
                            x=0.73, y=0.98, direction=Direction.DOWN, id=3, group_id=0
                        ),
                    ],
                ),
                Group(
                    id=1,
                    direction=Direction.DOWN,
                    min_size=4,
                    points=[
                        Point(
                            x=0.95, y=0.985, direction=Direction.DOWN, id=4, group_id=1
                        ),
                        Point(
                            x=0.94, y=0.96, direction=Direction.DOWN, id=5, group_id=1
                        ),
                        Point(
                            x=0.93, y=0.97, direction=Direction.DOWN, id=6, group_id=1
                        ),
                        Point(
                            x=0.93, y=0.985, direction=Direction.DOWN, id=7, group_id=1
                        ),
                    ],
                ),
            ],
            next_group_id=2,
        ),
    },
    {
        "name": "2. Add point that corrupts certain point in group",
        "init_scatter": Scatter(
            min_group_size=3,
            scan_radius=0.03,
        ),
        "init_points": [
            Point(x=0.75, y=0.98, direction=Direction.DOWN, id=0, group_id=-1),
            Point(x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=-1),
            Point(x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=-1),
            Point(x=0.73, y=0.98, direction=Direction.DOWN, id=3, group_id=-1),
            Point(x=0.95, y=0.95, direction=Direction.DOWN, id=4, group_id=-1),
            Point(x=0.93, y=0.96, direction=Direction.DOWN, id=5, group_id=-1),
            Point(x=0.93, y=0.985, direction=Direction.DOWN, id=6, group_id=-1),
            Point(x=0.95, y=0.985, direction=Direction.DOWN, id=7, group_id=-1),
        ],
        "point": Point(x=0.95, y=0.98, direction=Direction.UP, id=8, group_id=-1),
        "expected_scatter": Scatter(
            min_group_size=3,
            scan_radius=0.06,
            points=[
                Point(x=0.75, y=0.98, direction=Direction.DOWN, id=0, group_id=0),
                Point(x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=0),
                Point(x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=0),
                Point(x=0.73, y=0.98, direction=Direction.DOWN, id=3, group_id=0),
                Point(x=0.95, y=0.95, direction=Direction.DOWN, id=4, group_id=1),
                Point(x=0.93, y=0.96, direction=Direction.DOWN, id=5, group_id=1),
                Point(x=0.93, y=0.985, direction=Direction.DOWN, id=6, group_id=1),
                Point(x=0.95, y=0.985, direction=Direction.DOWN, id=7, group_id=-1),
                Point(x=0.95, y=0.98, direction=Direction.UP, id=8, group_id=-1),
            ],
            groups=[
                Group(
                    id=0,
                    direction=Direction.DOWN,
                    min_size=3,
                    points=[
                        Point(
                            x=0.75, y=0.98, direction=Direction.DOWN, id=0, group_id=0
                        ),
                        Point(
                            x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=0
                        ),
                        Point(
                            x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=0
                        ),
                        Point(
                            x=0.73, y=0.98, direction=Direction.DOWN, id=3, group_id=0
                        ),
                    ],
                ),
                Group(
                    id=1,
                    direction=Direction.DOWN,
                    min_size=3,
                    points=[
                        Point(
                            x=0.95, y=0.95, direction=Direction.DOWN, id=4, group_id=1
                        ),
                        Point(
                            x=0.93, y=0.96, direction=Direction.DOWN, id=5, group_id=1
                        ),
                        Point(
                            x=0.93, y=0.985, direction=Direction.DOWN, id=6, group_id=1
                        ),
                    ],
                ),
            ],
        ),
    },
    {
        "name": "3. Add point that corrupts whole group by insufficient size affecting to single point",
        "init_scatter": Scatter(
            min_group_size=4,
            scan_radius=0.03,
        ),
        "init_points": [
            Point(x=0.75, y=0.98, direction=Direction.DOWN, id=0, group_id=-1),
            Point(x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=-1),
            Point(x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=-1),
            Point(x=0.73, y=0.98, direction=Direction.DOWN, id=3, group_id=-1),
            Point(x=0.95, y=0.95, direction=Direction.DOWN, id=4, group_id=-1),
            Point(x=0.93, y=0.96, direction=Direction.DOWN, id=5, group_id=-1),
            Point(x=0.93, y=0.985, direction=Direction.DOWN, id=6, group_id=-1),
            Point(x=0.95, y=0.985, direction=Direction.DOWN, id=7, group_id=-1),
        ],
        "point": Point(x=0.95, y=0.98, direction=Direction.UP, id=8, group_id=-1),
        "expected_scatter": Scatter(
            min_group_size=4,
            scan_radius=0.1,
            points=[
                Point(x=0.75, y=0.98, direction=Direction.DOWN, id=0, group_id=0),
                Point(x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=0),
                Point(x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=0),
                Point(x=0.73, y=0.98, direction=Direction.DOWN, id=3, group_id=0),
                Point(x=0.95, y=0.95, direction=Direction.DOWN, id=4, group_id=-1),
                Point(x=0.93, y=0.96, direction=Direction.DOWN, id=5, group_id=-1),
                Point(x=0.93, y=0.985, direction=Direction.DOWN, id=6, group_id=-1),
                Point(x=0.95, y=0.985, direction=Direction.DOWN, id=7, group_id=-1),
                Point(x=0.95, y=0.98, direction=Direction.UP, id=8, group_id=-1),
            ],
            groups=[
                Group(
                    id=0,
                    direction=Direction.DOWN,
                    min_size=4,
                    points=[
                        Point(
                            x=0.75, y=0.98, direction=Direction.DOWN, id=0, group_id=0
                        ),
                        Point(
                            x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=0
                        ),
                        Point(
                            x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=0
                        ),
                        Point(
                            x=0.73, y=0.98, direction=Direction.DOWN, id=3, group_id=0
                        ),
                    ],
                ),
                Group(
                    id=1,
                    direction=Direction.DOWN,
                    min_size=4,
                    points=[],
                ),
            ],
        ),
    },
    {
        "name": "4. Add point that corrupts whole group by insufficient size affecting to several points",
        "init_scatter": Scatter(
            min_group_size=3,
            scan_radius=0.03,
        ),
        "init_points": [
            Point(x=0.75, y=0.98, direction=Direction.DOWN, id=0, group_id=-1),
            Point(x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=-1),
            Point(x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=-1),
            Point(x=0.73, y=0.98, direction=Direction.DOWN, id=3, group_id=-1),
            Point(x=0.95, y=0.95, direction=Direction.DOWN, id=4, group_id=-1),
            Point(x=0.93, y=0.96, direction=Direction.DOWN, id=5, group_id=-1),
            Point(x=0.93, y=0.985, direction=Direction.DOWN, id=6, group_id=-1),
            Point(x=0.95, y=0.985, direction=Direction.DOWN, id=7, group_id=-1),
        ],
        "point": Point(x=0.94, y=0.980, direction=Direction.UP, id=8, group_id=-1),
        "expected_scatter": Scatter(
            min_group_size=3,
            scan_radius=0.1,
            points=[
                Point(x=0.75, y=0.98, direction=Direction.DOWN, id=0, group_id=0),
                Point(x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=0),
                Point(x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=0),
                Point(x=0.73, y=0.98, direction=Direction.DOWN, id=3, group_id=0),
                Point(x=0.95, y=0.95, direction=Direction.DOWN, id=4, group_id=-1),
                Point(x=0.93, y=0.96, direction=Direction.DOWN, id=5, group_id=-1),
                Point(x=0.93, y=0.985, direction=Direction.DOWN, id=6, group_id=-1),
                Point(x=0.95, y=0.985, direction=Direction.DOWN, id=7, group_id=-1),
                Point(x=0.94, y=0.980, direction=Direction.UP, id=8, group_id=-1),
            ],
            groups=[
                Group(
                    id=0,
                    direction=Direction.DOWN,
                    min_size=3,
                    points=[
                        Point(
                            x=0.75, y=0.98, direction=Direction.DOWN, id=0, group_id=0
                        ),
                        Point(
                            x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=0
                        ),
                        Point(
                            x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=0
                        ),
                        Point(
                            x=0.73, y=0.98, direction=Direction.DOWN, id=3, group_id=0
                        ),
                    ],
                ),
                Group(
                    id=1,
                    direction=Direction.DOWN,
                    min_size=3,
                    points=[],
                ),
            ],
        ),
    },
    {
        "name": "5. Add point that cuts 2 points from existing group",
        "init_scatter": Scatter(
            min_group_size=3,
            scan_radius=0.03,
        ),
        "init_points": [
            Point(x=0.75, y=0.98, direction=Direction.DOWN, id=0, group_id=-1),
            Point(x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=-1),
            Point(x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=-1),
            Point(x=0.73, y=0.98, direction=Direction.DOWN, id=3, group_id=-1),
            Point(x=0.95, y=0.95, direction=Direction.DOWN, id=4, group_id=-1),
            Point(x=0.93, y=0.96, direction=Direction.DOWN, id=5, group_id=-1),
            Point(x=0.93, y=0.985, direction=Direction.DOWN, id=6, group_id=-1),
            Point(x=0.95, y=0.985, direction=Direction.DOWN, id=7, group_id=-1),
            Point(x=0.93, y=0.995, direction=Direction.DOWN, id=8, group_id=-1),
            Point(x=0.95, y=0.995, direction=Direction.DOWN, id=9, group_id=-1),
        ],
        "point": Point(x=0.94, y=0.965, direction=Direction.UP, id=10, group_id=-1),
        "expected_scatter": Scatter(
            min_group_size=3,
            scan_radius=0.1,
            points=[
                Point(x=0.75, y=0.98, direction=Direction.DOWN, id=0, group_id=0),
                Point(x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=0),
                Point(x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=0),
                Point(x=0.73, y=0.98, direction=Direction.DOWN, id=3, group_id=0),
                Point(x=0.95, y=0.95, direction=Direction.DOWN, id=4, group_id=-1),
                Point(x=0.93, y=0.96, direction=Direction.DOWN, id=5, group_id=-1),
                Point(x=0.93, y=0.985, direction=Direction.DOWN, id=6, group_id=1),
                Point(x=0.95, y=0.985, direction=Direction.DOWN, id=7, group_id=1),
                Point(x=0.93, y=0.995, direction=Direction.DOWN, id=8, group_id=1),
                Point(x=0.95, y=0.995, direction=Direction.DOWN, id=9, group_id=1),
                Point(x=0.94, y=0.965, direction=Direction.UP, id=10, group_id=-1),
            ],
            groups=[
                Group(
                    id=0,
                    direction=Direction.DOWN,
                    min_size=3,
                    points=[
                        Point(
                            x=0.75, y=0.98, direction=Direction.DOWN, id=0, group_id=0
                        ),
                        Point(
                            x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=0
                        ),
                        Point(
                            x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=0
                        ),
                        Point(
                            x=0.73, y=0.98, direction=Direction.DOWN, id=3, group_id=0
                        ),
                    ],
                ),
                Group(
                    id=1,
                    direction=Direction.DOWN,
                    min_size=3,
                    points=[
                        Point(
                            x=0.93, y=0.985, direction=Direction.DOWN, id=6, group_id=1
                        ),
                        Point(
                            x=0.95, y=0.985, direction=Direction.DOWN, id=7, group_id=1
                        ),
                        Point(
                            x=0.93, y=0.995, direction=Direction.DOWN, id=8, group_id=1
                        ),
                        Point(
                            x=0.95, y=0.995, direction=Direction.DOWN, id=9, group_id=1
                        ),
                    ],
                ),
            ],
        ),
    },
    {
        "name": "6. Add point that divides existing group",
        "init_scatter": Scatter(
            min_group_size=4,
            scan_radius=0.04,
        ),
        "init_points": [
            Point(x=0.75, y=0.985, direction=Direction.DOWN, id=0, group_id=-1),
            Point(x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=-1),
            Point(x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=-1),
            Point(x=0.73, y=0.985, direction=Direction.DOWN, id=3, group_id=-1),
            Point(x=0.845, y=0.99, direction=Direction.DOWN, id=4, group_id=-1),
            Point(x=0.82, y=0.995, direction=Direction.DOWN, id=5, group_id=-1),
            Point(x=0.82, y=0.985, direction=Direction.DOWN, id=6, group_id=-1),
            Point(x=0.80, y=0.995, direction=Direction.DOWN, id=7, group_id=-1),
            Point(x=0.80, y=0.985, direction=Direction.DOWN, id=8, group_id=-1),
            Point(x=0.865, y=0.965, direction=Direction.DOWN, id=9, group_id=-1),
            Point(x=0.875, y=0.955, direction=Direction.DOWN, id=10, group_id=-1),
            Point(x=0.855, y=0.955, direction=Direction.DOWN, id=11, group_id=-1),
            Point(x=0.875, y=0.945, direction=Direction.DOWN, id=12, group_id=-1),
            Point(x=0.855, y=0.945, direction=Direction.DOWN, id=13, group_id=-1),
            Point(x=0.88, y=0.99, direction=Direction.DOWN, id=14, group_id=-1),
            Point(x=0.91, y=0.995, direction=Direction.DOWN, id=15, group_id=-1),
            Point(x=0.91, y=0.985, direction=Direction.DOWN, id=16, group_id=-1),
            Point(x=0.93, y=0.995, direction=Direction.DOWN, id=17, group_id=-1),
        ],
        "point": Point(x=0.865, y=0.978, direction=Direction.UP, id=18, group_id=-1),
        "expected_scatter": Scatter(
            min_group_size=4,
            scan_radius=0.06,
            points=[
                Point(x=0.75, y=0.985, direction=Direction.DOWN, id=0, group_id=0),
                Point(x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=0),
                Point(x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=0),
                Point(x=0.73, y=0.985, direction=Direction.DOWN, id=3, group_id=0),
                Point(x=0.845, y=0.99, direction=Direction.DOWN, id=4, group_id=-1),
                Point(x=0.82, y=0.995, direction=Direction.DOWN, id=5, group_id=1),
                Point(x=0.82, y=0.985, direction=Direction.DOWN, id=6, group_id=1),
                Point(x=0.80, y=0.995, direction=Direction.DOWN, id=7, group_id=1),
                Point(x=0.80, y=0.985, direction=Direction.DOWN, id=8, group_id=1),
                Point(x=0.865, y=0.965, direction=Direction.DOWN, id=9, group_id=-1),
                Point(x=0.875, y=0.955, direction=Direction.DOWN, id=10, group_id=2),
                Point(x=0.855, y=0.955, direction=Direction.DOWN, id=11, group_id=2),
                Point(x=0.875, y=0.945, direction=Direction.DOWN, id=12, group_id=2),
                Point(x=0.855, y=0.945, direction=Direction.DOWN, id=13, group_id=2),
                Point(x=0.88, y=0.99, direction=Direction.DOWN, id=14, group_id=-1),
                Point(x=0.91, y=0.995, direction=Direction.DOWN, id=15, group_id=-1),
                Point(x=0.91, y=0.985, direction=Direction.DOWN, id=16, group_id=-1),
                Point(x=0.93, y=0.995, direction=Direction.DOWN, id=17, group_id=-1),
                Point(x=0.865, y=0.978, direction=Direction.UP, id=18, group_id=-1),
            ],
            groups=[
                Group(
                    id=0,
                    direction=Direction.DOWN,
                    min_size=4,
                    points=[
                        Point(
                            x=0.75, y=0.985, direction=Direction.DOWN, id=0, group_id=0
                        ),
                        Point(
                            x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=0
                        ),
                        Point(
                            x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=0
                        ),
                        Point(
                            x=0.73, y=0.985, direction=Direction.DOWN, id=3, group_id=0
                        ),
                    ],
                ),
                Group(
                    id=1,
                    direction=Direction.DOWN,
                    min_size=4,
                    points=[
                        Point(
                            x=0.82, y=0.995, direction=Direction.DOWN, id=5, group_id=1
                        ),
                        Point(
                            x=0.82, y=0.985, direction=Direction.DOWN, id=6, group_id=1
                        ),
                        Point(
                            x=0.80, y=0.995, direction=Direction.DOWN, id=7, group_id=1
                        ),
                        Point(
                            x=0.80, y=0.985, direction=Direction.DOWN, id=8, group_id=1
                        ),
                    ],
                ),
                Group(
                    id=2,
                    direction=Direction.DOWN,
                    min_size=4,
                    points=[
                        Point(
                            x=0.855,
                            y=0.955,
                            direction=Direction.DOWN,
                            id=11,
                            group_id=2,
                        ),
                        Point(
                            x=0.875,
                            y=0.955,
                            direction=Direction.DOWN,
                            id=10,
                            group_id=2,
                        ),
                        Point(
                            x=0.875,
                            y=0.945,
                            direction=Direction.DOWN,
                            id=12,
                            group_id=2,
                        ),
                        Point(
                            x=0.855,
                            y=0.945,
                            direction=Direction.DOWN,
                            id=13,
                            group_id=2,
                        ),
                    ],
                ),
            ],
        ),
    },
    {
        "name": "7. Add point that joins existing groups",
        "init_scatter": Scatter(
            min_group_size=4,
            scan_radius=0.04,
        ),
        "init_points": [
            Point(x=0.75, y=0.985, direction=Direction.DOWN, id=0, group_id=-1),
            Point(x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=-1),
            Point(x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=-1),
            Point(x=0.73, y=0.985, direction=Direction.DOWN, id=3, group_id=-1),
            Point(x=0.8, y=0.99, direction=Direction.DOWN, id=4, group_id=-1),
            Point(x=0.79, y=0.995, direction=Direction.DOWN, id=5, group_id=-1),
            Point(x=0.79, y=1.005, direction=Direction.DOWN, id=6, group_id=-1),
            Point(x=0.81, y=0.995, direction=Direction.DOWN, id=7, group_id=-1),
            Point(x=0.81, y=1.005, direction=Direction.DOWN, id=8, group_id=-1),
            Point(x=0.8, y=0.95, direction=Direction.DOWN, id=9, group_id=-1),
            Point(x=0.79, y=0.945, direction=Direction.DOWN, id=10, group_id=-1),
            Point(x=0.81, y=0.945, direction=Direction.DOWN, id=11, group_id=-1),
            Point(x=0.79, y=0.935, direction=Direction.DOWN, id=12, group_id=-1),
            Point(x=0.81, y=0.935, direction=Direction.DOWN, id=13, group_id=-1),
        ],
        "point": Point(x=0.78, y=0.97, direction=Direction.DOWN, id=14, group_id=-1),
        "expected_scatter": Scatter(
            min_group_size=4,
            scan_radius=0.06,
            points=[
                Point(x=0.75, y=0.985, direction=Direction.DOWN, id=0, group_id=0),
                Point(x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=0),
                Point(x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=0),
                Point(x=0.73, y=0.985, direction=Direction.DOWN, id=3, group_id=0),
                Point(x=0.8, y=0.99, direction=Direction.DOWN, id=4, group_id=0),
                Point(x=0.79, y=0.995, direction=Direction.DOWN, id=5, group_id=0),
                Point(x=0.79, y=1.005, direction=Direction.DOWN, id=6, group_id=0),
                Point(x=0.81, y=0.995, direction=Direction.DOWN, id=7, group_id=0),
                Point(x=0.81, y=1.005, direction=Direction.DOWN, id=8, group_id=0),
                Point(x=0.8, y=0.95, direction=Direction.DOWN, id=9, group_id=0),
                Point(x=0.79, y=0.945, direction=Direction.DOWN, id=10, group_id=0),
                Point(x=0.81, y=0.945, direction=Direction.DOWN, id=11, group_id=0),
                Point(x=0.79, y=0.935, direction=Direction.DOWN, id=12, group_id=0),
                Point(x=0.81, y=0.935, direction=Direction.DOWN, id=13, group_id=0),
                Point(x=0.78, y=0.97, direction=Direction.DOWN, id=14, group_id=0),
            ],
            groups=[
                Group(
                    id=0,
                    direction=Direction.DOWN,
                    min_size=4,
                    points=[
                        Point(
                            x=0.75, y=0.985, direction=Direction.DOWN, id=0, group_id=0
                        ),
                        Point(
                            x=0.74, y=0.96, direction=Direction.DOWN, id=1, group_id=0
                        ),
                        Point(
                            x=0.73, y=0.97, direction=Direction.DOWN, id=2, group_id=0
                        ),
                        Point(
                            x=0.73, y=0.985, direction=Direction.DOWN, id=3, group_id=0
                        ),
                        Point(
                            x=0.8, y=0.99, direction=Direction.DOWN, id=4, group_id=0
                        ),
                        Point(
                            x=0.79, y=0.995, direction=Direction.DOWN, id=5, group_id=0
                        ),
                        Point(
                            x=0.79, y=1.005, direction=Direction.DOWN, id=6, group_id=0
                        ),
                        Point(
                            x=0.81, y=0.995, direction=Direction.DOWN, id=7, group_id=0
                        ),
                        Point(
                            x=0.81, y=1.005, direction=Direction.DOWN, id=8, group_id=0
                        ),
                        Point(
                            x=0.8, y=0.95, direction=Direction.DOWN, id=9, group_id=0
                        ),
                        Point(
                            x=0.79, y=0.945, direction=Direction.DOWN, id=10, group_id=0
                        ),
                        Point(
                            x=0.81, y=0.945, direction=Direction.DOWN, id=11, group_id=0
                        ),
                        Point(
                            x=0.79, y=0.935, direction=Direction.DOWN, id=12, group_id=0
                        ),
                        Point(
                            x=0.81, y=0.935, direction=Direction.DOWN, id=13, group_id=0
                        ),
                        Point(
                            x=0.78, y=0.97, direction=Direction.DOWN, id=14, group_id=0
                        ),
                    ],
                ),
                Group(
                    id=1,
                    direction=Direction.DOWN,
                    min_size=4,
                    points=[],
                ),
                Group(
                    id=2,
                    direction=Direction.DOWN,
                    min_size=4,
                    points=[],
                ),
            ],
        ),
    },
]


@pytest.mark.parametrize(
    "case",
    regroup_integration_test_cases,
    ids=[c["name"] for c in regroup_integration_test_cases],
)
def test_regroup_integration(case):
    scatter = case["init_scatter"]

    for point in case["init_points"]:
        scatter.add_point(point)

        scatter.scan_all_points()
    scatter.group()

    scatter.visualize("data/scatter/test/" + case["name"] + "/initial.png", debug=True)

    scatter.add_point(case["point"])
    scatter.regroup(case["point"])

    scatter.visualize("data/scatter/test/" + case["name"] + "/final.png", debug=True)

    # ASSERTIONS

    # Sort both actual and expected points by ID before comparison
    actual_points = sorted(scatter.points, key=lambda p: p.id)
    expected_points = sorted(case["expected_scatter"].points, key=lambda p: p.id)

    # Check if the points were added correctly
    for point_index, (actual_point, expected_point) in enumerate(
        zip(actual_points, expected_points)
    ):
        assert (
            actual_point.id == expected_point.id
        ), f"Point ID mismatch at index {point_index}"
        assert (
            actual_point.group_id == expected_point.group_id
        ), f"Group ID mismatch for point {actual_point.id}"
        assert (
            actual_point.x == expected_point.x
        ), f"X coordinate mismatch for point {actual_point.id}"
        assert (
            actual_point.y == expected_point.y
        ), f"Y coordinate mismatch for point {actual_point.id}"
        assert (
            actual_point.direction == expected_point.direction
        ), f"Direction mismatch for point {actual_point.id}"

    # Check if the groups were updated correctly
    for group_index, group in enumerate(scatter.groups):
        assert group.id == case["expected_scatter"].groups[group_index].id
        assert group.direction == case["expected_scatter"].groups[group_index].direction
        assert group.min_size == case["expected_scatter"].groups[group_index].min_size
        assert len(group.points) == len(
            case["expected_scatter"].groups[group_index].points
        )

        # Sort points in groups by ID before comparison
        actual_points = sorted(group.points, key=lambda p: p.id)
        expected_points = sorted(
            case["expected_scatter"].groups[group_index].points, key=lambda p: p.id
        )

        for point_index, (actual_point, expected_point) in enumerate(
            zip(actual_points, expected_points)
        ):
            assert (
                actual_point.id == expected_point.id
            ), f"Point ID mismatch at index {point_index} in group {group_index}"
            assert (
                actual_point.group_id == expected_point.group_id
            ), f"Group ID mismatch for point {actual_point.id} in group {group_index}"
            assert (
                actual_point.x == expected_point.x
            ), f"X coordinate mismatch for point {actual_point.id} in group {group_index}"
            assert (
                actual_point.y == expected_point.y
            ), f"Y coordinate mismatch for point {actual_point.id} in group {group_index}"
            assert (
                actual_point.direction == expected_point.direction
            ), f"Direction mismatch for point {actual_point.id} in group {group_index}"
