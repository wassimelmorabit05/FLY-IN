"""Find the fastest route by scanning a Dijkstra table."""

import heapq
from math import inf
from graph import Graph


class DijkstraRow:
    """Track what the search knows about one zone."""

    def __init__(self) -> None:
        """Start with a zone that is not reached yet."""
        self.turns: float = inf
        self.priority_count: int = 0
        self.previous: str | None = None
        self.visited: bool = False


class Dijkstra:
    """Find a shortest path, preferring priority zones on equal travel time."""

    def __init__(self, graph: Graph) -> None:
        """Keep the graph used by every search."""
        self.graph = graph

    @staticmethod
    def next_zone(
        queue: list[tuple[float, int, str]],
        table: dict[str, DijkstraRow],
    ) -> str | None:
        """Pop the best unvisited zone; stale heap entries are skipped."""
        while queue:
            _, _, name = heapq.heappop(queue)
            if not table[name].visited:
                return name
        return None

    def shortest_path(
        self, start: str, end: str, blocked_zones: set[str] | None = None,
        *, skip_direct: bool = False,
    ) -> tuple[list[str], float]:
        """Return the route and travel time, or an empty route and infinity."""
        if blocked_zones is None:
            blocked_zones = set()
        table = {
            name: DijkstraRow() for name, zone in self.graph.zones.items()
            if zone.kind != "blocked" and name not in blocked_zones
        }
        if start not in table or end not in table:
            return [], inf
        table[start].turns = 0
        queue: list[tuple[float, int, str]] = [(0, 0, start)]

        while True:
            current = self.next_zone(queue, table)
            if current is None:
                return [], inf
            row = table[current]
            row.visited = True
            if current == end:
                break

            for neighbor in self.graph.neighbors[current]:
                if neighbor not in table or table[neighbor].visited:
                    continue
                if skip_direct and current == start and neighbor == end:
                    continue

                zone = self.graph.zones[neighbor]
                turns = row.turns + zone.movement_cost()
                priorities = row.priority_count + int(zone.kind == "priority")
                neighbor_row = table[neighbor]
                known_score = (neighbor_row.turns,
                               -neighbor_row.priority_count)
                if (turns, -priorities) < known_score:
                    neighbor_row.turns = turns
                    neighbor_row.priority_count = priorities
                    neighbor_row.previous = current
                    heapq.heappush(queue, (turns, -priorities, neighbor))

        path: list[str] = []
        name: str | None = end
        while name is not None:
            path.append(name)
            name = table[name].previous
        path.reverse()
        return path, table[end].turns
