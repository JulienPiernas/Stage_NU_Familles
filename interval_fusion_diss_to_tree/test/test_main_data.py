from types import SimpleNamespace

import main_data


def test_main_data_runs_iris_through_graph_pipeline(monkeypatch):
    iris = SimpleNamespace(
        data=[[1.0, 2.0], [3.0, 4.0]],
        target=[0, 2],
    )
    captured = {}

    monkeypatch.setattr(main_data.datasets, "load_iris", lambda: iris)

    def distances(data):
        captured["data"] = data
        return [[0, 1], [1, 0]]

    monkeypatch.setattr(
        main_data,
        "distances_matrix_from_data",
        distances,
    )

    def build_state(dissimilarities):
        captured["dissimilarities"] = dissimilarities
        return {
            "vertices_C_T": [([[0], [1]], "c"), ([0, 1], "d")],
            "edges_C_T": [(([[0], [1]], "c"), ([0, 1], "d"), "s")],
            "M_inter": [[[], []], [[], []]],
            "M_bag": [[[], []], [[], []]],
            "cliques": [[[0], [1]]],
            "groups_T": [],
        }

    def render(vertices, edges, path, **kwargs):
        captured["render"] = (vertices, edges, path, kwargs)
        return path

    def export(vertices, edges, path):
        captured["export"] = (vertices, edges, path)
        return path

    monkeypatch.setattr(main_data, "build_interval_graph_state", build_state)
    monkeypatch.setattr(main_data, "render_graph_C", render)
    monkeypatch.setattr(main_data, "export_graphs_json", export)

    pdf_output, json_output = main_data.main()

    assert captured["data"] is iris.data
    assert captured["dissimilarities"] == [[0, 1], [1, 0]]
    assert captured["render"][2] == main_data.PROJECT_DIR / "out" / "graph_C_T_iris.pdf"
    assert captured["render"][3] == {
        "names": ["0", "2"],
        "output_format": "pdf",
        "group_label": "C_T",
        "group_labels_by_type": True,
    }
    assert captured["export"][2] == main_data.PROJECT_DIR / "out" / "graphs_iris.json"
    assert pdf_output == captured["render"][2]
    assert json_output == captured["export"][2]
