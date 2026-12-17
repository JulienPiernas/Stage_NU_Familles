from part_to_inter import (
    Intersection,
    Partitions_Minimales,
    C_and_T,
    bag,
    create_M_inter,
    inter_to_bags,
    inter,
)
from diss_to_inter import M_boules, convex


def test_Intersection():
    PA = [[0, 1], [2, 3]]
    PB = [[1, 2], [3, 4]]

    assert Intersection(PA, PB) == [[1], [2], [3]]


def test_Partitions_Minimales():
    P = [
        [[1, 2, 3]],
        [[0, 2], [3]],
        [[0, 1], [3]],
        [[0], [1], [2]],
    ]

    assert Partitions_Minimales(P) == [
        [[1, 2, 3]],
        [[0], [2], [3]],
        [[0], [1], [3]],
        [[0], [1], [2]],
    ]


def test_inter():
    minimal_partitions = [
        [[1], [2]],
        [[0], [2]],
        [[0, 1]],
    ]

    assert inter(minimal_partitions, 0, 1) == [0, 1]
    assert inter(minimal_partitions, 0, 2) == [0, 1, 2]
    assert inter(minimal_partitions, 1, 1) == [1]


def test_create_M_inter():
    minimal_partitions = [
        [[1], [2]],
        [[0], [2]],
        [[0, 1]],
    ]

    matrix = create_M_inter(minimal_partitions)

    assert matrix == [
        [[0], [0, 1], [0, 1, 2]],
        [[0, 1], [1], [1, 0, 2]],
        [[0, 1, 2], [1, 0, 2], [2]],
    ]
    assert all(
        matrix[x][y] == matrix[y][x]
        for x in range(len(matrix))
        for y in range(len(matrix))
    )


def test_bag():
    minimal_partitions = [
        [[1], [2]],
        [[0], [2]],
        [[0, 1]],
    ]
    matrix = create_M_inter(minimal_partitions)

    assert bag(minimal_partitions, 0, 1, matrix) == [0]
    assert bag(minimal_partitions, 0, 2, matrix) == [0, 1]


def test_inter_to_bags_from_convex_interval_matrix():
    M_inter = [
        [[0], [0, 1], [0, 1, 2]],
        [[0, 1], [1], [1, 2]],
        [[0, 1, 2], [1, 2], [2]],
    ]
    original = [[cell.copy() for cell in row] for row in M_inter]

    assert inter_to_bags(M_inter) == [
        [[0], [0], [0, 1]],
        [[1], [1], [1]],
        [[1, 2], [2], [2]],
    ]
    assert M_inter == original


def test_inter_to_bags_accepts_convex_output():
    dissimilarities = [
        [0, 2, 4],
        [2, 0, 3],
        [4, 3, 0],
    ]
    M_inter = convex(M_boules(dissimilarities))

    assert inter_to_bags(M_inter) == [
        [[0], [0], [0, 1]],
        [[1], [1], [1]],
        [[1, 2], [2], [2]],
    ]


def test_inter_to_bags_uses_only_intervals_with_x_without_y():
    M_inter = [
        [[0], [0, 1], [0, 2]],
        [[0, 1], [1], [1, 2]],
        [[0, 2], [1, 2], [2]],
    ]

    assert inter_to_bags(M_inter)[0][1] == [0]
    assert inter_to_bags(M_inter)[1][0] == [1]


def test_inter_to_bags_rejects_non_square_matrix():
    try:
        inter_to_bags([[[0], [0, 1]]])
    except ValueError as error:
        assert "square" in str(error)
    else:
        raise AssertionError("Expected ValueError for non-square M_inter")


def test_inter_to_bags_rejects_invalid_interval_elements():
    try:
        inter_to_bags([[[0], [0, 2]], [[0, 1], [1]]])
    except ValueError as error:
        assert "valid element indices" in str(error)
    else:
        raise AssertionError("Expected ValueError for invalid interval index")


def test_C_and_T():
    minimal_partitions = [
        [[1], [2]],
        [[0], [2]],
        [[0], [1]],
    ]
    matrix = create_M_inter(minimal_partitions)

    assert C_and_T(minimal_partitions, matrix) == (
        [],
        [(0, 1), (0, 2), (1, 2)],
    )


def test_C_and_T_ignores_overlapping_bags():
    minimal_partitions = [
        [[1, 2]],
        [[0, 2]],
        [[0], [1]],
    ]
    matrix = create_M_inter(minimal_partitions)

    assert C_and_T(minimal_partitions, matrix) == (
        [(0, 2), (1, 2)],
        [],
    )
