from diss_to_part import (
    age,
    apresjan,
    fermeture_transitive,
    extract_part,
    extract_modules,
    groups_by_element,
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


def test_fermeture_transitive():
    B = [
        [False, True, False],
        [True, False, True],
        [False, True, False],
    ]

    steps = fermeture_transitive(B)

    assert len(steps) == 2
    assert all(
        len(matrix) == len(B)
        and all(len(row) == len(B) for row in matrix)
        for matrix in steps
    )
    assert steps[-1][0][2] is True
    assert B == [
        [False, True, False],
        [True, False, True],
        [False, True, False],
    ]


def test_age_returns_first_stage_all_external_matrices_are_classes(monkeypatch):
    def matrix_with_edges(edges):
        matrix = [[False] * 4 for _ in range(4)]
        for first, second in edges:
            matrix[first][second] = True
            matrix[second][first] = True
        return matrix

    relations = [matrix_with_edges([]) for _ in range(4)]
    relations[2] = matrix_with_edges([(0, 2), (2, 1)])
    relations[3] = matrix_with_edges([(0, 2), (2, 3), (3, 1)])
    fermetures = [fermeture_transitive(matrix) for matrix in relations]

    assert age(fermetures, [0, 1], 4) == 2


def test_age_returns_zero_without_outsiders():
    closures = [[[False]]]
    assert age(closures, [0], 1) == 0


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


def test_extract_modules_requires_every_member_pair_related_for_each_outsider():
    matrices = [
        [[True] * 4 for _ in range(4)]
        for _ in range(4)
    ]
    matrices[0][1][2] = False
    matrices[0][2][1] = False

    assert [1, 2] not in extract_modules(
        matrices,
        candidate_groups=[[1, 2]],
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