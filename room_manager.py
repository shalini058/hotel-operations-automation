import re


class RoomManager:

    ROOM_RANK = {
        "single": 1,
        "double": 2,
        "family": 3
    }

    ACCESSIBILITY_KEYWORDS = [
        "wheelchair",
        "step-free",
        "step free",
        "no stairs",
        "cannot climb stairs",
        "mobility",
        "walking difficulty",
        "ground floor",
        "first floor",
        "floor 1"
    ]

    BIGGER_ROOM_KEYWORDS = [
        "bigger bed",
        "larger bed",
        "double bed",
        "bigger room",
        "larger room",
        "sister is joining",
        "partner is joining"
    ]

    def __init__(self, api):
        self.api = api
        self.blocked_rooms = set()

    def requires_accessibility(self, booking):

        comment = (booking.get("comment") or "").lower()

        return (
            booking.get("step_free", False)
            or any(
                word in comment
                for word in self.ACCESSIBILITY_KEYWORDS
            )
        )

    def required_room_rank(self, booking):

        required_rank = self.ROOM_RANK[booking["room_type"]]

        comment = (booking.get("comment") or "").lower()

        if any(
            word in comment
            for word in self.BIGGER_ROOM_KEYWORDS
        ):
            required_rank = max(
                required_rank,
                self.ROOM_RANK["double"]
            )

        return required_rank

    def maximum_floor(self, booking):

        comment = (booking.get("comment") or "").lower()

        floor_numbers = {
            "first": 1,
            "second": 2,
            "third": 3,
            "fourth": 4
        }

        match = re.search(
            r"(?:nothing above|not above|no higher than|"
            r"at most|no floors above)\s+"
            r"(?:the\s+)?"
            r"(first|second|third|fourth|[1-4])"
            r"(?:st|nd|rd|th)?\s+floor",
            comment
        )

        if match:

            value = match.group(1)

            if value.isdigit():
                return int(value)

            return floor_numbers[value]

        if any(
            phrase in comment
            for phrase in [
                "scared of heights",
                "afraid of heights",
                "fear of heights"
            ]
        ):
            return 2

        return 4

    def suitable_rooms(self, booking, rooms):

        required_rank = self.required_room_rank(booking)

        requires_accessibility = (
            self.requires_accessibility(booking)
        )

        maximum_floor = self.maximum_floor(booking)

        comment = (booking.get("comment") or "").lower()

        candidates = []

        for room in rooms:

            # Exclude restricted rooms
            if room["room"] in self.blocked_rooms:
                continue

            # Exclude occupied rooms
            if room["occupied_by"] is not None:
                continue

            # Exclude dirty rooms
            if not room["clean"]:
                continue

            # Exclude rooms currently being cleaned
            if room["cleaner_inside"]:
                continue

            # Prevent room downgrades
            if self.ROOM_RANK[room["type"]] < required_rank:
                continue

            # Handle accessibility requirements
            if requires_accessibility and room["floor"] != 1:
                continue

            # Respect maximum floor restrictions
            if room["floor"] > maximum_floor:
                continue

            # Handle specific floor requests
            floor_match = re.search(
                r"\bfloor\s+([1-4])\b",
                comment
            )

            if floor_match and not requires_accessibility:
                if room["floor"] != int(floor_match.group(1)):
                    continue

            candidates.append(room)

        return candidates

    def find_best_room(self, booking, rooms):

        candidates = self.suitable_rooms(booking, rooms)

        if not candidates:
            return None

        candidates.sort(
            key=lambda room: (
                self.ROOM_RANK[room["type"]],

                room["floor"] == 1
                and not self.requires_accessibility(booking),

                room["room"]
            )
        )

        return candidates[0]

    def plan_relocation(self, booking, rooms):

        # Identify the guest's current room
        current_room = next(
            (
                room for room in rooms
                if room["occupied_by"] == booking["booking_id"]
            ),
            None
        )

        if current_room is None:
            return None

        # Preserve original booking information
        updated_booking = booking.copy()

        # Prevent downgrading the current room
        if (
            self.ROOM_RANK[current_room["type"]]
            > self.required_room_rank(booking)
        ):
            updated_booking["room_type"] = (
                current_room["type"]
            )

        # Find a suitable alternative room
        target_room = self.find_best_room(
            updated_booking,
            rooms
        )

        if target_room is None:
            return None

        return {
            "booking_id": booking["booking_id"],
            "from_room": current_room["room"],
            "to_room": target_room["room"]
        }

    def allocate(self, booking):

        rooms = self.api.get_rooms()["rooms"]

        # Prevent duplicate room assignments
        if any(
            room["occupied_by"] == booking["booking_id"]
            for room in rooms
        ):
            return True

        best_room = self.find_best_room(booking, rooms)

        if best_room is None:

            print(
                f"No suitable room for "
                f"{booking['booking_id']}"
            )

            return False

        self.api.assign_room(
            booking["booking_id"],
            best_room["room"]
        )

        print(
            f"Assigned {booking['booking_id']} "
            f"to room {best_room['room']}"
        )

        return True