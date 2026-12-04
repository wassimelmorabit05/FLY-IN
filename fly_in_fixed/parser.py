"""Read a map file and check that it is valid.

Every error message starts with the number of the bad line, so the user
knows exactly where to look in the file.
"""

from graph import Connection, MapData, Zone


class Parser:
    """Turn a map file into a MapData object (no pathfinding here)."""

    # The only keys allowed inside [ ... ] for each kind of line.
    ZONE_KEYS: frozenset[str] = frozenset({"zone", "color", "max_drones"})
    LINK_KEYS: frozenset[str] = frozenset({"max_link_capacity"})
    # The only zone types allowed after "zone=".
    ZONE_TYPES: tuple[str, ...] = ("normal", "restricted", "priority",
                                   "blocked")

    # ------------------------------------------------------------------
    # Step 1: read the file line by line
    # ------------------------------------------------------------------
    def parse(self, filename: str) -> MapData:
        """Return the map data, or raise ValueError with a clear message."""
        data = MapData()
        seen_links: set[frozenset[str]] = set()
        line_number = 0

        with open(filename, encoding="utf-8-sig") as source:
            for line_number, raw_line in enumerate(source, 1):
                # Remove the comment (everything after '#') and the spaces.
                line = raw_line.split("#", 1)[0].strip()
                if not line:
                    continue  # empty line or comment only
                try:
                    self.parse_line(line, data, seen_links)
                except ValueError as error:
                    raise ValueError(
                        f"line {line_number}: {error}"
                    ) from error

        # After the last line: the three mandatory things must exist.
        if not data.nb_drones:
            raise ValueError(
                f"end of file (after line {line_number}): missing nb_drones"
            )
        if not data.start:
            raise ValueError(
                f"end of file (after line {line_number}): missing start_hub"
            )
        if not data.end:
            raise ValueError(
                f"end of file (after line {line_number}): missing end_hub"
            )
        return data

    def parse_line(self, line: str, data: MapData,
                   seen_links: set[frozenset[str]]) -> None:
        """Send one line to the right method, depending on its keyword."""
        # "hub: roof1 3 4 [color=red]" -> key="hub", value="roof1 3 4 ..."
        key, separator, value = line.partition(":")
        key = key.strip()
        value = value.strip()

        if not separator:
            raise ValueError("expected 'key: value'")
        if data.nb_drones == 0 and key != "nb_drones":
            raise ValueError("first meaningful line must define nb_drones")

        if key == "nb_drones":
            if data.nb_drones:
                raise ValueError("duplicate nb_drones")
            data.nb_drones = self.positive_integer(value, "nb_drones")
        elif key in ("start_hub", "end_hub", "hub"):
            self.parse_zone(key, value, data)
        elif key == "connection":
            self.parse_connection(value, data, seen_links)
        else:
            raise ValueError(f"unknown directive '{key}'")

    # ------------------------------------------------------------------
    # Step 2: small helpers (numbers and [metadata])
    # ------------------------------------------------------------------
    @staticmethod
    def integer(text: str, field: str) -> int:
        """Convert text to an int. Accept '5', '+5' and '-5' only."""
        digits = text
        if digits[:1] in ("+", "-"):
            digits = digits[1:]  # remove one sign at the start
        if not (digits.isascii() and digits.isdecimal()):
            raise ValueError(f"{field} must be an integer")
        return int(text)

    def positive_integer(self, text: str, field: str) -> int:
        """Same as integer(), but the number must be 1 or more."""
        number = self.integer(text, field)
        if number <= 0:
            raise ValueError(f"{field} must be positive")
        return number

    @staticmethod
    def read_metadata(text: str, allowed_keys: frozenset[str]
                      ) -> dict[str, str]:
        """Read '[key=value key=value]' and return {'key': 'value'}.

        An empty text means "no metadata" and gives an empty dict.
        """
        if text == "":
            return {}

        # The block must be exactly one pair of brackets: [ ... ]
        starts_ok = text.startswith("[")
        ends_ok = text.endswith("]")
        if not (starts_ok and ends_ok):
            raise ValueError("metadata must be one complete [...] block")
        if text.count("[") != 1 or text.count("]") != 1:
            raise ValueError("metadata must be one complete [...] block")

        tags: dict[str, str] = {}
        inside = text[1:-1]  # remove the two brackets
        for token in inside.split():
            if token.count("=") != 1:
                raise ValueError("metadata must use key=value")
            key, value = token.split("=")
            if key not in allowed_keys:
                raise ValueError(f"unknown metadata key '{key}'")
            if key in tags:
                raise ValueError(f"duplicate metadata key '{key}'")
            if value == "":
                raise ValueError(f"missing value for '{key}'")
            tags[key] = value
        return tags

    # ------------------------------------------------------------------
    # Step 3: zones
    # ------------------------------------------------------------------
    def parse_zone(self, key: str, value: str, data: MapData) -> None:
        """Check one zone line and store the zone in data."""
        # "roof1 3 4 [color=red]" -> ["roof1", "3", "4", "[color=red]"]
        words = value.split(maxsplit=3)
        if len(words) < 3:
            raise ValueError("zone needs a name and integer x/y coordinates")

        name = words[0]
        x_text = words[1]
        y_text = words[2]

        # The metadata block is optional.
        metadata_text = ""
        if len(words) == 4:
            metadata_text = words[3]
        tags = self.read_metadata(metadata_text, self.ZONE_KEYS)

        # Name and role checks.
        if "-" in name:
            raise ValueError("zone names cannot contain dashes")
        if name in data.zones:
            raise ValueError(f"duplicate zone '{name}'")
        if key == "start_hub" and data.start:
            raise ValueError("duplicate start_hub")
        if key == "end_hub" and data.end:
            raise ValueError("duplicate end_hub")

        # Zone type (default: normal).
        zone_type = tags.get("zone", "normal")
        if zone_type not in self.ZONE_TYPES:
            raise ValueError(f"invalid zone type '{zone_type}'")

        # Capacity: start and end have no limit, so max_drones is ignored.
        if key == "hub":
            capacity = self.positive_integer(
                tags.get("max_drones", "1"), "max_drones"
            )
        else:
            capacity = data.nb_drones

        x = self.integer(x_text, "x")
        y = self.integer(y_text, "y")
        color = tags.get("color", "none")
        data.zones[name] = Zone(name, x, y, zone_type, color, capacity)

        if key == "start_hub":
            data.start = name
        elif key == "end_hub":
            data.end = name

    # ------------------------------------------------------------------
    # Step 4: connections
    # ------------------------------------------------------------------
    def parse_connection(self, value: str, data: MapData,
                         seen_links: set[frozenset[str]]) -> None:
        """Check one connection line and store it in data."""
        # "a-b [max_link_capacity=2]" -> ["a-b", "[max_link_capacity=2]"]
        words = value.split(maxsplit=1)
        if len(words) == 0 or words[0].count("-") != 1:
            raise ValueError("connection needs 'zone1-zone2'")

        first, second = words[0].split("-")

        # The metadata block is optional.
        metadata_text = ""
        if len(words) == 2:
            metadata_text = words[1]
        tags = self.read_metadata(metadata_text, self.LINK_KEYS)

        if first == second:
            raise ValueError("a connection cannot link a zone to itself")
        if first not in data.zones or second not in data.zones:
            raise ValueError("connection references an undefined zone")

        # a-b and b-a are the same connection.
        link_id = frozenset((first, second))
        if link_id in seen_links:
            raise ValueError(f"duplicate connection '{first}-{second}'")

        capacity = self.positive_integer(
            tags.get("max_link_capacity", "1"), "max_link_capacity"
        )
        data.connections.append(Connection(first, second, capacity))
        seen_links.add(link_id)
