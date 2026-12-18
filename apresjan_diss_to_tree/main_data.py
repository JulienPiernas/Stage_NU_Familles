"""Build and render the joined C/T graph for scikit-learn's Iris dataset."""

from pathlib import Path
import sys

from sklearn import datasets

PROJECT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_DIR / "pipeline"))

from diss_to_part import apresjan, fermeture_transitive
from distances_matrix import distances_matrix_from_data
from main import (
    build_graph_state,
    collect_graph_bags,
    collect_graph_group_unions,
    find_bag_ages,
    find_group_module_ages,
    graph_vertex_ages,
    render_graph_C,
)


def main(output_path=None):
    """Render Iris as a C/T graph with the closure age on every vertex."""
    iris = datasets.load_iris()
    dissimilarities = distances_matrix_from_data(iris.data)
    names = [str(label) for label in iris.target]

    relations = apresjan(dissimilarities)
    transitive_closures = [
        fermeture_transitive(matrix)
        for matrix in relations
    ]
    final_matrices = [closure[-1] for closure in transitive_closures]
    final_state = build_graph_state(final_matrices)

    bag_ages = find_bag_ages(
        transitive_closures,
        collect_graph_bags(final_state),
    )
    group_module_ages = find_group_module_ages(
        transitive_closures,
        collect_graph_group_unions(final_state),
    )
    vertices = final_state["vertices_C_T"]
    edges = final_state["edges_C_T"]
    ages = graph_vertex_ages(
        vertices,
        bag_ages,
        group_module_ages,
    )

    if output_path is None:
        output_path = PROJECT_DIR / "out" / "graph_iris.pdf"
    output = render_graph_C(
        vertices,
        edges,
        output_path,
        names=names,
        output_format="pdf",
        group_label="C_T",
        ages=ages,
        group_labels_by_type=True,
    )
    print(f"Éléments : {len(names)}")
    print(f"Relations Apresjan fermées : {len(transitive_closures)}")
    print(f"Cliques : {len(final_state['cliques'])}")
    print(f"Groupes T : {len(final_state['groups_T'])}")
    print(f"Sommets/arêtes de graph_C_T : {len(vertices)}/{len(edges)}")
    print(f"Graphviz PDF C/T : {output}")
    return output


if __name__ == "__main__":
    main()
