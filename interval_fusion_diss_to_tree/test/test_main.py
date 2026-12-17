import json
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from main import (
    bag_age_key,
    build_interval_graph_state,
    collect_graph_bags,
    collect_graph_group_unions,
    component_first_connected_ages,
    export_graphs_json,
    find_bag_ages,
    find_group_module_ages,
    graph_vertex_ages,
    load_dissimilarity_matrix,
    load_graphs_json,
    render_graph_C,
    vertex_age_key,
)
from diss_to_inter import Roy_Warshall, apresjan


def test_load_dissimilarity_matrix_accepts_decimal_distances():
    with tempfile.TemporaryDirectory() as temp_dir:
        matrix_path = Path(temp_dir) / "decimal.mat"
        matrix_path.write_text(
            "A 0\nB 1.5 0\nC 2.25 3.75 0\n",
            encoding="utf-8",
        )

        names, matrix = load_dissimilarity_matrix(matrix_path)

    assert names == ["A", "B", "C"]
    assert matrix == [
        [0, 1.5, 2.25],
        [1.5, 0, 3.75],
        [2.25, 3.75, 0],
    ]


def test_load_dissimilarity_matrix_accepts_upper_triangle():
    with tempfile.TemporaryDirectory() as temp_dir:
        matrix_path = Path(temp_dir) / "upper.mat"
        matrix_path.write_text(
            "A 0 1.5 2.25\nB 0 3.75\nC 0\n",
            encoding="utf-8",
        )

        names, matrix = load_dissimilarity_matrix(matrix_path)

    assert names == ["A", "B", "C"]
    assert matrix == [
        [0, 1.5, 2.25],
        [1.5, 0, 3.75],
        [2.25, 3.75, 0],
    ]


def test_build_interval_graph_state_uses_balls_bags_and_combined_graph():
    dissimilarities = [
        [0, 8, 8],
        [8, 0, 8],
        [8, 8, 0],
    ]

    state = build_interval_graph_state(dissimilarities)

    assert state["M_inter"] == [
        [[0], [0, 1, 2], [0, 1, 2]],
        [[0, 1, 2], [1], [0, 1, 2]],
        [[0, 1, 2], [0, 1, 2], [2]],
    ]
    assert state["M_bag"] == [
        [[0], [0], [0]],
        [[1], [1], [1]],
        [[2], [2], [2]],
    ]
    assert state["C"] == []
    assert state["T"] == [(0, 1), (0, 2), (1, 2)]
    assert state["groups_T"] == [((0,), (1,), (2,))]
    assert state["vertices_C_T"] == [
        ([[0], [1], [2]], "t"),
        ([0], "s"),
        ([1], "s"),
        ([2], "s"),
    ]


def test_build_interval_graph_state_builds_C_cliques_from_bags():
    dissimilarities = [
        [0, 2, 4],
        [2, 0, 3],
        [4, 3, 0],
    ]

    state = build_interval_graph_state(dissimilarities)

    assert state["C"] == [(0, 1), (1, 2)]
    assert state["T"] == []
    assert state["cliques"] == [[[0], [1]], [[1], [2]]]
    assert state["components_C"] == [[0], [1], [2]]


def test_render_graph_C_shows_node_elements():
    clique = ([[0, 1], [2]], "c")
    component = ([0, 2], "d")
    vertices = [clique, component]
    edges = [(clique, component, "d")]

    with tempfile.TemporaryDirectory() as temp_dir:
        output = render_graph_C(
            vertices,
            edges,
            Path(temp_dir) / "graph.svg",
        )
        root = ET.parse(output).getroot()

    visible_text = " ".join(
        element.text or ""
        for element in root.iter()
        if element.tag.endswith("text")
    )
    assert "{0, 1}" in visible_text
    assert "{2}" in visible_text
    assert "{0, 2}" in visible_text
    assert "Alpha" not in visible_text


