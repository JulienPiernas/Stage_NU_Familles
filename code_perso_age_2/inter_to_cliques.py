"""Build cliques from interval pairs and minimal partitions."""

from part_to_inter import bag


def _canonical_group(group):
    return tuple(
        sorted({tuple(sorted(set(bag_elements))) for bag_elements in group})
    )


def Cliques(C, minimal_partition, M_inter):
    """Return unique cliques, treating each clique as a set of unique bags."""
    cliques = []
    seen_cliques = set()
    C_pairs = {frozenset(pair) for pair in C}
    n = len(minimal_partition)

    for x, y in C:
        clique = [
            bag(minimal_partition, x, y, M_inter),
            bag(minimal_partition, y, x, M_inter),
        ]
        for z in range(n):
            if (
                x not in M_inter[y][z]
                and y not in M_inter[x][z]
                and frozenset((y, z)) in C_pairs
                and frozenset((x, z)) in C_pairs
            ):
                clique.append(bag(minimal_partition, z, x, M_inter))

        canonical_clique = _canonical_group(clique)
        if canonical_clique not in seen_cliques:
            seen_cliques.add(canonical_clique)
            cliques.append([list(bag_elements) for bag_elements in canonical_clique])

    return cliques


def hypergraph(minimal_partition, M_inter, cliques):
    """Return the vertices and unique hyperedges represented by the cliques."""
    n = len(minimal_partition)
    if len(M_inter) != n or any(len(row) != n for row in M_inter):
        raise ValueError(
            "M_inter must be a square matrix matching minimal_partition"
        )

    return hypergraph_from_cliques(range(n), cliques)


def hypergraph_from_cliques(vertices, cliques):
    """Build a hypergraph from a vertex collection and clique bags."""
    vertices = list(vertices)
    hyperedges = []
    seen = set()

    for clique in cliques:
        for bag_elements in clique:
            edge = tuple(sorted(set(bag_elements)))
            if edge and edge not in seen:
                seen.add(edge)
                hyperedges.append(list(edge))

    return vertices, hyperedges


def connex(H):
    """Return the connected components of a hypergraph (vertices, edges)."""
    vertices, edges = H
    parent = {vertex: vertex for vertex in vertices}
    rank = {vertex: 0 for vertex in vertices}

    def find(vertex):
        while parent[vertex] != vertex:
            parent[vertex] = parent[parent[vertex]]
            vertex = parent[vertex]
        return vertex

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

    for edge in edges:
        if not edge:
            continue
        first = edge[0]
        if first not in parent:
            raise ValueError("hyperedges can only contain vertices in H")
        for vertex in edge[1:]:
            if vertex not in parent:
                raise ValueError("hyperedges can only contain vertices in H")
            union(first, vertex)

    components = {}
    for vertex in vertices:
        root = find(vertex)
        components.setdefault(root, []).append(vertex)

    return sorted(
        (sorted(component) for component in components.values()),
        key=lambda component: component[0],
    )


def graph_from_groups(groups, components, group_type="c"):
    """Build a typed incidence graph between bag groups and components."""
    canonical_groups = []
    seen_groups = set()
    for group in groups:
        canonical = _canonical_group(group)
        if canonical not in seen_groups:
            seen_groups.add(canonical)
            canonical_groups.append([list(bag) for bag in canonical])

    group_vertices = [(group, group_type) for group in canonical_groups]
    component_types = ["s"] * len(components)
    incidences = []

    for group_index, group in enumerate(canonical_groups):
        group_bags = {frozenset(bag_elements) for bag_elements in group}
        for component_index, component in enumerate(components):
            component_set = frozenset(component)
            contained_bags = [
                bag_elements
                for bag_elements in group_bags
                if bag_elements <= component_set
            ]
            if not contained_bags:
                continue

            if any(bag_elements < component_set for bag_elements in contained_bags):
                component_types[component_index] = "d"
            edge_type = "d" if len(contained_bags) > 1 else "s"
            incidences.append((group_index, component_index, edge_type))

    component_vertices = [
        (component, component_types[index])
        for index, component in enumerate(components)
    ]
    vertices = group_vertices + component_vertices
    edges = [
        (
            group_vertices[group_index],
            component_vertices[component_index],
            edge_type,
        )
        for group_index, component_index, edge_type in incidences
    ]
    return vertices, edges


def graph_C(cliques, components):
    """Build the labeled graph connecting clique vertices to components."""
    return graph_from_groups(cliques, components)
