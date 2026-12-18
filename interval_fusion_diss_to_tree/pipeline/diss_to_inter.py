"""Utilities to derive boolean relations from a dissimilarity matrix."""


def _validate_dissimilarity_matrix(diss):
    n = len(diss)
    if any(len(row) != n for row in diss):
        raise ValueError("diss must be a square matrix")
    if any(
        diss[i][j] != diss[j][i]
        for i in range(n)
        for j in range(i + 1, n)
    ):
        raise ValueError("diss must be symmetric")
    return n


def Boule(centre, distance, diss):
    """Return indices in the closed dissimilarity ball B(centre, distance)."""
    n = _validate_dissimilarity_matrix(diss)
    if type(centre) is not int or not 0 <= centre < n:
        raise ValueError("centre must be a valid matrix index")
    if distance < 0:
        raise ValueError("distance must be non-negative")

    return [
        point
        for point in range(n)
        if diss[centre][point] <= distance
    ]


def M_boules(diss):
    """Return pairwise intersections of equal-radius balls around x and y."""
    n = _validate_dissimilarity_matrix(diss)
    return [
        [
            sorted(
                set(Boule(x, diss[x][y], diss))
                .intersection(Boule(y, diss[x][y], diss))
            )
            for y in range(n)
        ]
        for x in range(n)
    ]


def fusion(M_b, with_witness=False):
    """Compute one fusion step by intersecting pairwise unions across z."""
    n = len(M_b)
    if any(len(row) != n for row in M_b):
        raise ValueError("M_b must be a square matrix")
    for row in M_b:
        for ball in row:
            if (
                not isinstance(ball, list)
                or any(
                    type(element) is not int or not 0 <= element < n
                    for element in ball
                )
            ):
                raise ValueError(
                    "each M_b cell must be a list of valid element indices"
                )

    fused = [[[] for _ in range(n)] for _ in range(n)]
    temoin = False
    for x in range(n):
        for y in range(n):
            common = set(range(n))
            for z in range(n):
                common.intersection_update(
                    set(M_b[x][z]).union(M_b[y][z])
                )
            fused[x][y] = sorted(common)
            if fused[x][y] != M_b[x][y]:
                temoin = True
    return (fused, temoin) if with_witness else fused


def convex(M_b):
    """Apply fusion repeatedly until the matrix stops changing."""
    current = M_b
    next_matrix, temoin = fusion(current, with_witness=True)
    while temoin:
        current = next_matrix
        next_matrix, temoin = fusion(current, with_witness=True)
    return next_matrix
















