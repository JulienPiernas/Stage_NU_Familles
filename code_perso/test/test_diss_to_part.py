from diss_to_part import (
    Roy_Warshall,
    apresjan,
    extract_part,
)


def test_apresjan():
    D = [
        [0, 2, 4],
        [2, 0, 1],
        [4, 1, 0],
    ]

    assert apresjan(D) == [
        [
            [False, False, False],
            [False, True, True],
            [False, True, True],
        ],
        [
            [True, False, False],
            [False, False, False],
            [False, False, True],
        ],
        [
            [True, False, False],
            [False, True, False],
            [False, False, False],
        ],
    ]
    assert D == [
        [0, 2, 4],
        [2, 0, 1],
        [4, 1, 0],
    ]


def test_Roy_Warshall():
    B = [
        [False, True, False],
        [True, False, True],
        [False, True, False],
    ]

    assert Roy_Warshall(B) == [
        [True, True, True],
        [True, True, True],
        [True, True, True],
    ]
    assert B == [
        [False, True, False],
        [True, False, True],
        [False, True, False],
    ]


def test_extract_part():
    def matrix_with_pairs(excluded, pairs):
        matrix = [[False] * 4 for _ in range(4)]
        for j in range(4):
            matrix[excluded][j] = True
            matrix[j][excluded] = True
        for j, k in pairs:
            matrix[j][k] = True
            matrix[k][j] = True
        return matrix

    matrices = [
        matrix_with_pairs(0, [(1, 2)]),
        matrix_with_pairs(1, [(0, 3)]),
        matrix_with_pairs(2, [(0, 3)]),
        matrix_with_pairs(3, [(0, 2)]),
    ]

    assert extract_part(matrices) == [
        [[1, 2], [3]],
        [[0, 3], [2]],
        [[0, 3], [1]],
        [[0, 2], [1]],
    ]