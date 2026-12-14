import json
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from main import (
    bag_age_key,
    build_graph_state,
    collect_graph_bags,
    component_first_connected_ages,
    export_graph_C_json,
    find_bag_ages,
    graph_vertex_ages,
    load_dissimilarity_matrix,
    render_graph_C,
    vertex_age_key,
)
from diss_to_part import Roy_Warshall, apresjan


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


def test_export_graph_json_marks_indeterminate_age():
    component = ([0, 1], "d")

    with tempfile.TemporaryDirectory() as temp_dir:
        output = export_graph_C_json(
            [component],
            [],
            Path(temp_dir) / "unknown_age.json",
            ages={vertex_age_key(component): None},
        )
        document = json.loads(output.read_text(encoding="utf-8"))

    assert document["vertices"] == [
        {"id": "v0", "type": "d", "age": None, "elements": [0, 1]}
    ]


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
        project_dir / filename
    )
    relations = apresjan(dissimilarities)
    final_state = build_graph_state(
        [Roy_Warshall(matrix) for matrix in relations],
        len(names),
    )

    bags = collect_graph_bags(final_state)
    ages = find_bag_ages(
        relations,
        bags,
    )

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
