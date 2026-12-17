"""Build cliques from interval pairs and minimal partitions."""

from part_to_inter import bag


def _canonical_group(group):
    return tuple(
        sorted({tuple(sorted(set(bag_elements))) for bag_elements in group})
    )


def Cliques(C, minimal_partition=None, M_inter=None, M_bag=None):
    """Return unique cliques, using partition- or matrix-derived bags."""
    cliques = []
    seen_cliques = set()
    C_pairs = {frozenset(pair) for pair in C}
    if M_inter is None:
        raise ValueError("M_inter must be provided")
    n = len(M_inter)
    if M_bag is not None and (
        len(M_bag) != n or any(len(row) != n for row in M_bag)
    ):
        raise ValueError("M_bag must be a square matrix matching M_inter")
    if M_bag is None and (
        minimal_partition is None or len(minimal_partition) != n
    ):
        raise ValueError(
            "minimal_partition must match M_inter when M_bag is not provided"
        )

    def get_bag(x, y):
        if M_bag is not None:
            return sorted(set(M_bag[x][y]).intersection(M_inter[x][y]))
        return bag(minimal_partition, x, y, M_inter)

    for x, y in C:
        clique = [
            get_bag(x, y),
            get_bag(y, x),
        ]
        for z in range(n):
            if (
                x not in M_inter[y][z]
                and y not in M_inter[x][z]
                and frozenset((y, z)) in C_pairs
                and frozenset((x, z)) in C_pairs
            ):
                clique.append(get_bag(z, x))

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


def graph_C_T(cliques, T_groups, components_C):
    """Join C cliques and T groups through the C components they share."""
    canonical_groups = []
    seen_groups = set()
    for groups, group_type in ((cliques, "c"), (T_groups, "t")):
        for group in groups:
            canonical = _canonical_group(group)
            key = group_type, canonical
            if key not in seen_groups:
                seen_groups.add(key)
                canonical_groups.append(
                    (group_type, [list(bag) for bag in canonical])
                )

    canonical_components = []
    seen_components = set()
    for component in components_C:
        canonical = tuple(sorted(set(component)))
        if canonical not in seen_components:
            seen_components.add(canonical)
            canonical_components.append(canonical)

    group_vertices = [
        (group, group_type) for group_type, group in canonical_groups
    ]
    component_types = ["s"] * len(canonical_components)
    incidences = []

    for group_index, (group_type, group) in enumerate(canonical_groups):
        group_bags = {frozenset(bag) for bag in group}
        for component_index, component in enumerate(canonical_components):
            component_set = frozenset(component)
            if any(bag == component_set for bag in group_bags):
                incidences.append((group_index, component_index, "s"))
                continue

            subset_count = sum(
                bag < component_set for bag in group_bags
            )
            if subset_count:
                component_types[component_index] = "d"
                edge_type = "d" if subset_count > 1 else "s"
                incidences.append((group_index, component_index, edge_type))

    connected_components = sorted(
        {component_index for _, component_index, _ in incidences}
    )
    component_vertices_by_index = {
        component_index: (
            list(canonical_components[component_index]),
            component_types[component_index],
        )
        for component_index in connected_components
    }
    vertices = group_vertices + [
        component_vertices_by_index[index] for index in connected_components
    ]
    edges = [
        (
            group_vertices[group_index],
            component_vertices_by_index[component_index],
            edge_type,
        )
        for group_index, component_index, edge_type in incidences
    ]
    return vertices, edges
