"""Build and render Giraudoux's graph_C example."""

import json
from pathlib import Path
from textwrap import fill

from graphviz import Graph

from diss_to_part import (
    Roy_Warshall,
    Roy_Warshall_steps,
    apresjan,
    extract_modules,
    extract_part,
)
from inter_to_cliques import Cliques, connex, graph_C, hypergraph
from inter_to_T import T_graph, T_groups, T_hypergraph
from part_to_inter import C_and_T, Partitions_Minimales, create_M_inter


def load_dissimilarity_matrix(path):
    """Load a labeled triangular dissimilarity matrix from a text file."""
    rows = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        fields = line.split()
        if not fields:
            continue
        try:
            distances = []
            for value in fields[1:]:
                try:
                    distances.append(int(value))
                except ValueError:
                    distances.append(float(value))
        except ValueError as error:
            raise ValueError(
                f"Invalid distance on line {line_number} of {path}"
            ) from error
        rows.append((fields[0], distances, line_number))

    names = [name for name, _, _ in rows]
    n = len(rows)
    lower_triangular = all(len(distances) == i + 1 for i, (_, distances, _) in enumerate(rows))
    upper_triangular = all(
        len(distances) == n - i
        for i, (_, distances, _) in enumerate(rows)
    )
    if not lower_triangular and not upper_triangular:
        for i, (_, distances, line_number) in enumerate(rows):
            expected = (i + 1, n - i)
            if len(distances) not in expected:
                raise ValueError(
                    f"Expected {expected[0]} (lower) or {expected[1]} "
                    f"(upper) distances on line {line_number} of {path}"
                )
        raise ValueError(
            f"Rows in {path} must use one consistent triangular orientation"
        )

    matrix = [[0] * n for _ in range(n)]
    for i, (name, distances, line_number) in enumerate(rows):
        if lower_triangular:
            for j, distance in enumerate(distances):
                matrix[i][j] = distance
                matrix[j][i] = distance
        else:
            for offset, distance in enumerate(distances):
                j = i + offset
                matrix[i][j] = distance
                matrix[j][i] = distance

    return names, matrix


def vertex_age_key(vertex):
    """Return a stable identity for a group or component vertex."""
    elements, kind = vertex
    if kind in {"c", "t"}:
        contents = tuple(
            sorted({tuple(sorted(set(bag))) for bag in elements})
        )
        return kind, contents
    return "component", tuple(sorted(elements))


def bag_age_key(bag):
    return tuple(sorted(set(bag)))


def collect_graph_bags(state):
    return {
        bag_age_key(bag)
        for group in state["cliques"] + state["groups_T"]
        for bag in group
    }


def find_bag_ages(relations, final_bags):
    """Find each final bag's first stage as a module of the adjacency matrices."""
    steps_by_matrix = [Roy_Warshall_steps(matrix) for matrix in relations]
    remaining = set(final_bags)
    bag_ages = {}

    for stage in range(len(steps_by_matrix[0])):
        stage_matrices = [steps[stage] for steps in steps_by_matrix]
        modules = {
            bag_age_key(module)
            for module in extract_modules(
                stage_matrices,
                candidate_groups=remaining,
            )
        }
        appeared = remaining.intersection(modules)
        for bag in appeared:
            bag_ages[bag] = stage
        remaining.difference_update(appeared)
        if not remaining:
            break

    if remaining:
        raise ValueError(
            "Final bags not recognized as modules at the last "
            f"Roy-Warshall stage: {sorted(remaining)}"
        )
    return bag_ages


def component_first_connected_ages(components, hyperedges, bag_ages):
    """Get first-connectivity stages from final hyperedges and their bag ages."""
    component_ages = {}

    for component in components:
        component_key = tuple(sorted(component))
        if len(component) <= 1:
            component_ages[component_key] = 0
            continue

        members = set(component)
        parent = {element: element for element in component}
        rank = {element: 0 for element in component}

        def find(element):
            while parent[element] != element:
                parent[element] = parent[parent[element]]
                element = parent[element]
            return element

        def union(first, second):
            root_first = find(first)
            root_second = find(second)
            if root_first == root_second:
                return
            if rank[root_first] < rank[root_second]:
                root_first, root_second = root_second, root_first
            parent[root_second] = root_first
            if rank[root_first] == rank[root_second]:
                rank[root_first] += 1

        component_edges = {
            bag_age_key(edge)
            for edge in hyperedges
            if set(edge) <= members
        }
        if any(bag_ages[edge] is None for edge in component_edges):
            component_ages[component_key] = None
            continue

        edges = sorted(
            (bag_ages[edge], edge)
            for edge in component_edges
        )
        connected_age = None
        for age, edge in edges:
            if edge:
                first = edge[0]
                for element in edge[1:]:
                    union(first, element)
            if len({find(element) for element in component}) == 1:
                connected_age = age
                break

        if connected_age is None:
            raise ValueError(
                f"Final component {list(component_key)} is not connected "
                "by its final hyperedges"
            )
        component_ages[component_key] = connected_age

    return component_ages


