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


def adjacency_power_steps(B):
    """Return cumulative boolean powers B, B + B², ... until stabilization."""
    n = len(B)
    if any(len(row) != n for row in B):
        raise ValueError("B must be a square matrix")

    base = [[bool(value) for value in row] for row in B]
    current = [row.copy() for row in base]
    steps = [[row.copy() for row in current]]

    while True:
        next_matrix = [
            [
                current[i][j]
                or any(current[i][k] and base[k][j] for k in range(n))
                for j in range(n)
            ]
            for i in range(n)
        ]
        if next_matrix == current:
            break
        steps.append(next_matrix)
        current = next_matrix

    return steps


def interval_ages(relations, intervals):
    """Return each interval's first class stage using cumulative powers."""
    n = len(relations)
    if any(
        len(matrix) != n or any(len(row) != n for row in matrix)
        for matrix in relations
    ):
        raise ValueError("relations must contain n square matrices of size n")

    normalized_intervals = {
        tuple(sorted(set(interval)))
        for interval in intervals
    }
    if any(
        type(element) is not int or not 0 <= element < n
        for interval in normalized_intervals
        for element in interval
    ):
        raise ValueError("intervals must contain valid element indices")

    steps_by_matrix = [adjacency_power_steps(matrix) for matrix in relations]
    ages = {}
    for interval in normalized_intervals:
        outsiders = [element for element in range(n) if element not in interval]
        if not outsiders:
            ages[interval] = 0
            continue

        interval_age = None
        stage_count = max(len(steps_by_matrix[element]) for element in outsiders)
        for stage in range(stage_count):
            is_class = all(
                all(
                    steps_by_matrix[element][
                        min(stage, len(steps_by_matrix[element]) - 1)
                    ][first][second]
                    for first in interval
                    for second in interval
                )
                for element in outsiders
            )
            if is_class:
                interval_age = stage
                break
        ages[interval] = interval_age

    return ages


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
