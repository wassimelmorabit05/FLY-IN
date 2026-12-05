"""Plan the journey of every drone, then print one line per turn.

The idea is simple: a "calendar" remembers what is already busy.
Each drone looks for the earliest turn where its WHOLE journey fits in
the calendar, books it, and never changes its mind afterwards.
"""

from graph import Connection, Graph, Zone


class Route:
    """A path cut into steps, one step per turn.

    Entering a normal or priority zone takes one turn (one step).
    Entering a restricted zone takes two turns (two steps):
    first the connection, then the zone itself.
    """

    def __init__(self, graph: Graph, path: list[str]) -> None:
        """Build the steps and what is busy during each step."""
        # stages[i]    = what the drone is "entering" at step i
        # resources[i] = what is busy during step i (needs free capacity)
        self.stages: list[Zone | Connection] = []
        self.resources: list[list[Zone | Connection]] = []

        for i in range(len(path) - 1):
            source = path[i]
            target = path[i + 1]
            zone = graph.zones[target]
            link = graph.neighbors[source][target]

            if zone.kind == "restricted":
                # Turn 1: the drone is on the connection.
                self.stages.append(link)
                self.resources.append([link])
                # Turn 2: the drone arrives in the zone.
                self.stages.append(zone)
                self.resources.append([zone])
            else:
                # One turn: the drone uses the connection and enters the zone.
                self.stages.append(zone)
                self.resources.append([link, zone])


class Drone:
    """One drone: its number, its route and the turn it leaves."""

    def __init__(self, drone_id: int, route: Route, departure: int) -> None:
        """Remember a journey that is already booked in the calendar."""
        self.id = drone_id
        self.route = route
        self.departure = departure


class Simulation:
    """Book every drone in a calendar, then build the output lines."""

    def __init__(self, graph: Graph, paths: list[list[str]]) -> None:
        """Prepare the routes and an empty calendar."""
        self.graph = graph
        self.routes = [Route(graph, path) for path in paths]
        # The calendar: (name of zone or connection, turn) -> drones booked.
        self.used: dict[tuple[str, int], int] = {}
        self.drones: list[Drone] = []

    def can_depart(self, route: Route, departure: int) -> bool:
        """Return True if the whole journey fits, if it leaves at `departure`.

        Nothing is booked here: we only look at the calendar.
        """
        for step, resources in enumerate(route.resources):
            turn = departure + step
            for resource in resources:
                # Start and end zones have no capacity limit.
                if resource.name in (self.graph.start, self.graph.end):
                    continue
                booked = self.used.get((resource.name, turn), 0)
                if booked >= resource.capacity:
                    return False  # full on that turn
        return True

    def reserve(self, route: Route, departure: int) -> None:
        """Write the whole journey in the calendar."""
        for step, resources in enumerate(route.resources):
            turn = departure + step
            for resource in resources:
                key = (resource.name, turn)
                self.used[key] = self.used.get(key, 0) + 1

    def earliest_departure(self, route: Route, first_turn: int) -> int:
        """Try turn after turn until the journey fits in the calendar."""
        departure = first_turn
        while not self.can_depart(route, departure):
            departure += 1
        return departure

    def pick_route(self, next_departure: list[int]) -> tuple[int, int]:
        """Return (route index, departure turn) giving the earliest arrival.

        If two routes arrive at the same turn, the first route wins.
        `next_departure[i]` is the first turn worth trying for route i:
        turns before it are already full, because bookings only grow.
        """
        best_index = -1
        best_arrival = 0
        best_departure = 0

        for index, route in enumerate(self.routes):
            departure = self.earliest_departure(route, next_departure[index])
            next_departure[index] = departure
            arrival = departure + len(route.stages) - 1

            if best_index == -1 or arrival < best_arrival:
                best_index = index
                best_arrival = arrival
                best_departure = departure
        return best_index, best_departure

    def run(self) -> list[str]:
        """Book drones one by one (D1, D2, ...) and return the output."""
        self.used.clear()
        self.drones.clear()
        # Every route can be tried from turn 1 at the beginning.
        next_departure = [1] * len(self.routes)

        for drone_id in range(1, self.graph.nb_drones + 1):
            index, departure = self.pick_route(next_departure)
            route = self.routes[index]
            self.reserve(route, departure)
            self.drones.append(Drone(drone_id, route, departure))
        return self.output()

    def output(self) -> list[str]:
        """Build one text line per turn, e.g. 'D1-roof1 D2-corridorA'.

        A drone that waits does not appear in the line of that turn.
        """
        turns: list[list[str]] = []  # turns[0] is turn 1, and so on

        for drone in self.drones:
            for step, stage in enumerate(drone.route.stages):
                turn_number = drone.departure + step
                # Add empty turns until this turn exists.
                while len(turns) < turn_number:
                    turns.append([])
                turns[turn_number - 1].append(f"D{drone.id}-{stage.name}")

        return [" ".join(moves) for moves in turns]
