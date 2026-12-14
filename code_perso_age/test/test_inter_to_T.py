import pytest

from inter_to_T import T_graph, T_groups, part


def test_part_builds_disjoint_bags_covering_the_interval():
    minimal_partition = [
        [[0], [1], [2], [3]],
        [[0, 2], [1], [3]],
        [[0], [1], [2], [3]],
        [[0], [1], [2], [3]],
    ]
    M_inter = [[list(range(4)) for _ in range(4)] for _ in range(4)]
    for index in range(4):
        M_inter[index][index] = [index]

    result = part((0, 1), M_inter, minimal_partition)

    assert result == [[0, 2], [1], [3]]
    assert all(
        set(first).isdisjoint(second)
        for index, first in enumerate(result)
        for second in result[index + 1 :]
    )
    assert set().union(*(set(bag) for bag in result)) == set(M_inter[0][1])


def test_part_rejects_intersecting_bags():
    minimal_partition = [
        [[0, 1], [2], [3]],
        [[0, 1, 2], [3]],
        [[0], [1], [2], [3]],
        [[0], [1], [2], [3]],
    ]
    M_inter = [[list(range(4)) for _ in range(4)] for _ in range(4)]
    for index in range(4):
        M_inter[index][index] = [index]

    with pytest.raises(ValueError, match="bags overlap"):
        part((0, 1), M_inter, minimal_partition)


def test_part_uses_bag_relative_to_y_when_bag_relative_to_x_overlaps():
    minimal_partition = [
        [[0, 2], [1], [3]],
        [[0], [1], [2, 3]],
        [[0], [1], [2], [3]],
        [[0], [1], [2], [3]],
    ]
    M_inter = [[list(range(4)) for _ in range(4)] for _ in range(4)]
    for index in range(4):
        M_inter[index][index] = [index]

    result = part((0, 1), M_inter, minimal_partition)

    assert result == [[0], [1], [2, 3]]
    assert all(
        set(first).isdisjoint(second)
        for index, first in enumerate(result)
        for second in result[index + 1 :]
    )
    assert set().union(*(set(current_bag) for current_bag in result)) == set(
        M_inter[0][1]
    )


def test_part_restricts_candidate_bags_to_target_interval():
    minimal_partition = [
        [[0], [1], [2, 3]],
        [[0], [1], [2], [3]],
        [[0], [1], [2], [3]],
        [[0], [1], [2], [3]],
    ]
    M_inter = [[list(range(4)) for _ in range(4)] for _ in range(4)]
    for index in range(4):
        M_inter[index][index] = [index]
    M_inter[0][1] = [0, 1, 2]
    M_inter[1][0] = [0, 1, 2]

    result = part((0, 1), M_inter, minimal_partition)

    assert result == [[0], [1], [2]]


def test_part_rejects_invalid_interval_indices():
    with pytest.raises(ValueError, match="out-of-range"):
        part((0, 2), [[[], []], [[], []]], [[[0], [1]], [[0], [1]]])


def test_T_groups_builds_and_deduplicates_bag_groups():
    minimal_partition = [
        [[0], [1], [2], [3]],
        [[0, 2], [1], [3]],
        [[0], [1], [2], [3]],
        [[0], [1], [2], [3]],
    ]
    M_inter = [[list(range(4)) for _ in range(4)] for _ in range(4)]
    for index in range(4):
        M_inter[index][index] = [index]

    assert T_groups(
        [(0, 1), (1, 0)],
        minimal_partition,
        M_inter,
    ) == [((0, 2), (1,), (3,))]


def test_T_graph_uses_t_group_vertices_and_double_incidence():
    groups = [((0, 1), (2,))]
    components = [[0, 1, 2], [3]]

    vertices, edges = T_graph(groups, components)

    assert vertices == [
        ([[0, 1], [2]], "t"),
        ([0, 1, 2], "d"),
        ([3], "s"),
    ]
    assert edges == [
        (([[0, 1], [2]], "t"), ([0, 1, 2], "d"), "d"),
    ]