def test_export_graphs_json_keeps_only_joined_graph_and_ages():
    clique = ([[0, 1], [2]], "c")
    component = ([0, 2], "d")
    group_t = ([[0], [1]], "t")
    vertices = [clique, group_t, component]
    edges = [(clique, component, "d"), (group_t, component, "s")]
    ages = {
        vertex_age_key(clique): 2,
        vertex_age_key(group_t): 3,
        vertex_age_key(component): 4,
    }

    with tempfile.TemporaryDirectory() as temp_dir:
        output = export_graphs_json(
            vertices,
            edges,
            Path(temp_dir) / "graphs.json",
            ages=ages,
        )
        document = json.loads(output.read_text(encoding="utf-8"))
        graphs = load_graphs_json(output)

    assert set(document) == {"graph_C_T"}
    assert document["graph_C_T"]["vertices"] == [
        {"id": "v0", "type": "c", "age": 2, "bags": [[0, 1], [2]]},
        {"id": "v1", "type": "t", "age": 3, "bags": [[0], [1]]},
        {"id": "v2", "type": "d", "age": 4, "elements": [0, 2]},
    ]
    assert graphs["graph_C_T"] == (vertices, edges, ages)


def test_render_graph_C_can_render_pdf():
    clique = ([[0], [1]], "c")
    component = ([0, 1], "d")

    with tempfile.TemporaryDirectory() as temp_dir:
        output = render_graph_C(
            [clique, component],
            [(clique, component, "d")],
            Path(temp_dir) / "graph.pdf",
            output_format="pdf",
        )

        assert Path(output).read_bytes().startswith(b"%PDF")


def test_render_graph_C_labels_joined_group_types_separately():
    clique = ([[0]], "c")
    T_group = ([[1]], "t")
    component = ([0, 1], "d")

    with tempfile.TemporaryDirectory() as temp_dir:
        output = render_graph_C(
            [clique, T_group, component],
            [(T_group, component, "s")],
            Path(temp_dir) / "joined.svg",
            group_labels_by_type=True,
        )
        root = ET.parse(output).getroot()

    visible_text = " ".join(
        element.text or ""
        for element in root.iter()
        if element.tag.endswith("text")
    )
    assert "C1" in visible_text
    assert "T1" in visible_text
    assert "D1" in visible_text


def test_render_graph_C_colors_T_groups_pink_but_components_standard():
    T_group = ([[0], [1]], "t")
    component = ([0, 1], "s")

    with tempfile.TemporaryDirectory() as temp_dir:
        output = render_graph_C(
            [T_group, component],
            [],
            Path(temp_dir) / "joined_colors.svg",
            group_labels_by_type=True,
        )
        root = ET.parse(output).getroot()

    node_fills = {}
    for node in root.iter():
        if not (node.tag.endswith("g") and node.attrib.get("class") == "node"):
            continue
        title = next(child.text for child in node if child.tag.endswith("title"))
        shape = next(
            child
            for child in node.iter()
            if child.tag.endswith(("polygon", "ellipse"))
        )
        node_fills[title] = shape.attrib["fill"]

    assert node_fills == {"v0": "#fce4ec", "v1": "#e7f3e8"}


def test_render_graph_C_displays_vertex_age():
    clique = ([[0], [1]], "c")
    component = ([0, 1], "d")
    ages = {
        vertex_age_key(clique): 2,
        vertex_age_key(component): 4,
    }

    with tempfile.TemporaryDirectory() as temp_dir:
        output = render_graph_C(
            [clique, component],
            [(clique, component, "d")],
            Path(temp_dir) / "aged.svg",
            ages=ages,
        )
        root = ET.parse(output).getroot()

    visible_text = " ".join(
        element.text or ""
        for element in root.iter()
        if element.tag.endswith("text")
    )
    assert "Âge: 2" in visible_text
    assert "Âge: 4" in visible_text


def test_render_graph_C_displays_indeterminate_age():
    component = ([0, 1], "d")

    with tempfile.TemporaryDirectory() as temp_dir:
        output = render_graph_C(
            [component],
            [],
            Path(temp_dir) / "unknown_age.svg",
            ages={vertex_age_key(component): None},
        )
        root = ET.parse(output).getroot()

    visible_text = " ".join(
        element.text or ""
        for element in root.iter()
        if element.tag.endswith("text")
    )
    assert "Âge: indéterminé" in visible_text


def test_load_graphs_json_rejects_missing_graph():
    with tempfile.TemporaryDirectory() as temp_dir:
        path = Path(temp_dir) / "graphs.json"
        path.write_text(json.dumps({"graph_C": {"vertices": [], "edges": []}}))

        with pytest.raises(ValueError, match="graph_C_T"):
            load_graphs_json(path)


