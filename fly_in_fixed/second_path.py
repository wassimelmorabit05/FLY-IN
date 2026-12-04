"""Find a second route, allowing it to share zones with the first."""

from algorithm import Dijkstra
from graph import Graph


class SecondPath:
    """Search for an alternative route using Dijkstra."""

    def __init__(self, graph: Graph) -> None:
        """Keep the graph used by every search."""
        self.graph = graph

    def find_path(self, first: list[str]) -> list[str]:
        """Find a separate route, allowing shared zones when necessary."""
        if len(first) < 2:
            return []

        search = Dijkstra(self.graph)

        # First try a route that does not share any intermediate zones.
        path, _ = search.shortest_path(
            first[0], first[-1], blocked_zones=set(first[1:-1]),
            skip_direct=len(first) == 2,
        )

        if path:
            return path

        # If routes share zones, block one zone at a time.
        best_path: list[str] = []
        best_cost = float("inf")

        for zone in first[1:-1]:
            candidate, cost = search.shortest_path(
                first[0], first[-1], blocked_zones={zone}
            )

            if candidate and cost < best_cost:
                best_path = candidate
                best_cost = cost

        return best_path


class DisjointPaths:
    """Collect several routes that share no intermediate zone."""

    def __init__(self, graph: Graph) -> None:
        """Keep the graph used by every search."""
        self.graph = graph

    def find_all(self, first: list[str], limit: int) -> list[list[str]]:
        """Return `first` plus extra middle-zone-disjoint routes."""
        paths = [first]
        used = set(first[1:-1])
        search = Dijkstra(self.graph)
        direct = len(first) == 2
        while len(paths) < limit:
            path, _ = search.shortest_path(
                first[0], first[-1], blocked_zones=set(used),
                skip_direct=direct,
            )
            if not path:
                break
            paths.append(path)
            used.update(path[1:-1])
            direct = direct or len(path) == 2
        return paths
