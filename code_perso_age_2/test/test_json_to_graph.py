import pytest

from json_to_graph import graph_from_go_export


def test_graph_from_go_export_builds_graph_from_clique_bags():
    document = {
        "format_version": 1,
        "elements": [{"index": index, "label": str(index)} for index in range(4)],
        "intervals": {"original": [], "nu": []},
        "maxima": [
            {"type": "M", "elements": [0, 1], "maximal_intervals": [], "bags": []},
            {
                "type": "C",
                "elements": [0, 1, 2],
                "maximal_intervals": [[0, 1], [1, 2]],
                "bags": [[0, 1], [1, 2]],
            },
        ],
    }

    vertices, edges = graph_from_go_export(document)

    assert vertices == [
        ([[0, 1], [1, 2]], "c"),
        ([0, 1, 2], "d"),
        ([3], "s"),
    ]
    assert edges == [
        (([[0, 1], [1, 2]], "c"), ([0, 1, 2], "d"), "d"),
    ]


def test_graph_from_go_export_rejects_out_of_range_bag_element():
    document = {
        "format_version": 1,
        "elements": [{"index": 0, "label": "only"}],
        "maxima": [{"type": "C", "bags": [[1]]}],
    }

    with pytest.raises(ValueError, match="valid element indices"):
        graph_from_go_export(document)
