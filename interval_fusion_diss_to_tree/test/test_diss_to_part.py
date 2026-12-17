from diss_to_inter import (
    Boule,
    M_boules,
    convex,
    fusion,
    Roy_Warshall,
    Roy_Warshall_steps,
    adjacency_power_steps,
    apresjan,
    extract_part,
    extract_modules,
    groups_by_element,
    interval_ages,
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


def test_adjacency_power_steps_accumulate_powers_until_stable():
    B = [
        [False, True, False, False],
        [True, False, True, False],
        [False, True, False, True],
        [False, False, True, False],
    ]

    steps = adjacency_power_steps(B)

    assert len(steps) == 3
    assert steps[0] == B
    assert steps[1][0][2] is True
    assert steps[1][0][3] is False
    assert steps[2][0][3] is True
    assert B[0][2] is False


def test_interval_ages_match_stage_v2_power_stage():
    def matrix_with_edges(edges):
        matrix = [[False] * 4 for _ in range(4)]
        for first, second in edges:
            matrix[first][second] = True
            matrix[second][first] = True
        return matrix

    relations = [matrix_with_edges([]) for _ in range(4)]
    relations[2] = matrix_with_edges([(0, 2), (2, 1)])
    relations[3] = matrix_with_edges([(0, 2), (2, 3), (3, 1)])

    assert interval_ages(relations, {(0, 1)}) == {(0, 1): 2}


def test_interval_ages_returns_zero_without_outsiders_and_none_if_unreached():
    relations = [[[False] * 3 for _ in range(3)] for _ in range(3)]

    assert interval_ages(relations, {(0, 1, 2), (0, 1)}) == {
        (0, 1, 2): 0,
        (0, 1): None,
    }


def test_groups_by_element_matches_example_A():
    matrices = [
        [[False] * 7 for _ in range(7)]
        for _ in range(7)
    ]
    for row, columns in {
        1: {1},
        2: {2},
        3: {3, 4, 5},
        4: {3, 4, 5, 6},
        5: {3, 4, 5, 6},
        6: {4, 5, 6},
    }.items():
        for column in columns:
            matrices[0][row][column] = True

    assert groups_by_element(matrices)[0] == [
        [1], [2], [3], [4], [5], [6], [3, 4, 5], [4, 5, 6], [3, 4, 5, 6]
    ]


def test_extract_modules_adds_ground_set_and_validates_other_centers():
    matrices = [[[False] * 3 for _ in range(3)] for _ in range(3)]
    for row in (1, 2):
        for column in (1, 2):
            matrices[0][row][column] = True

    assert extract_modules(matrices) == [
        [0], [1], [2], [1, 2], [0, 1, 2]
    ]


def test_extract_modules_requires_candidate_together_in_outsider_groups():
    matrices = [[[False] * 4 for _ in range(4)] for _ in range(4)]
    for row in (1, 2):
        for column in (1, 2):
            matrices[0][row][column] = True

    modules = extract_modules(matrices)

    assert [1, 2] not in modules
    assert [0, 1, 2, 3] in modules


def test_extract_modules_accepts_candidate_contained_in_larger_group():
    matrices = [[[False] * 5 for _ in range(5)] for _ in range(5)]
    for outsider in range(5):
        if outsider == 2 or outsider == 3:
            continue
        matrix = matrices[outsider]
        for row in range(5):
            if row == outsider:
                continue
            matrix[row][2] = True
            matrix[row][3] = True
            matrix[row][4] = True

    modules = extract_modules(matrices)

    assert [2, 3] in modules


def test_extract_modules_checks_candidates_not_generated_exactly():
    matrices = [
        [[True] * 5 for _ in range(5)]
        for _ in range(5)
    ]
    candidate = [1, 2, 3]

    assert candidate not in extract_modules(matrices)
    assert candidate in extract_modules(
        matrices,
        candidate_groups=[candidate],
    )


def test_extract_part_builds_connected_component_partitions():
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