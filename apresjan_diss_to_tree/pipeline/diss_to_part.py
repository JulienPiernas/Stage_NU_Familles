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


def fermeture_transitive(B):
    """Return the cumulative boolean powers B, B + B², ... until stabilization."""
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


def age(fermetures_transitives, intervalle, n):
    """Return the first closure stage where intervalle is a class, or None."""
    interval = tuple(sorted(set(intervalle)))
    if any(type(element) is not int or not 0 <= element < n for element in interval):
        raise ValueError("intervalle must contain valid element indices")
    if len(fermetures_transitives) != n:
        raise ValueError("fermetures_transitives must contain one closure per element")

    fermetures = [
        fermetures_transitives[z]
        for z in range(n)
        if z not in interval
    ]
    if not fermetures:
        return 0

    for etape in range(max(len(matrices) for matrices in fermetures)):
        if all(
            all(
                matrices[min(etape, len(matrices) - 1)][x][y]
                for x in interval
                for y in interval
            )
            for matrices in fermetures
        ):
            return etape
    return None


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
    """Return candidate groups pairwise related for every outsider.

    Candidate groups default to the row-derived groups. Callers may provide
    groups that should be tested even when no row generates them exactly.
    """
    groups_by_center = groups_by_element(matrices)
    n = len(matrices)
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
    if any(
        type(element) is not int or not 0 <= element < n
        for group in candidate_groups
        for element in group
    ):
        raise ValueError("candidate groups must contain valid element indices")

    modules = {
        group
        for group in candidate_groups
        if all(
            all(
                bool(matrices[element][first][second])
                for first in group
                for second in group
                if first != second
            )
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
