"""Utilities to derive boolean relations from a dissimilarity matrix."""


def apresjan(D):
    """Return one boolean matrix for each element of the dissimilarity matrix.

    For each x, the returned matrix B_x satisfies
    B_x[y][z] = D[y][z] < min(D[x][y], D[x][z]).
    """
    n = len(D)
    if any(len(row) != n for row in D):
        raise ValueError("D must be a square matrix")
    if any(D[i][j] != D[j][i] for i in range(n) for j in range(i + 1, n)):
        raise ValueError("D must be symmetric")

    return [
        [
            [
                D[y][z] < min(D[x][y], D[x][z])
                for z in range(n)
            ]
            for y in range(n)
        ]
        for x in range(n)
    ]


def Roy_Warshall(B):
    """Return the transitive closure of a boolean adjacency matrix.

    The input is not modified. The closure is not made reflexive: diagonal
    entries become true only when a non-empty cycle connects an element to
    itself.
    """
    return Roy_Warshall_steps(B)[-1]


def Roy_Warshall_steps(B):
    """Return adjacency and each successive Roy-Warshall pivot result.

    The first matrix is the unchanged adjacency matrix. Every following
    snapshot includes one more pivot, in index order. All snapshots are copies.
    """
    n = len(B)
    if any(len(row) != n for row in B):
        raise ValueError("B must be a square matrix")

    closure = [[bool(value) for value in row] for row in B]
    steps = [[row.copy() for row in closure]]
    for k in range(n):
        for i in range(n):
            if closure[i][k]:
                for j in range(n):
                    closure[i][j] = closure[i][j] or closure[k][j]
        steps.append([row.copy() for row in closure])
    return steps


def extract_part(matrices):
    """Extract the connected-component partition from each matrix."""
    n = len(matrices)
    if any(
        len(matrix) != n or any(len(row) != n for row in matrix)
        for matrix in matrices
    ):
        raise ValueError("matrices must contain n square matrices of size n")

    partitions = []
    for i, matrix in enumerate(matrices):
        neighbors = [[] for _ in range(n)]
        for j in range(n):
            if j == i:
                continue
            for k in range(j + 1, n):
                if k != i and (matrix[j][k] or matrix[k][j]):
                    neighbors[j].append(k)
                    neighbors[k].append(j)

        visited = {i}
        partition = []
        for j in range(n):
            if j in visited:
                continue

            component = []
            to_visit = [j]
            visited.add(j)
            while to_visit:
                current = to_visit.pop()
                component.append(current)
                for k in neighbors[current]:
                    if k not in visited:
                        visited.add(k)
                        to_visit.append(k)

            partition.append(sorted(component))

        partitions.append(partition)

    return partitions


def groups_by_element(matrices):
    """Return row-derived groups associated with each central element.

    For every non-central row, its true entries form a group; each remaining
    non-central element is added as a singleton. Duplicate groups are removed.
    """
    n = len(matrices)
    if any(
        len(matrix) != n or any(len(row) != n for row in matrix)
        for matrix in matrices
    ):
        raise ValueError("matrices must contain n square matrices of size n")

    groups_by_center = []
    for i, matrix in enumerate(matrices):
        elements = set(range(n)) - {i}
        groups = set()
        for row in sorted(elements):
            neighbors = {
                column
                for column in elements
                if bool(matrix[row][column])
            }
            if neighbors:
                groups.add(tuple(sorted(neighbors)))
            groups.update((element,) for element in elements - neighbors)
        groups_by_center.append(
            [
                list(group)
                for group in sorted(groups, key=lambda group: (len(group), group))
            ]
        )

    return groups_by_center


def extract_modules(matrices, candidate_groups=None):
    """Return candidate groups that stay together for every outsider.

    Candidate groups default to the row-derived groups. Callers may provide
    groups that should be tested even when no row generates them exactly.
    """
    groups_by_center = groups_by_element(matrices)
    n = len(matrices)
    group_sets = [
        [set(group) for group in groups]
        for groups in groups_by_center
    ]
    if candidate_groups is None:
        candidate_groups = {
            tuple(group)
            for groups in groups_by_center
            for group in groups
        }
    else:
        candidate_groups = {
            tuple(sorted(set(group)))
            for group in candidate_groups
        }

    modules = {
        group
        for group in candidate_groups
        if all(
            any(set(group) <= candidate for candidate in group_sets[element])
            for element in range(n)
            if element not in group
        )
    }
    modules.update((element,) for element in range(n))
    if n:
        modules.add(tuple(range(n)))

    return [
        list(module)
        for module in sorted(modules, key=lambda module: (len(module), module))
    ]
