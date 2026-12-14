import json
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from main import (
    export_graph_C_json,
    load_dissimilarity_matrix,
    record_first_seen,
    render_graph_C,
    vertex_age_key,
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


def test_export_graph_C_json():
    clique = ([[0, 1], [2]], "c")
    component = ([0, 2], "d")
    vertices = [clique, component]
    edges = [(clique, component, "d")]

    with tempfile.TemporaryDirectory() as temp_dir:
        output = export_graph_C_json(
            vertices,
            edges,
            Path(temp_dir) / "graph.json",
        )
        document = json.loads(output.read_text(encoding="utf-8"))

    assert document == {
        "vertices": [
            {"id": "v0", "type": "c", "bags": [[0, 1], [2]]},
            {"id": "v1", "type": "d", "elements": [0, 2]},
        ],
        "edges": [{"source": "v0", "target": "v1", "type": "d"}],
    }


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


def test_export_graph_T_json_preserves_group_bags():
    group = ([[0], [1]], "t")

    with tempfile.TemporaryDirectory() as temp_dir:
        output = export_graph_C_json(
            [group],
            [],
            Path(temp_dir) / "graph_t.json",
        )
        document = json.loads(output.read_text(encoding="utf-8"))

    assert document["vertices"] == [
        {"id": "v0", "type": "t", "bags": [[0], [1]]}
    ]


def test_export_graph_json_includes_vertex_age():
    component = ([0, 1], "d")
    ages = {vertex_age_key(component): 3}

    with tempfile.TemporaryDirectory() as temp_dir:
        output = export_graph_C_json(
            [component],
            [],
            Path(temp_dir) / "aged.json",
            ages=ages,
        )
        document = json.loads(output.read_text(encoding="utf-8"))

    assert document["vertices"] == [
        {"id": "v0", "type": "d", "age": 3, "elements": [0, 1]}
    ]


def test_record_first_seen_keeps_the_earliest_vertex_age():
    clique = ([[0], [1]], "c")
    ages = {}

    record_first_seen(ages, [clique], 1)
    record_first_seen(ages, [clique], 4)

    assert ages == {vertex_age_key(clique): 1}
