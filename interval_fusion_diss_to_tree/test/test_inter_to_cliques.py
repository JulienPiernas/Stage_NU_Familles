from inter_to_cliques import (
    Cliques,
    connex,
    graph_C,
    graph_C_T,
    hypergraph,
    hypergraph_from_cliques,
)
from part_to_inter import C_and_T, create_M_inter


def test_Cliques():
    minimal_partitions = [
        [[1], [2]],
        [[0], [2]],
        [[0, 1]],
    ]
    matrix = create_M_inter(minimal_partitions)
    C, _ = C_and_T(minimal_partitions, matrix)

    assert C == [(0, 1), (0, 2), (1, 2)]
    assert Cliques(C, minimal_partitions, matrix) == [
        [[0], [1]],
        [[0, 1], [2]],
    ]


def test_Cliques_deduplicates_bags_and_order():
    minimal_partitions = [
        [[0, 1]],
        [[0, 1]],
    ]
    matrix = [
        [[0], [0, 1]],
        [[0, 1], [1]],
    ]

    assert Cliques([(0, 1), (1, 0)], minimal_partitions, matrix) == [[[0, 1]]]


def test_Cliques_adds_third_bag_when_both_intervals_are_in_C():
    minimal_partitions = [
        [[1], [2]],
        [[0], [2]],
        [[0, 1]],
    ]
    M_inter = [
        [[0], [0, 1], [0, 2]],
        [[0, 1], [1], [1, 2]],
        [[0, 2], [1, 2], [2]],
    ]
    C = [(0, 1), (0, 2), (1, 2)]

    assert Cliques(C, minimal_partitions, M_inter) == [[[0], [1], [2]]]


def test_graph_C_deduplicates_cliques_with_reordered_bags():
    cliques = [
        [[0], [1, 2]],
        [[1, 2], [0]],
    ]

    vertices, edges = graph_C(cliques, [[0, 1, 2]])

    assert vertices == [
        ([[0], [1, 2]], "c"),
        ([0, 1, 2], "d"),
    ]
    assert edges == [
        (([[0], [1, 2]], "c"), ([0, 1, 2], "d"), "d"),
    ]


def test_hypergraph():
    minimal_partitions = [
        [[1], [2]],
        [[0], [2]],
        [[0, 1]],
        [],
    ]
    matrix = create_M_inter(minimal_partitions)
    cliques = [
        [[0], [1]],
        [[1, 0], [2]],
        [[0, 1], [2]],
    ]

    assert hypergraph(minimal_partitions, matrix, cliques) == (
        [0, 1, 2, 3],
        [[0], [1], [0, 1], [2]],
    )


def test_hypergraph_from_cliques_uses_supplied_vertices():
    assert hypergraph_from_cliques(
        range(4),
        [[[0], [1, 2]], [[2, 1]]],
    ) == ([0, 1, 2, 3], [[0], [1, 2]])


def test_connex():
    H = (
        [0, 1, 2, 3, 4],
        [[0, 1], [1, 2], [3, 4]],
    )

    assert connex(H) == [[0, 1, 2], [3, 4]]


def test_connex_includes_isolated_vertices():
    H = (
        [0, 1, 2, 3],
        [[0, 1], [2]],
    )

    assert connex(H) == [[0, 1], [2], [3]]


def test_graph_C():
    cliques = [
        [[0, 1], [2]],
        [[3, 4]],
    ]
    components = [[0, 1, 2], [3, 4]]

    vertices, edges = graph_C(cliques, components)

    assert vertices == [
        ([[0, 1], [2]], "c"),
        ([[3, 4]], "c"),
        ([0, 1, 2], "d"),
        ([3, 4], "s"),
    ]
    assert edges == [
        (([[0, 1], [2]], "c"), ([0, 1, 2], "d"), "d"),
        (([[3, 4]], "c"), ([3, 4], "s"), "s"),
    ]


def test_graph_C_double_dominates_when_component_equals_and_contains_bags():
    cliques = [[[0, 1, 2], [0, 1]]]
    components = [[0, 1, 2]]

    vertices, edges = graph_C(cliques, components)

    assert vertices == [
        ([[0, 1], [0, 1, 2]], "c"),
        ([0, 1, 2], "d"),
    ]
    assert edges == [
        (([[0, 1], [0, 1, 2]], "c"), ([0, 1, 2], "d"), "d"),
    ]


def test_graph_C_component_type_double_dominates_across_cliques():
    cliques = [
        [[0, 1]],
        [[0]],
    ]
    components = [[0, 1]]

    vertices, edges = graph_C(cliques, components)

    assert vertices[-1] == ([0, 1], "d")
    assert edges == [
        (([[0, 1]], "c"), ([0, 1], "d"), "s"),
        (([[0]], "c"), ([0, 1], "d"), "s"),
    ]


def test_graph_C_T_joins_both_group_types_through_shared_C_component():
    cliques = [[[0], [1]]]
    T_groups = [[[0, 1]]]
    components_C = [[0, 1]]

    vertices, edges = graph_C_T(cliques, T_groups, components_C)

    clique_vertex = ([[0], [1]], "c")
    T_vertex = ([[0, 1]], "t")
    component_vertex = ([0, 1], "d")
    assert vertices == [clique_vertex, T_vertex, component_vertex]
    assert edges == [
        (clique_vertex, component_vertex, "d"),
        (T_vertex, component_vertex, "s"),
    ]


def test_graph_C_T_promotes_component_without_changing_exact_match_edge():
    cliques = [[[0, 1, 2], [0, 1]]]
    T_groups = [[[0, 1]]]

    vertices, edges = graph_C_T(cliques, T_groups, [[0, 1, 2]])

    component_vertex = ([0, 1, 2], "d")
    assert vertices[-1] == component_vertex
    assert edges == [
        (([[0, 1], [0, 1, 2]], "c"), component_vertex, "s"),
        (([[0, 1]], "t"), component_vertex, "s"),
    ]


def test_graph_C_T_keeps_T_groups_when_there_are_no_C_cliques():
    T_group = ([[0], [1]], "t")

    vertices, edges = graph_C_T([], [[[0], [1]]], [[0, 1]])

    assert vertices == [T_group, ([0, 1], "d")]
    assert edges == [(T_group, ([0, 1], "d"), "d")]