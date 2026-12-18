"""Build a graph_C PNG from interval and bag data exported by clustules."""

import argparse
import json
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))
sys.path.insert(0, str(PROJECT_DIR / "pipeline"))

from inter_to_cliques import connex, graph_C, hypergraph_from_cliques
from render_graph import render_graph_C


def graph_from_go_export(document):
    """Build graph_C from the C maxima and bags in a Go JSON export."""
    if not isinstance(document, dict) or document.get("format_version") != 1:
        raise ValueError("Unsupported or missing Go intervals JSON format")

    elements = document.get("elements")
    maxima = document.get("maxima")
    if not isinstance(elements, list) or not isinstance(maxima, list):
        raise ValueError("JSON must contain 'elements' and 'maxima' lists")

    element_count = len(elements)
    for expected_index, element in enumerate(elements):
        if (
            not isinstance(element, dict)
            or element.get("index") != expected_index
        ):
            raise ValueError("Element indices must be consecutive from zero")

    cliques = []
    for maximum in maxima:
        if not isinstance(maximum, dict):
            raise ValueError("Each maximum must be a JSON object")
        if maximum.get("type") != "C":
            continue

        bags = maximum.get("bags")
        if not isinstance(bags, list) or not bags:
            raise ValueError("Each C maximum must contain a non-empty 'bags' list")

        clique = []
        for bag in bags:
            if (
                not isinstance(bag, list)
                or not bag
                or any(type(index) is not int for index in bag)
                or any(index < 0 or index >= element_count for index in bag)
            ):
                raise ValueError("Each bag must contain valid element indices")
            clique.append(sorted(set(bag)))
        cliques.append(clique)

    hypergraph = hypergraph_from_cliques(range(element_count), cliques)
    components = connex(hypergraph)
    return graph_C(cliques, components)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Build a PNG graph_C from a clustules Go JSON export."
    )
    parser.add_argument("input", type=Path, help="Go intervals JSON file")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="PNG destination (default: out/<input-name>_graph.png)",
    )
    args = parser.parse_args(argv)

    try:
        document = json.loads(args.input.read_text(encoding="utf-8"))
        vertices, edges = graph_from_go_export(document)
        output = args.output or PROJECT_DIR / "out" / f"{args.input.stem}_graph.png"
        rendered = render_graph_C(vertices, edges, output, output_format="png")
    except (OSError, json.JSONDecodeError, ValueError) as error:
        parser.error(str(error))

    print(f"Sommets/arêtes de graph_C : {len(vertices)}/{len(edges)}")
    print(f"Graph PNG : {rendered}")


if __name__ == "__main__":
    main()
