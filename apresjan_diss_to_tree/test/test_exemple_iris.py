import main_data as exemple_iris


def test_iris_example_builds_aged_joined_graph(monkeypatch, tmp_path):
    captured = {}

    def fake_render(vertices, edges, output_path, **kwargs):
        captured.update(
            vertices=vertices,
            edges=edges,
            output_path=output_path,
            **kwargs,
        )
        return str(output_path)

    monkeypatch.setattr(exemple_iris, "render_graph_C", fake_render)

    output = exemple_iris.main(tmp_path / "graph_iris.pdf")

    assert output == str(tmp_path / "graph_iris.pdf")
    assert len(captured["names"]) == 150
    assert captured["names"][:3] == ["0", "0", "0"]
    assert captured["group_label"] == "C_T"
    assert captured["group_labels_by_type"] is True
    assert captured["output_format"] == "pdf"
    assert captured["ages"]
    assert {kind for _, kind in captured["vertices"]} >= {"c", "t"}
