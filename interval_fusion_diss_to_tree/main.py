"""Build and render the joined C/T graph."""

import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_DIR / "pipeline"))

from render_graph import (
    build_interval_graph_state,
    export_graphs_json,
    load_dissimilarity_matrix,
    render_graph_C,
)


def main():
    project_dir = PROJECT_DIR
    matrix_path = project_dir / "in" / "exemple.mat"
    names, dissimilarities = load_dissimilarity_matrix(matrix_path)
    dataset_name = matrix_path.stem

    final_state = build_interval_graph_state(dissimilarities)
    vertices_joined = final_state["vertices_C_T"]
    edges_joined = final_state["edges_C_T"]

    cliques = final_state["cliques"]
    T_groups_result = final_state["groups_T"]

    output = render_graph_C(
        vertices_joined,
        edges_joined,
        project_dir / "out" / f"graph_C_T_{dataset_name}.pdf",
        names=names,
        output_format="pdf",
        group_label="C_T",
        group_labels_by_type=True,
    )
    json_output = export_graphs_json(
        vertices_joined,
        edges_joined,
        project_dir / "out" / f"graphs_{dataset_name}.json",
    )
    print(f"Éléments : {len(names)}")
    print(f"Cellules d'intervalles : {len(final_state['M_inter']) ** 2}")
    print(f"Cellules de bags : {len(final_state['M_bag']) ** 2}")
    print(f"Cliques : {len(cliques)}")
    print(f"Groupes T : {len(T_groups_result)}")
    print(f"Sommets/arêtes de graph_C_T : {len(vertices_joined)}/{len(edges_joined)}")
    print(f"Graphviz PDF C/T : {output}")
    print(f"Graph JSON C/T : {json_output}")


if __name__ == "__main__":
    main()
