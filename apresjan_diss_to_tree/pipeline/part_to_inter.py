import copy

"""Operations on partitions represented as lists of element lists."""


def Intersection(PA, PB):
    """Return all non-empty intersections between blocks of two partitions."""
    intersections = []
    for E in PA:
        set_E = set(E)
        for F in PB:
            intersection = set_E.intersection(F)
            if intersection:
                intersections.append(sorted(intersection))
    return intersections


def Partitions_Minimales(P):
    """Compute the minimal partitions induced by a list of partitions.

    P[x] is the partition associated with element x. Blocks and elements are
    represented by lists and zero-based indices, respectively.
    """
    n = len(P)
    minimal_partitions = []

    for partition_x in P:
        partition_x_minimal = copy.deepcopy(partition_x)
        changed = True
        while changed:
            changed = False
            partition_x_prim = copy.deepcopy(partition_x_minimal)
            for i in range(len(partition_x_prim)):
                E = partition_x_prim[i]
                set_E = set(E)
                if not set_E:
                    continue

                partition_E = [sorted(set_E)]
                partition_x_minimal.pop(0)
                for z in range(n):
                    if z not in set_E:
                        partition_E_prim = Intersection(partition_E, P[z])
                        if any(partition_E[i] != partition_E_prim[i] for i in range(len(partition_E))):
                            partition_E = partition_E_prim
                            changed = True
                partition_x_minimal.extend(partition_E)

        minimal_partitions.append(partition_x_minimal)
    return minimal_partitions


def inter(minimal_partitions, x, y):
    """Return the interval indices separating x from y."""
    interval = [x]
    for z, partition in enumerate(minimal_partitions):
        if any(x in block and y not in block for block in partition):
            interval.append(z)
    return interval


def create_M_inter(minimal_partition):
    """Precompute the symmetric matrix of intervals for all element pairs."""
    n = len(minimal_partition)
    matrix = [[[] for _ in range(n)] for _ in range(n)]

    for x in range(n):
        matrix[x][x] = [x]
        for y in range(x + 1, n):
            interval = inter(minimal_partition, x, y)
            matrix[x][y] = interval
            matrix[y][x] = interval.copy()

    return matrix


def bag(minimal_partition, x, y, M_inter):
    """Return the block of P_y containing x, restricted to M_inter[x][y]."""
    for block in minimal_partition[y]:
        if x in block:
            return sorted(set(block).intersection(M_inter[x][y]))
    raise ValueError("x must belong to a block of minimal_partition[y]")


def C_and_T(minimal_partition, M_inter):
    """Classify disjoint bag pairs as covering (C) or partial (T) intervals."""
    n = len(minimal_partition)
    if len(M_inter) != n or any(len(row) != n for row in M_inter):
        raise ValueError(
            "M_inter must be a square matrix matching minimal_partition"
        )

    C = []
    T = []
    for x in range(n):
        for y in range(x + 1, n):
            bag_xy = set(bag(minimal_partition, x, y, M_inter))
            bag_yx = set(bag(minimal_partition, y, x, M_inter))

            if bag_xy.isdisjoint(bag_yx):
                interval = set(M_inter[x][y])
                target = C if bag_xy.union(bag_yx) == interval else T
                target.append((x, y))

    return C, T
