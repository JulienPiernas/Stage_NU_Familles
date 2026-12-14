"""Build and render Giraudoux's graph_C example."""

import json
from pathlib import Path
from textwrap import fill

from graphviz import Graph

from diss_to_part import (
    apresjan,
    boolean_matrix_powers,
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


def record_first_seen(ages, vertices, age):
    """Store the first stage at which each graph vertex occurs."""
    for vertex in vertices:
        ages.setdefault(vertex_age_key(vertex), age)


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
            age = ages.get(vertex_age_key((vertex, kind))) if ages else None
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
                    + (f"\nÂge: {age}" if age is not None else "")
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
            age = ages.get(vertex_age_key((vertex, kind))) if ages else None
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
                    + (f"\nÂge: {age}" if age is not None else "")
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
        age = ages.get(vertex_age_key(vertex)) if ages else None
        if age is not None:
            record["age"] = age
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
    matrix_path = project_dir / "exemple.mat"
    names, dissimilarities = load_dissimilarity_matrix(matrix_path)
    dataset_name = matrix_path.stem

    relations = apresjan(dissimilarities)
    max_power = max(len(names) - 1, 0)
    powers_by_matrix = [
        boolean_matrix_powers(matrix, max_power) for matrix in relations
    ]
    c_ages = {}
    t_ages = {}

    for power_index in range(max_power):
        power_matrices = [
            powers[power_index] for powers in powers_by_matrix
        ]
        state = build_graph_state(power_matrices, len(names))
        record_first_seen(c_ages, state["vertices_C"], power_index + 1)
        record_first_seen(t_ages, state["vertices_T"], power_index + 1)

    final_matrices = [
        powers[-1] if powers else relation
        for relation, powers in zip(relations, powers_by_matrix)
    ]
    final_state = build_graph_state(final_matrices, len(names))
    final_power_age = max(max_power, 1)
    record_first_seen(c_ages, final_state["vertices_C"], final_power_age)
    record_first_seen(t_ages, final_state["vertices_T"], final_power_age)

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
    print(f"Puissances observées : 1 à {max_power}")
    print(f"Dernière puissance utilisée : A^{final_power_age}")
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