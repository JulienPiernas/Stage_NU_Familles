"""Build bag partitions for intervals in the family T."""

from inter_to_cliques import graph_from_groups, hypergraph_from_cliques
from part_to_inter import bag


def part(t, M_inter, minimal_partition=None, M_bag=None):
    """Return the bags partitioning interval M_inter[x][y] for t=(x, y).

    The result is checked to ensure its bags are pairwise disjoint and cover
    the complete interval. Candidate bags are restricted to this interval.
    For remaining elements, a bag relative to x that overlaps an existing
    bag is replaced by the bag relative to y. Invalid data raises ValueError
    rather than silently returning overlapping or incomplete bags.
    """
    if not isinstance(t, (tuple, list)) or len(t) != 2:
        raise ValueError("t must be a pair of element indices")

    x, y = t
    n = len(M_inter)
    if any(type(index) is not int or index < 0 or index >= n for index in (x, y)):
        raise ValueError("t contains an out-of-range element index")
    if x == y:
        raise ValueError("t must contain two distinct element indices")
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

    interval = list(M_inter[x][y])
    if len(interval) != len(set(interval)):
        raise ValueError("M_inter[x][y] contains duplicate elements")
    interval_elements = set(interval)
    remaining = interval.copy()
    bags = []
    covered = set()

    def interval_bag(element, reference):
        if M_bag is not None:
            return sorted(
                set(M_bag[element][reference]).intersection(interval_elements)
            )
        return sorted(
            set(bag(minimal_partition, element, reference, M_inter))
            .intersection(interval_elements)
        )

    def add_bag(current_bag):
        bag_elements = list(current_bag)
        if not bag_elements:
            raise ValueError("a bag must not be empty")

        outside = set(bag_elements) - interval_elements
        if outside:
            raise ValueError(
                f"bag contains elements outside interval for t={tuple(t)}: "
                f"{sorted(outside)}"
            )

        overlap = covered.intersection(bag_elements)
        if overlap:
            raise ValueError(
                f"bags overlap on elements {sorted(overlap)} for t={tuple(t)}"
            )

        bags.append(bag_elements)
        covered.update(bag_elements)
        for element in bag_elements:
            if element in remaining:
                remaining.remove(element)

    first_endpoint_bag = interval_bag(x, y)
    second_endpoint_bag = interval_bag(y, x)
    if first_endpoint_bag:
        add_bag(first_endpoint_bag)
    if second_endpoint_bag:
        add_bag(second_endpoint_bag)

    while remaining:
        z = remaining[0]
        current_bag = interval_bag(z, x)
        if z not in current_bag or covered.intersection(current_bag):
            current_bag = interval_bag(z, y)
            if z not in current_bag:
                raise ValueError(
                    f"bag({z}, {y}) does not contain its representative "
                    f"for t={tuple(t)}"
                )
        add_bag(current_bag)

    if covered != set(interval):
        missing = sorted(set(interval) - covered)
        raise ValueError(f"bags do not cover interval for t={tuple(t)}: {missing}")

    return bags


def T_groups(T, minimal_partition=None, M_inter=None, M_bag=None):
    """Return unique canonical bag groups for the intervals in T."""
    if M_inter is None:
        raise ValueError("M_inter must be provided")
    groups = []
    seen_groups = set()

    for interval_pair in T:
        interval_parts = part(
            interval_pair,
            M_inter,
            minimal_partition,
            M_bag,
        )
        canonical_group = tuple(
            sorted({tuple(sorted(set(bag_elements))) for bag_elements in interval_parts})
        )
        if canonical_group not in seen_groups:
            seen_groups.add(canonical_group)
            groups.append(canonical_group)

    return groups


def T_graph(groups, components):
    """Build the typed incidence graph for T groups and components."""
    return graph_from_groups(groups, components, group_type="t")


def T_hypergraph(element_count, groups):
    """Build the hypergraph whose hyperedges are the bags in T groups."""
    return hypergraph_from_cliques(range(element_count), groups)