def graph_vertex_ages(vertices, bag_ages, component_ages):
    """Set group ages to their oldest bag and component ages to first connectivity."""
    ages = {}
    for vertex in vertices:
        elements, kind = vertex
        if kind in {"c", "t"}:
            bag_ages_for_vertex = [
                bag_ages[bag_age_key(bag)]
                for bag in elements
            ]
            ages[vertex_age_key(vertex)] = (
                max(bag_ages_for_vertex)
                if all(age is not None for age in bag_ages_for_vertex)
                else None
            )
        else:
            ages[vertex_age_key(vertex)] = component_ages[
                tuple(sorted(elements))
            ]
    return ages


def build_graph_state(adjacency_matrices, element_count):
    """Derive partitions, intervals, and C/T graphs for one matrix stage."""
    partitions = extract_part(adjacency_matrices)
    minimal_partitions = Partitions_Minimales(partitions)
    M_inter = create_M_inter(minimal_partitions)
    C, T = C_and_T(minimal_partitions, M_inter)

    cliques = Cliques(C, minimal_partitions, M_inter)
    components_C = connex(hypergraph(minimal_partitions, M_inter, cliques))
    vertices_C, edges_C = graph_C(cliques, components_C)

    groups_T = T_groups(T, minimal_partitions, M_inter)
    components_T = connex(T_hypergraph(element_count, groups_T))
    vertices_T, edges_T = T_graph(groups_T, components_T)

    return {
        "partitions": partitions,
        "minimal_partitions": minimal_partitions,
        "M_inter": M_inter,
        "C": C,
        "T": T,
        "cliques": cliques,
        "components_C": components_C,
        "vertices_C": vertices_C,
        "edges_C": edges_C,
        "groups_T": groups_T,
        "components_T": components_T,
        "vertices_T": vertices_T,
        "edges_T": edges_T,
    }


def render_graph_C(
    vertices,
    edges,
    output_path,
    names=None,
    output_format="svg",
    group_label="C",
    ages=None,
):
    """Render a typed graph with element indices and optional name tooltips."""
    graph = Graph(
        name=f"Giraudoux_graph_{group_label}",
        strict=False,
        engine="sfdp",
        format=output_format,
    )
    graph.attr(
        overlap="prism",
        splines="curved",
        concentrate="false",
        outputorder="edgesfirst",
        bgcolor="white",
        pad="0.3",
    )
    graph.attr("node", fontname="Arial", fontsize="9", style="filled")
    graph.attr("edge", fontname="Arial", fontsize="8", color="#555555")

    component_order = []
    for vertex, kind in vertices:
        if kind != "c" and vertex not in component_order:
            component_order.append(vertex)

    node_ids = {}
    clique_number = 0
    for index, (vertex, kind) in enumerate(vertices):
        node_id = f"v{index}"
        node_ids[(index, kind)] = node_id

        if kind in {"c", "t"}:
            clique_number += 1
            age = ages.get(vertex_age_key((vertex, kind))) if ages is not None else None
            bag_labels = []
            for bag_index, bag in enumerate(vertex, 1):
                elements = fill(
                    ", ".join(str(element) for element in bag),
                    width=38,
                    subsequent_indent="    ",
                    break_long_words=False,
                    break_on_hyphens=False,
                )
                bag_labels.append(f"B{bag_index}: {{{elements}}}")
            graph.node(
                node_id,
                label=(
                    f"{group_label}{clique_number}"
                    + (
                        f"\nÂge: {age}"
                        if age is not None
                        else "\nÂge: indéterminé"
                        if ages is not None
                        else ""
                    )
                    + "\n"
                    + "\n".join(bag_labels)
                ),
                tooltip="Groupe: " + "; ".join(
                    bag_labels
                    + [
                        f"{index}: {names[index]}"
                        for bag in vertex
                        for index in bag
                    ]
                    if names is not None
                    else bag_labels
                ),
                shape="hexagon",
                fillcolor="#DCEBFA",
                color="#356A9A",
                penwidth="1.4",
            )
        else:
            component_number = component_order.index(vertex) + 1
            age = ages.get(vertex_age_key((vertex, kind))) if ages is not None else None
            element_names = fill(
                ", ".join(str(element) for element in vertex),
                width=38,
                subsequent_indent="  ",
                break_long_words=False,
                break_on_hyphens=False,
            )
            graph.node(
                node_id,
                label=(
                    f"{kind.upper()}{component_number}"
                    + (
                        f"\nÂge: {age}"
                        if age is not None
                        else "\nÂge: indéterminé"
                        if ages is not None
                        else ""
                    )
                    + f"\n{{{element_names}}}"
                ),
                tooltip=(
                    f"{kind} component: {element_names}; "
                    + "; ".join(f"{index}: {names[index]}" for index in vertex)
                    if names is not None
                    else f"{kind} component: {element_names}"
                ),
                shape="ellipse",
                fillcolor="#E7F3E8" if kind == "s" else "#FFF0D6",
                color="#4F8052" if kind == "s" else "#A56A16",
                peripheries="2" if kind == "d" else "1",
                penwidth="1.4",
            )

    def node_id_for(vertex):
        for index, existing in enumerate(vertices):
            if existing == vertex:
                return node_ids[(index, vertex[1])]
        raise ValueError(f"Edge refers to an unknown graph vertex: {vertex!r}")

    for clique_vertex, component_vertex, kind in edges:
        source = node_id_for(clique_vertex)
        target = node_id_for(component_vertex)
        if kind == "s":
            graph.edge(source, target, xlabel="s")
        elif kind == "d":
            graph.edge(source, target, xlabel="d")
            graph.edge(source, target)
        else:
            raise ValueError(f"Unknown edge kind: {kind!r}")

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    return graph.render(
        filename=str(output_path.with_suffix("")),
        cleanup=True,
    )


