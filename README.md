*This project has been created as part of the 42 curriculum by oel-mora.*

# Fly-in

## Description

Fly-in routes a fleet of drones from a start zone to an end zone in as few
simulation turns as possible. Zones and connections have capacities, and some
zones are restricted (2 turns), priority (preferred) or blocked (forbidden).

Pipeline: Parsing -> Graph -> Dijkstra -> Extra paths -> Simulation -> Display.
The code is fully object-oriented and typed (flake8 and mypy clean). Graph logic
uses only the standard library; Pygame is used only for the display.

| File | Role |
|---|---|
| `parser.py` | `Parser`: reads and validates the map file |
| `graph.py` | `Zone`, `Connection`, `MapData`, `Graph` (adjacency) |
| `algorithm.py` | `Dijkstra`: shortest path, priority zones preferred |
| `second_path.py` | `SecondPath`, `DisjointPaths`: alternative routes |
| `simulation.py` | `Route`, `Drone`, `Simulation`: scheduling and output |
| `visualization.py` | `Visualizer`: Pygame replay of the output |
| `main.py` | `Main`: command line, error handling, route selection |

## Instructions

Requires Python 3.10+ and [uv](https://docs.astral.sh/uv/) (Pygame 2.6.1).

```sh
make install                        # install dependencies
make run                            # default map, opens the GUI
make run MAP=maps/hard/01_maze_nightmare.txt
make lint                           # flake8 + mypy with the subject's flags
make debug                          # pdb on main.py
make clean                          # remove __pycache__ and .mypy_cache
```
In `make debug`, type `restart MAP_FILE --no-gui` at the `(Pdb)` prompt.

Direct usage:

```sh
uv run python main.py MAP_FILE            # text output, then the GUI
uv run python main.py MAP_FILE --no-gui   # text only (no Pygame needed)
uv run python main.py MAP_FILE --no-gui --stats   # + paths and turn count
```

Only movement lines go to stdout; errors and statistics go to stderr. Errors
return exit code 1 with a message such as `Error: line 4: invalid zone type`.

## Algorithm explanation

1. **Parsing.** `Parser.parse()` reads the file once and builds `MapData`. It
   rejects: a missing or non-integer `nb_drones`, unknown zone types, missing or
   duplicate `start_hub`/`end_hub`, capacities that are zero, negative or not
   integers, duplicate zone names, duplicate connections (`a-b` equals `b-a`),
   undefined zones, self-links and bad `[metadata]`. `max_drones` on start and
   end is ignored. Errors name the line and the cause.
2. **Graph.** `Graph` builds `neighbors[a][b] = connection`; both directions
   share one `Connection` object, so they share one capacity.
3. **Dijkstra** (`heapq` priority queue). Cost of entering a zone is 1, or 2 for
   restricted. Blocked zones are removed. On equal time, the path with more
   priority zones wins, then the zone name breaks ties.
4. **Extra paths.** One path is rarely enough, so two helpers add routes:
   - `SecondPath` blocks every middle zone of the first path and searches again.
     If nothing is found (a shared junction), it blocks one zone at a time and
     keeps the cheapest alternative.
   - `DisjointPaths` repeats the search, blocking the middle zones already used,
     until no route is left or there are as many routes as drones.
5. **Simulation** uses a reservation calendar `used[(name, turn)]`.
   - `Route` cuts a path into one step per turn. A restricted entry becomes two
     steps: the connection, then the zone.
   - A drone looks for the earliest departure at which its *whole* journey fits
     (`can_depart`), then books it (`reserve`). It never changes its mind and
     only waits at the start, so deadlocks cannot happen.
   - Each drone compares the arrival time on every route and takes the earliest;
     on a tie the first route wins (`pick_route`).
   - Booking by turn gives simultaneous movement: a space freed this turn can be
     used this turn, and a restricted connection is free again on arrival.
6. **Selection.** `main.py` simulates `[first]`, `[first, second]` and the first
   `k` disjoint routes for each `k >= 3`, and keeps the result with fewest turns.
7. **Output.** One line per turn with `D<ID>-<zone>` or `D<ID>-<connection>`
   (drone still travelling to a restricted zone). Waiting drones are omitted.

Start and end zones have no capacity limit. A map with no route (disconnected or
blocked) is reported as unsolvable instead of crashing. The result is a
heuristic, not a proven optimum, but all provided maps reach their optimum.

### Complexity
`V` zones, `E` connections, `N` drones, `K` routes, `S` longest route, `T` turns.

- Graph: `O(V + E)`. Dijkstra: `O((V + E) log V)`, one table per run.
- Paths: one run for `first`; `SecondPath` at most `V` runs, and only when no
  disjoint route exists; `DisjointPaths` at most `min(N, K)` runs. Each path is
  computed once and never recalculated during the simulation.
- Scheduling: about `O(K * (N + T) * S)` per candidate, because turns found full
  are never retried (`next_departure`). Memory: `O(N * S + T)`.
- It handles very large fleets: 200 000 drones on a small map run in ~2 seconds.

## Visualization

`Visualizer` replays the finished output; it cannot change the simulation.

- **Space / Right**: next turn. **R**: restart. **Esc**: close. Resizable window; the graph is scaled to fit.
- Zone colors come from the map; unknown single-word colors get a fixed
  fallback color and `none` is blue.
- Gold dot = drones (label shows the drone ID or the group size). A double ring
  marks restricted zones and an X marks blocked zones.
- A drone on a connection midpoint is flying toward a restricted zone.
- The header shows the turn and delivered drones. Hover a zone or connection
  for its name, type, color and occupancy with drone IDs.

## Example input and output

Input `maps/easy/01_linear_path.txt`:

```text
nb_drones: 2
start_hub: start 0 0 [color=green]
hub: waypoint1 1 0 [color=blue]
hub: waypoint2 2 0 [color=blue]
end_hub: goal 3 0 [color=red]
connection: start-waypoint1
connection: waypoint1-waypoint2
connection: waypoint2-goal
```

Output (4 turns, the optimum):

```text
D1-waypoint1
D1-waypoint2 D2-waypoint1
D1-goal D2-waypoint2
D2-goal
```

## Resources

- [Dijkstra's algorithm](https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm)
- [Python documentation](https://docs.python.org/3/)
- [Pygame documentation](https://www.pygame.org/docs/)
- [mypy documentation](https://mypy.readthedocs.io/)
- [Flake8 documentation](https://flake8.pycqa.org/)

AI tools were used to explain programming concepts, understand errors, and review code improvements during development.