def test_find_bag_ages_uses_first_matching_stage(monkeypatch):
    stages = [[[False]], [[True]]]

    monkeypatch.setattr(
        "main.Roy_Warshall_steps",
        lambda matrix: stages,
    )
    monkeypatch.setattr(
        "main.extract_modules",
        lambda matrices, candidate_groups=None: [[0, 1]]
        if matrices[0][0][0]
        else [],
    )

    ages = find_bag_ages([[[False]]], {(0, 1)})

    assert ages == {(0, 1): 1}


def test_find_bag_ages_fails_if_a_bag_is_not_a_module_at_final_stage(
    monkeypatch,
):
    monkeypatch.setattr(
        "main.Roy_Warshall_steps",
        lambda matrix: [matrix],
    )
    monkeypatch.setattr(
        "main.extract_modules",
        lambda matrices, candidate_groups=None: [],
    )

    with pytest.raises(ValueError, match="not recognized as modules"):
        find_bag_ages([[[False]]], {(0,)})


@pytest.mark.parametrize(
    "filename",
    ["exemple.mat", "giraudoux.mat", "henley.mat"],
)
def test_all_final_bags_are_recognized_by_full_closure(filename):
    project_dir = Path(__file__).resolve().parents[1]
    names, dissimilarities = load_dissimilarity_matrix(
        project_dir / "in" / filename
    )
    relations = apresjan(dissimilarities)
    final_state = build_interval_graph_state(dissimilarities)

    assert "vertices_C_T" in final_state
    assert not {"vertices_C", "vertices_T", "edges_C", "edges_T"} & set(
        final_state
    )
    bags = collect_graph_bags(final_state)
    try:
        ages = find_bag_ages(relations, bags)
    except ValueError as error:
        assert "not recognized as modules" in str(error)
    else:
        assert set(ages) == bags
        assert all(0 <= age <= len(names) for age in ages.values())


def test_component_age_is_first_stage_all_elements_are_connected():
    ages = component_first_connected_ages(
        [[0, 1, 2]],
        [[0, 1], [1, 2], [0, 2]],
        {
            (0, 1): 2,
            (1, 2): 5,
            (0, 2): 7,
        },
    )

    assert ages == {(0, 1, 2): 5}


def test_component_age_is_indeterminate_when_a_final_bag_is_unaged():
    ages = component_first_connected_ages(
        [[0, 1]],
        [[0, 1]],
        {(0, 1): None},
    )

    assert ages == {(0, 1): None}


def test_group_age_is_the_maximum_bag_age():
    clique = ([[0], [1, 2]], "c")

    ages = graph_vertex_ages(
        [clique],
        {(0,): 1, (1, 2): 4},
        {},
    )

    assert ages == {vertex_age_key(clique): 4}


def test_group_age_is_the_union_module_age(monkeypatch):
    clique = ([[0], [1, 2]], "c")

    ages = graph_vertex_ages(
        [clique],
        {(0,): 1, (1, 2): 4},
        {},
        {(0, 1, 2): 6},
    )

    assert ages == {vertex_age_key(clique): 6}


def test_find_group_module_ages_uses_cumulative_adjacency_powers():
    def matrix_with_edges(edges):
        matrix = [[False] * 4 for _ in range(4)]
        for first, second in edges:
            matrix[first][second] = True
            matrix[second][first] = True
        return matrix

    relations = [matrix_with_edges([]) for _ in range(4)]
    relations[2] = matrix_with_edges([(0, 2), (2, 1)])
    relations[3] = matrix_with_edges([(0, 2), (2, 3), (3, 1)])

    assert find_group_module_ages(relations, {(0, 1)}) == {(0, 1): 2}


@pytest.mark.parametrize(
    "filename",
    ["exemple.mat", "giraudoux.mat", "henley.mat"],
)
def test_all_group_unions_are_recognized_as_modules(filename):
    project_dir = Path(__file__).resolve().parents[1]
    names, dissimilarities = load_dissimilarity_matrix(
        project_dir / "in" / filename
    )
    relations = apresjan(dissimilarities)
    final_state = build_interval_graph_state(dissimilarities)
    unions = collect_graph_group_unions(final_state)

    ages = find_group_module_ages(relations, unions)

    assert set(ages) == unions