def export_graph_C_json(vertices, edges, output_path, ages=None):
    """Write typed graph vertices and edges as deterministic JSON."""

    def vertex_key(vertex):
        elements, kind = vertex
        if kind in {"c", "t"}:
            bags = tuple(
                sorted({tuple(sorted(set(bag))) for bag in elements})
            )
            return kind, bags
        return kind, tuple(elements)

    vertex_ids = {
        vertex_key(vertex): f"v{index}"
        for index, vertex in enumerate(vertices)
    }
    json_vertices = []
    for vertex in vertices:
        elements, kind = vertex
        record = {
            "id": vertex_ids[vertex_key(vertex)],
            "type": kind,
        }
        if ages is not None:
            record["age"] = ages.get(vertex_age_key(vertex))
        if kind in {"c", "t"}:
            record["bags"] = [
                list(bag)
                for bag in sorted(
                    {tuple(sorted(set(bag))) for bag in elements}
                )
            ]
        else:
            record["elements"] = list(elements)
        json_vertices.append(record)

    json_edges = [
        {
            "source": vertex_ids[vertex_key(source)],
            "target": vertex_ids[vertex_key(target)],
            "type": kind,
        }
        for source, target, kind in edges
    ]
    document = {"vertices": json_vertices, "edges": json_edges}

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return output_path


def main():
    project_dir = Path(__file__).resolve().parent
    matrix_path = project_dir / "henley.mat"
    names, dissimilarities = load_dissimilarity_matrix(matrix_path)
    dataset_name = matrix_path.stem

    relations = apresjan(dissimilarities)
    final_matrices = [Roy_Warshall(matrix) for matrix in relations]
    final_state = build_graph_state(final_matrices, len(names))
    bag_ages = find_bag_ages(
        relations,
        collect_graph_bags(final_state),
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
    component_ages_T = component_first_connected_ages(
        final_state["components_T"],
        [
            bag
            for group in final_state["groups_T"]
            for bag in group
        ],
        bag_ages,
    )
    c_ages = graph_vertex_ages(
        final_state["vertices_C"],
        bag_ages,
        component_ages_C,
    )
    t_ages = graph_vertex_ages(
        final_state["vertices_T"],
        bag_ages,
        component_ages_T,
    )

    vertices = final_state["vertices_C"]
    edges = final_state["edges_C"]
    cliques = final_state["cliques"]
    components = final_state["components_C"]
    vertices_t = final_state["vertices_T"]
    edges_t = final_state["edges_T"]
    T_groups_result = final_state["groups_T"]
    components_T = final_state["components_T"]

    output = render_graph_C(
        vertices,
        edges,
        project_dir / f"graph_C_{dataset_name}.pdf",
        names=names,
        output_format="pdf",
        ages=c_ages,
    )
    output_T = render_graph_C(
        vertices_t,
        edges_t,
        project_dir / f"graph_T_{dataset_name}.pdf",
        names=names,
        output_format="pdf",
        group_label="T",
        ages=t_ages,
    )
    json_output = export_graph_C_json(
        vertices,
        edges,
        project_dir / f"graph_C_{dataset_name}.json",
        ages=c_ages,
    )
    json_output_T = export_graph_C_json(
        vertices_t,
        edges_t,
        project_dir / f"graph_T_{dataset_name}.json",
        ages=t_ages,
    )
    print(f"Éléments : {len(names)}")
    print(f"Étapes de fermeture vérifiées : 0 à {len(names)}")
    print(f"Cliques : {len(cliques)}")
    print(f"Composantes : {len(components)}")
    print(f"Sommets/arêtes de graph_C : {len(vertices)}/{len(edges)}")
    print(f"Groupes T : {len(T_groups_result)}")
    print(f"Composantes_T : {len(components_T)}")
    print(f"Sommets/arêtes de graph_T : {len(vertices_t)}/{len(edges_t)}")
    print(f"Graphviz PDF C : {output}")
    print(f"Graphviz PDF T : {output_T}")
    print(f"Graph JSON C : {json_output}")
    print(f"Graph JSON T : {json_output_T}")


if __name__ == "__main__":
    main()