"""Build the joined C/T graph for scikit-learn's Iris dataset."""

import sys
from pathlib import Path

from sklearn import datasets


PROJECT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_DIR / "pipeline"))

from distances_matrix import distances_matrix_from_data
from render_graph import (
    build_interval_graph_state,
    export_graphs_json,
    render_graph_C,
)


def main():
    """Construct Iris dissimilarities and render/export its C/T graph."""
    iris = datasets.load_iris()
    dissimilarities = distances_matrix_from_data(iris.data)
    names = [str(label) for label in iris.target]

    final_state = build_interval_graph_state(dissimilarities)
    vertices = final_state["vertices_C_T"]
    edges = final_state["edges_C_T"]
    dataset_name = "iris"

    pdf_output = render_graph_C(
        vertices,
        edges,
        PROJECT_DIR / "out" / f"graph_C_T_{dataset_name}.pdf",
        names=names,
        output_format="pdf",
        group_label="C_T",
        group_labels_by_type=True,
    )
    json_output = export_graphs_json(
        vertices,
        edges,
        PROJECT_DIR / "out" / f"graphs_{dataset_name}.json",
    )

    print(f"Éléments : {len(names)}")
    print(f"Cellules d'intervalles : {len(final_state['M_inter']) ** 2}")
    print(f"Cellules de bags : {len(final_state['M_bag']) ** 2}")
    print(f"Cliques : {len(final_state['cliques'])}")
    print(f"Groupes T : {len(final_state['groups_T'])}")
    print(f"Sommets/arêtes de graph_C_T : {len(vertices)}/{len(edges)}")
    print(f"Graphviz PDF C/T : {pdf_output}")
    print(f"Graph JSON C/T : {json_output}")
    return pdf_output, json_output


if __name__ == "__main__":
    main()
