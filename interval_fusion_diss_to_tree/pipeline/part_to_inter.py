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
    """Compute the minimal partitions induced by a list of partitions."""
    n = len(P)
    minimal_partitions = []

    for partition_x in P:
        partition_x_minimal = []
        for E in partition_x:
            set_E = set(E)
            if not set_E:
                continue

            partition_E = [sorted(set_E)]
            for z in range(n):
                if z not in set_E:
                    partition_E = Intersection(partition_E, P[z])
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


def inter_to_bags(M_inter):
    """Build the bag of x in [x,y] from a symmetric interval matrix."""
    n = len(M_inter)
    if any(len(row) != n for row in M_inter):
        raise ValueError("M_inter must be a square matrix")
    for row in M_inter:
        for interval in row:
            if (
                not isinstance(interval, list)
                or any(
                    type(element) is not int or not 0 <= element < n
                    for element in interval
                )
            ):
                raise ValueError(
                    "each interval must be a list of valid element indices"
                )

    intervals = [
        [set(interval) for interval in row]
        for row in M_inter
    ]
    bags = [[[] for _ in range(n)] for _ in range(n)]

    for x in range(n):
        for y in range(n):
            if x == y:
                bags[x][y] = [x]
                continue
            union = set()
            for z in range(n):
                for t in range(z, n):
                    interval = intervals[z][t]
                    if x in interval and y not in interval:
                        union.update(interval)
            bags[x][y] = sorted(union.intersection(intervals[x][y]))

    return bags


def bag(minimal_partition, x, y, M_inter):
    """Return the block of P_y containing x, restricted to M_inter[x][y]."""
    for block in minimal_partition[y]:
        if x in block:
            return sorted(set(block).intersection(M_inter[x][y]))
    raise ValueError("x must belong to a block of minimal_partition[y]")


def C_and_T(minimal_partition=None, M_inter=None, M_bag=None):
    """Classify disjoint bag pairs as covering (C) or partial (T) intervals."""
    if M_inter is None:
        raise ValueError("M_inter must be provided")
    n = len(M_inter)
    if any(len(row) != n for row in M_inter):
        raise ValueError("M_inter must be a square matrix")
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

    C = []
    T = []
    for x in range(n):
        for y in range(x + 1, n):
            if M_bag is None:
                bag_xy = set(bag(minimal_partition, x, y, M_inter))
                bag_yx = set(bag(minimal_partition, y, x, M_inter))
            else:
                bag_xy = set(M_bag[x][y])
                bag_yx = set(M_bag[y][x])

            if bag_xy.isdisjoint(bag_yx):
                interval = set(M_inter[x][y])
                target = C if bag_xy.union(bag_yx) == interval else T
                target.append((x, y))

    return C, T
