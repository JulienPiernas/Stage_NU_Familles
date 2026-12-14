from part_to_inter import (
    Intersection,
    Partitions_Minimales,
    C_and_T,
    bag,
    create_M_inter,
    inter,
)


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
