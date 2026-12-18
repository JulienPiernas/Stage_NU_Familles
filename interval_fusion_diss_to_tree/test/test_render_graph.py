import json
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from render_graph import (
    build_interval_graph_state,
    export_graphs_json,
    load_dissimilarity_matrix,
    load_graphs_json,
    render_graph_C,
)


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






def test_load_graphs_json_rejects_missing_graph():
    with tempfile.TemporaryDirectory() as temp_dir:
        path = Path(temp_dir) / "graphs.json"
        path.write_text(json.dumps({"graph_C": {"vertices": [], "edges": []}}))

        with pytest.raises(ValueError, match="graph_C_T"):
            load_graphs_json(path)


















