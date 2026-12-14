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


def boolean_matrix_powers(B, max_power):
    """Return exact boolean powers B¹ through B^max_power."""
    n = len(B)
    if any(len(row) != n for row in B):
        raise ValueError("B must be a square matrix")
    if type(max_power) is not int or max_power < 0:
        raise ValueError("max_power must be a non-negative integer")

    base = [[bool(value) for value in row] for row in B]
    power = [row.copy() for row in base]
    powers = []

    for _ in range(max_power):
        powers.append([row.copy() for row in power])
        product = [[False] * n for _ in range(n)]
        for i in range(n):
            for k in range(n):
                if power[i][k]:
                    for j in range(n):
                        product[i][j] = product[i][j] or base[k][j]
        power = product

    return powers


def extract_part(matrices):
    """Partition each matrix's non-central elements by adjacency profile.

    Two elements share a block exactly when their rows are identical after
    removing the central row and column. The relation is symmetrized with OR,
    as expected for the symmetric matrices produced from dissimilarities.
    """
    n = len(matrices)
    if any(
        len(matrix) != n or any(len(row) != n for row in matrix)
        for matrix in matrices
    ):
        raise ValueError("matrices must contain n square matrices of size n")

    partitions = []
    for i, matrix in enumerate(matrices):
        remaining = [j for j in range(n) if j != i]
        profile_blocks = {}
        for j in remaining:
            profile = tuple(
                bool(matrix[j][k] or matrix[k][j])
                for k in remaining
            )
            profile_blocks.setdefault(profile, []).append(j)

        partitions.append(list(profile_blocks.values()))

    return partitions
