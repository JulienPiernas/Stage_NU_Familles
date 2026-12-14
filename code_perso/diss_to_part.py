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
    """Return the transitive closure of a boolean adjacency matrix."""
    n = len(B)
    if any(len(row) != n for row in B):
        raise ValueError("B must be a square matrix")

    closure = [[bool(value) for value in row] for row in B]
    for k in range(n):
        for i in range(n):
            if closure[i][k]:
                for j in range(n):
                    closure[i][j] = closure[i][j] or closure[k][j]
    return closure


def extract_part(matrices):
    """Extract the partition of elements other than i from each matrix i.

    The returned partitions contain zero-based element indices. Connections
    are treated as undirected, as expected for the symmetric matrices produced
    from a dissimilarity matrix. Each unordered pair is examined only once.
    """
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
