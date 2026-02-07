from common.geo import build_grid, grid_cell_id, snap_to_grid


def test_snap_to_grid():
    assert snap_to_grid(36.87, 0.5) == 36.5
    assert snap_to_grid(-121.24, 0.5) == -121.5


def test_grid_cell_id():
    assert grid_cell_id(36.87, -121.24, 0.5) == "36.5,-121.5"


def test_build_grid_non_empty():
    points = build_grid(36.8, 37.2, -122.0, -121.6, 0.2)
    assert points
    assert points[0].grid_cell_id

