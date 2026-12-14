from diss_to_part import (
    Roy_Warshall,
    Roy_Warshall_steps,
    apresjan,
    boolean_matrix_powers,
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


def test_Roy_Warshall_steps_include_initial_matrix_and_each_pivot():
    B = [
        [False, True, False],
        [True, False, True],
        [False, True, False],
    ]

    steps = Roy_Warshall_steps(B)

    assert len(steps) == 4
    assert steps[0] == B
    assert steps[1][1][1] is True
    assert steps[2][0][2] is True
    assert steps[-1] == Roy_Warshall(B)
    steps[0][0][0] = True
    assert B[0][0] is False


def test_boolean_matrix_powers_returns_exact_powers_without_mutating_input():
    B = [
        [False, True, False],
        [True, False, True],
        [False, True, False],
    ]

    assert boolean_matrix_powers(B, 2) == [
        [
            [False, True, False],
            [True, False, True],
            [False, True, False],
        ],
        [
            [True, False, True],
            [False, True, False],
            [True, False, True],
        ],
    ]
    assert B == [
        [False, True, False],
        [True, False, True],
        [False, True, False],
    ]


def test_extract_part_groups_identical_adjacency_profiles():
    matrices = []
    for excluded in range(4):
        matrix = [[False] * 4 for _ in range(4)]
        for index in range(4):
            if index != excluded:
                matrix[index][index] = True
        matrices.append(matrix)

    matrices[0][1][2] = True
    matrices[0][2][1] = True

    assert extract_part(matrices) == [
        [[1, 2], [3]],
        [[0], [2], [3]],
        [[0], [1], [3]],
        [[0], [1], [2]],
    ]