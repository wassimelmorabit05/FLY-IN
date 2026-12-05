"""Replay the output one turn at a time using basic Pygame drawing."""

import pygame

from graph import Graph, Zone


class Visualizer:
    """Draw zones, connections and current drone positions."""

    def __init__(self, graph: Graph, turns: list[str]) -> None:
        """Prepare screen positions; the GUI never changes the simulation."""
        self.graph = graph
        self.turns = turns
        self.width = 1400
        self.height = 860
        self.radius = 14
        self.points = self.map_points()
        self.turn_index = 0
        self.positions: dict[str, str] = {}
        self.reset()

    def map_points(self) -> dict[str, tuple[int, int]]:
        """Fit integer map coordinates inside the whole drawing area."""
        left, top = 70, 90
        area_w = float(max(self.width - 140, 100))
        area_h = float(max(self.height - 200, 100))
        xs = [zone.x for zone in self.graph.zones.values()]
        ys = [zone.y for zone in self.graph.zones.values()]
        width = max(xs) - min(xs)
        height = max(ys) - min(ys)
        # Ratios keep even very large integer coordinates safe to display.
        if not width and not height:
            draw_width, draw_height = 0.0, 0.0
        elif width * area_h >= height * area_w:
            draw_width, draw_height = area_w, height / max(width, 1) * area_w
        else:
            draw_width, draw_height = width / height * area_h, area_h
        points: dict[str, tuple[int, int]] = {}
        for name, zone in self.graph.zones.items():
            x = left + (area_w - draw_width) / 2
            y = top + (area_h - draw_height) / 2
            points[name] = (
                int(x + (zone.x - min(xs)) / max(width, 1) * draw_width),
                int(y + (max(ys) - zone.y) / max(height, 1) * draw_height)
            )
        shortest = float("inf")
        for link in self.graph.connections:
            x1, y1 = points[link.first]
            x2, y2 = points[link.second]
            points[link.name] = ((x1 + x2) // 2, (y1 + y2) // 2)
            shortest = min(shortest, ((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5)
        # Zones grow with the map but never touch their neighbors.
        self.radius = 14
        if shortest != float("inf"):
            self.radius = max(8, min(24, int(shortest * 0.32)))
        return points

    def reset(self) -> None:
        """Return the replay to turn zero."""
        self.turn_index = 0
        self.positions = {
            f"D{i}": self.graph.start
            for i in range(1, self.graph.nb_drones + 1)
        }

    def advance(self) -> None:
        """Apply one complete output line, removing delivered drones."""
        if self.turn_index == len(self.turns):
            return
        for movement in self.turns[self.turn_index].split():
            drone, destination = movement.split("-", 1)
            if destination == self.graph.end:
                del self.positions[drone]
            else:
                self.positions[drone] = destination
        self.turn_index += 1

    @staticmethod
    def color(zone: Zone) -> pygame.Color:
        """Use known colors and a stable fallback for custom color names."""
        if zone.color == "none":
            return pygame.Color(80, 145, 210)
        try:
            return pygame.Color(zone.color)
        except ValueError:
            number = sum(ord(char) for char in zone.color)
            return pygame.Color(80 + number % 150,
                                80 + number * 3 % 150,
                                80 + number * 7 % 150)

    def text(self, message: str, point: tuple[int, int],
             centered: bool = False) -> None:
        """Render text onto a small dark background for readability."""
        surface = self.font.render(message, True, "white", (23, 29, 40))
        rectangle = surface.get_rect()
        if centered:
            rectangle.center = point
        else:
            rectangle.topleft = point
        self.screen.blit(surface, rectangle)

    def draw(self) -> None:
        """Draw one frame from the current replay state."""
        self.screen.fill((23, 29, 40))
        for link in self.graph.connections:
            pygame.draw.line(self.screen, (80, 90, 110),
                             self.points[link.first],
                             self.points[link.second], 2)
        for name, zone in self.graph.zones.items():
            x, y = self.points[name]
            r = self.radius
            pygame.draw.circle(self.screen, self.color(zone), (x, y), r)
            pygame.draw.circle(self.screen, "white", (x, y), r, 1)
            if zone.kind == "restricted":
                pygame.draw.circle(self.screen, "white", (x, y), r + 4, 1)
            elif zone.kind == "blocked":
                k = int(r * 0.65)
                pygame.draw.line(self.screen, "white",
                                 (x - k, y - k), (x + k, y + k), 3)
                pygame.draw.line(self.screen, "white",
                                 (x - k, y + k), (x + k, y - k), 3)
            if len(self.graph.zones) <= 20:
                label = name if len(name) <= 12 else name[:9] + "..."
                self.text(label, (x, y - r - 16), centered=True)

        groups: dict[str, list[str]] = {}
        for drone, location in self.positions.items():
            groups.setdefault(location, []).append(drone)
        for location, drones in groups.items():
            x, y = self.points[location]
            pygame.draw.circle(self.screen, "gold", (x, y),
                               max(4, self.radius // 2))
            label = drones[0] if len(drones) == 1 else f"{len(drones)} drones"
            self.text(label, (x, y + self.radius + 18), centered=True)

        delivered = self.graph.nb_drones - len(self.positions)
        self.text(f"FLY-IN   |   Turn {self.turn_index}/{len(self.turns)}"
                  f"   |   Delivered {delivered}/{self.graph.nb_drones}",
                  (24, 18))
        self.text("SPACE / RIGHT: next turn     R: restart     ESC: close",
                  (24, 46))
        self.draw_details(groups)

    def draw_details(self, groups: dict[str, list[str]]) -> None:
        """Show full names, capacities and drone IDs near the mouse."""
        mouse = pygame.mouse.get_pos()
        nearest = min(self.points, key=lambda name: (
            (self.points[name][0] - mouse[0]) ** 2
            + (self.points[name][1] - mouse[1]) ** 2
        ))
        x, y = self.points[nearest]
        if (x - mouse[0]) ** 2 + (y - mouse[1]) ** 2 > 35 ** 2:
            return
        drones = groups.get(nearest, [])
        if nearest in self.graph.zones:
            zone = self.graph.zones[nearest]
            capacity = str(zone.capacity)
            if nearest in (self.graph.start, self.graph.end):
                capacity = "unlimited"
            detail = (f"{nearest} | {zone.kind} | color={zone.color} | "
                      f"occupancy {len(drones)}/{capacity}")
        else:
            link = next(link for link in self.graph.connections
                        if link.name == nearest)
            detail = (f"{nearest} | in transit "
                      f"{len(drones)}/{link.capacity}")
        self.text(detail[:140], (24, self.height - 70))
        ids = ", ".join(drones)
        if len(ids) > 130:
            ids = ids[:127] + "..."
        self.text("Drones: " + (ids or "none"), (24, self.height - 40))

    def show(self) -> None:
        """Handle events, draw frames and always release Pygame resources."""
        try:
            pygame.display.init()
            pygame.font.init()
            info = pygame.display.Info()
            if info.current_w > 0 and info.current_h > 0:
                self.width = max(900, min(1600, info.current_w - 80))
                self.height = max(600, min(950, info.current_h - 120))
            self.screen = pygame.display.set_mode(
                (self.width, self.height), pygame.RESIZABLE
            )
            self.points = self.map_points()
            pygame.display.set_caption("Fly-in")
            self.font = pygame.font.Font(None, 20)
            clock = pygame.time.Clock()
            running = True
            while running:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                    elif event.type == pygame.VIDEORESIZE:
                        self.width = max(600, event.w)
                        self.height = max(400, event.h)
                        self.screen = pygame.display.set_mode(
                            (self.width, self.height), pygame.RESIZABLE
                        )
                        self.points = self.map_points()
                    elif event.type == pygame.KEYDOWN:
                        if event.key in (pygame.K_SPACE, pygame.K_RIGHT):
                            self.advance()
                        elif event.key == pygame.K_r:
                            self.reset()
                        elif event.key == pygame.K_ESCAPE:
                            running = False
                self.draw()
                pygame.display.flip()
                clock.tick(30)
        except pygame.error as error:
            raise RuntimeError(
                f"Pygame: {error}. Use --no-gui if no display is available."
            ) from error
        finally:
            pygame.quit()
