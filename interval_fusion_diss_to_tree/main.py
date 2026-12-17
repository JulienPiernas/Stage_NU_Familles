"""Build and render the joined C/T graph."""

import json
import sys
from pathlib import Path
from textwrap import fill

PROJECT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_DIR / "pipeline"))

from graphviz import Graph

from diss_to_inter import (
    Roy_Warshall_steps,
    M_boules,
    apresjan,
    convex,
    extract_modules,
    interval_ages as calculate_interval_ages,
)
from inter_to_cliques import (
    Cliques,
    connex,
    graph_C_T,
    hypergraph_from_cliques,
)
from inter_to_T import T_groups
from part_to_inter import C_and_T, inter_to_bags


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


def collect_graph_group_unions(state):
    """Return the element union of every final clique or T-group."""
    unions = set()
    for group in state["cliques"] + state["groups_T"]:
        unions.add(tuple(sorted({
            element
            for bag in group
            for element in bag
        })))
    return unions


def find_group_module_ages(relations, final_groups):
    """Find each group's first class stage using cumulative adjacency powers."""
    return calculate_interval_ages(relations, final_groups)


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


def graph_vertex_ages(
    vertices,
    bag_ages,
    component_ages,
    group_module_ages=None,
):
    """Set group ages to their union module age and component ages to connectivity."""
    ages = {}
    for vertex in vertices:
        elements, kind = vertex
        if kind in {"c", "t"}:
            if group_module_ages is not None:
                union = tuple(sorted({
                    element
                    for bag in elements
                    for element in bag
                }))
                ages[vertex_age_key(vertex)] = group_module_ages[union]
            else:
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


def build_interval_graph_state(dissimilarities):
    """Build the joined graph from convexified dissimilarity intervals."""
    interval_balls = M_boules(dissimilarities)
    M_inter = convex(interval_balls)
    M_bag = inter_to_bags(M_inter)
    element_count = len(M_inter)

    C, T = C_and_T(M_inter=M_inter, M_bag=M_bag)
    cliques = Cliques(C, M_inter=M_inter, M_bag=M_bag)
    components_C = connex(
        hypergraph_from_cliques(range(element_count), cliques)
    )
    groups_T = T_groups(T, M_inter=M_inter, M_bag=M_bag)
    vertices_C_T, edges_C_T = graph_C_T(cliques, groups_T, components_C)

    return {
        "M_boules": interval_balls,
        "M_inter": M_inter,
        "M_bag": M_bag,
        "C": C,
        "T": T,
        "cliques": cliques,
        "components_C": components_C,
        "groups_T": groups_T,
        "vertices_C_T": vertices_C_T,
        "edges_C_T": edges_C_T,
    }


def render_graph_C(
    vertices,
    edges,
    output_path,
    names=None,
    output_format="svg",
    group_label="C",
    ages=None,
    group_labels_by_type=False,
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
        if kind in {"s", "d"} and vertex not in component_order:
            component_order.append(vertex)

    node_ids = {}
    group_number = 0
    group_numbers_by_type = {"c": 0, "t": 0}
    for index, (vertex, kind) in enumerate(vertices):
        node_id = f"v{index}"
        node_ids[(index, kind)] = node_id

        if kind in {"c", "t"}:
            if group_labels_by_type:
                group_numbers_by_type[kind] += 1
                label = f"{kind.upper()}{group_numbers_by_type[kind]}"
            else:
                group_number += 1
                label = f"{group_label}{group_number}"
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
                    label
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
                fillcolor="#FCE4EC" if kind == "t" else "#DCEBFA",
                color="#C2185B" if kind == "t" else "#356A9A",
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


def _graph_json_document(vertices, edges, ages=None):
    """Convert one in-memory graph to its JSON representation."""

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
    return {"vertices": json_vertices, "edges": json_edges}


def export_graphs_json(
    vertices,
    edges,
    output_path,
    ages=None,
):
    """Write the joined graph and its vertex ages as one JSON document."""
    document = {"graph_C_T": _graph_json_document(vertices, edges, ages)}
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return output_path


def _decode_graph_json(graph_document):
    if (
        not isinstance(graph_document, dict)
        or not isinstance(graph_document.get("vertices"), list)
        or not isinstance(graph_document.get("edges"), list)
    ):
        raise ValueError("Each graph must contain 'vertices' and 'edges' lists")

    vertices = []
    vertices_by_id = {}
    ages = {}
    for record in graph_document["vertices"]:
        if not isinstance(record, dict):
            raise ValueError("Each vertex must be a JSON object")
        identifier = record.get("id")
        kind = record.get("type")
        if not isinstance(identifier, str) or identifier in vertices_by_id:
            raise ValueError("Vertex IDs must be unique strings")
        if kind in {"c", "t"}:
            bags = record.get("bags")
            if not isinstance(bags, list):
                raise ValueError("Group vertices must contain a 'bags' list")
            elements = [
                sorted(set(bag))
                for bag in bags
                if isinstance(bag, list)
                and all(type(element) is int for element in bag)
            ]
            if len(elements) != len(bags):
                raise ValueError("Each bag must contain integer indices")
            vertex = (elements, kind)
        elif kind in {"s", "d"}:
            elements = record.get("elements")
            if (
                not isinstance(elements, list)
                or any(type(element) is not int for element in elements)
            ):
                raise ValueError("Component vertices must contain integer elements")
            vertex = (elements, kind)
        else:
            raise ValueError(f"Unknown vertex type: {kind!r}")
        vertices.append(vertex)
        vertices_by_id[identifier] = vertex
        if "age" in record:
            ages[vertex_age_key(vertex)] = record["age"]

    edges = []
    for record in graph_document["edges"]:
        if not isinstance(record, dict):
            raise ValueError("Each edge must be a JSON object")
        source = vertices_by_id.get(record.get("source"))
        target = vertices_by_id.get(record.get("target"))
        kind = record.get("type")
        if source is None or target is None or kind not in {"s", "d"}:
            raise ValueError("Edges must reference known vertices and use type s or d")
        edges.append((source, target, kind))
    return vertices, edges, ages


def load_graphs_json(path):
    """Read the joined C/T graph and its optional ages."""
    document = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(document, dict) or "graph_C_T" not in document:
        raise ValueError("JSON must contain 'graph_C_T'")
    return {"graph_C_T": _decode_graph_json(document["graph_C_T"])}


def main():
    project_dir = PROJECT_DIR
    matrix_path = project_dir / "in" / "giraudoux.mat"
    names, dissimilarities = load_dissimilarity_matrix(matrix_path)
    dataset_name = matrix_path.stem

    relations = apresjan(dissimilarities)
    final_state = build_interval_graph_state(dissimilarities)
    bag_ages = calculate_interval_ages(
        relations,
        collect_graph_bags(final_state),
    )
    group_module_ages = find_group_module_ages(
        relations,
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
    print(f"Cellules d'intervalles : {len(final_state['M_inter']) ** 2}")
    print(f"Cellules de bags : {len(final_state['M_bag']) ** 2}")
    print(f"Cliques : {len(cliques)}")
    print(f"Groupes T : {len(T_groups_result)}")
    print(f"Sommets/arêtes de graph_C_T : {len(vertices_joined)}/{len(edges_joined)}")
    print(f"Graphviz PDF C/T : {output}")
    print(f"Graph JSON C/T : {json_output}")


if __name__ == "__main__":
    main()