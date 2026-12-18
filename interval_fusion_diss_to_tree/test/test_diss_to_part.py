from diss_to_inter import (
    Boule,
    M_boules,
    convex,
    fusion,
)


def test_Boule_includes_points_at_the_boundary():
    diss = [
        [0, 2, 4],
        [2, 0, 3],
        [4, 3, 0],
    ]

    assert Boule(0, 2, diss) == [0, 1]


def test_Boule_rejects_invalid_center():
    diss = [[0, 1], [1, 0]]

    try:
        Boule(2, 1, diss)
    except ValueError as error:
        assert "centre" in str(error)
    else:
        raise AssertionError("Expected ValueError for invalid center")


def test_M_boules_intersects_equal_radius_balls_around_each_pair():
    diss = [
        [0, 2, 4],
        [2, 0, 3],
        [4, 3, 0],
    ]

    assert M_boules(diss) == [
        [[0], [0, 1], [0, 1, 2]],
        [[0, 1], [1], [1, 2]],
        [[0, 1, 2], [1, 2], [2]],
    ]


def test_M_boules_rejects_non_symmetric_dissimilarities():
    try:
        M_boules([[0, 1], [2, 0]])
    except ValueError as error:
        assert "symmetric" in str(error)
    else:
        raise AssertionError("Expected ValueError for asymmetric matrix")


def test_fusion_intersects_unions_over_all_columns():
    M_b = [
        [[0], [0], [0]],
        [[1], [1], [1]],
        [[2], [2], [2]],
    ]

    assert fusion(M_b) == [
        [[0], [0, 1], [0, 2]],
        [[0, 1], [1], [1, 2]],
        [[0, 2], [1, 2], [2]],
    ]


def test_fusion_rejects_non_square_matrix():
    try:
        fusion([[[0], [1]]])
    except ValueError as error:
        assert "square" in str(error)
    else:
        raise AssertionError("Expected ValueError for non-square matrix")


def test_convex_repeats_fusion_until_stable_without_mutating_input():
    M_b = [
        [[0], [0, 1], [0, 2], [0, 3]],
        [[0, 1], [1], [1, 2], [1, 3]],
        [[0, 2], [1, 2], [2], [0, 2, 3]],
        [[0, 3], [1, 3], [0, 2, 3], [3]],
    ]
    original = [[cell.copy() for cell in row] for row in M_b]

    assert convex(M_b) == [
        [[0], [0, 1], [0, 2], [0, 3]],
        [[0, 1], [1], [1, 2], [1, 3]],
        [[0, 2], [1, 2], [2], [2, 3]],
        [[0, 3], [1, 3], [2, 3], [3]],
    ]
    assert M_b == original
























