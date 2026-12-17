"""Build and render the joined C/T graph."""

import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_DIR / "pipeline"))

from diss_to_part import (
    apresjan,
    fermeture_transitive,
)

from render_graph import (
    load_dissimilarity_matrix,
    render_graph_C,
    export_graphs_json,
    build_graph_state,
    collect_graph_bags,
    find_bag_ages,
    find_group_module_ages,
    component_first_connected_ages,
    collect_graph_group_unions,
    graph_vertex_ages)




def main():
    project_dir = PROJECT_DIR
    matrix_path = project_dir / "in" / "exemple.mat"
    names, dissimilarities = load_dissimilarity_matrix(matrix_path)
    dataset_name = matrix_path.stem

    relations = apresjan(dissimilarities)
    fermetures_transitives = [
        fermeture_transitive(matrix)
        for matrix in relations
    ]
    final_matrices = [
        fermeture[-1]
        for fermeture in fermetures_transitives
    ]
    final_state = build_graph_state(final_matrices)
    bag_ages = find_bag_ages(
        fermetures_transitives,
        collect_graph_bags(final_state),
    )
    group_module_ages = find_group_module_ages(
        fermetures_transitives,
        collect_graph_group_unions(final_state),
    )
    component_ages_C = component_first_connected_ages(
        final_state["components_C"],
        [
            bag
            for group in final_state["cliques"]
            for bag in group
        ],
        bag_ages,
    )
    vertices_joined = final_state["vertices_C_T"]
    edges_joined = final_state["edges_C_T"]
    ages_joined = graph_vertex_ages(
        vertices_joined,
        bag_ages,
        component_ages_C,
        group_module_ages,
    )

    cliques = final_state["cliques"]
    T_groups_result = final_state["groups_T"]

    output = render_graph_C(
        vertices_joined,
        edges_joined,
        project_dir / "out" / f"graph_C_T_{dataset_name}.pdf",
        names=names,
        output_format="pdf",
        group_label="C_T",
        ages=ages_joined,
        group_labels_by_type=True,
    )
    json_output = export_graphs_json(
        vertices_joined,
        edges_joined,
        project_dir / "out" / f"graphs_{dataset_name}.json",
        ages=ages_joined,
    )
    print(f"Éléments : {len(names)}")
    print(f"Relations Apresjan fermées : {len(fermetures_transitives)}")
    print(f"Cliques : {len(cliques)}")
    print(f"Groupes T : {len(T_groups_result)}")
    print(f"Sommets/arêtes de graph_C_T : {len(vertices_joined)}/{len(edges_joined)}")
    print(f"Graphviz PDF C/T : {output}")
    print(f"Graph JSON C/T : {json_output}")


if __name__ == "__main__":
    main()