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
        "can't climb stairs",
        "mobility",
        "walking difficulty",
        "ground floor",
        "first floor",
        "floor 1",
        "crutches",
        "walking frame",
        "knee surgery",
        "hip surgery",
        "can't manage a single step",
        "cannot manage a single step",
        "unable to climb",
        "cannot use stairs",
        "can't use stairs",
        "difficulty walking",
        "avoid stairs",
        "without stairs"
    ]

    BIGGER_ROOM_KEYWORDS = [
        "bigger bed",
        "larger bed",
        "double bed",
        "bigger room",
        "larger room",
        "sister is joining",
        "partner is joining",
        "partner got the days off",
        "partner will join",
        "partner is coming",
        "joining me",
        "coming with me",
        "two of us",
        "another guest",
        "additional guest",
        "extra person",
        "booked for one but"
    ]

    def __init__(self, api):

        self.api = api
        self.blocked_rooms = set()

    @staticmethod
    def normalize(text):

        return (
            (text or "")
            .lower()
            .replace("’", "'")
            .replace("–", "-")
        )

    def requires_accessibility(self, booking):

        comment = self.normalize(
            booking.get("comment")
        )

        return bool(
            booking.get("step_free", False)
            or any(
                word in comment
                for word in self.ACCESSIBILITY_KEYWORDS
            )
        )

    def required_room_rank(self, booking):

        required_rank = self.ROOM_RANK[
            booking["room_type"]
        ]

        comment = self.normalize(
            booking.get("comment")
        )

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

        comment = self.normalize(
            booking.get("comment")
        )

        if self.requires_accessibility(booking):
            return 1

        floor_numbers = {
            "first": 1,
            "second": 2,
            "third": 3,
            "fourth": 4,
            "one": 1,
            "two": 2,
            "three": 3,
            "four": 4
        }

        patterns = [
            (
                r"(?:nothing above|not above|"
                r"no higher than|at most|"
                r"no floors above|no higher up than)"
                r"\s+(?:the\s+)?"
                r"(first|second|third|fourth|[1-4])"
                r"(?:st|nd|rd|th)?\s+"
                r"(?:floor|level)"
            ),
            (
                r"(?:the\s+)?"
                r"(one|two|three|four|[1-4])"
                r"\s+(?:lowest|bottom)"
                r"\s+(?:floors?|levels?)"
            )
        ]

        limits = []

        for pattern in patterns:

            match = re.search(pattern, comment)

            if match:

                value = match.group(1)

                if value.isdigit():
                    limits.append(int(value))
                else:
                    limits.append(
                        floor_numbers[value]
                    )

        if any(
            phrase in comment
            for phrase in [
                "scared of heights",
                "afraid of heights",
                "fear of heights",
                "panics when she looks down",
                "panics when he looks down",
                "vertigo",
                "lower floors only",
                "low floor please"
            ]
        ):

            limits.append(2)

        return min(limits) if limits else 4

    def suitable_rooms(self, booking, rooms):

        required_rank = self.required_room_rank(
            booking
        )

        accessibility = self.requires_accessibility(
            booking
        )

        maximum_floor = self.maximum_floor(
            booking
        )

        comment = self.normalize(
            booking.get("comment")
        )

        candidates = []

        for room in rooms:

            if room["room"] in self.blocked_rooms:
                continue

            if room["occupied_by"] is not None:
                continue

            if not room["clean"]:
                continue

            if room["cleaner_inside"]:
                continue

            if (
                self.ROOM_RANK[room["type"]]
                < required_rank
            ):
                continue

            if accessibility and room["floor"] != 1:
                continue

            if room["floor"] > maximum_floor:
                continue

            floor_match = re.search(
                r"\bfloor\s+([1-4])\b",
                comment
            )

            if (
                floor_match
                and not accessibility
                and maximum_floor == 4
            ):

                if room["floor"] != int(
                    floor_match.group(1)
                ):
                    continue

            candidates.append(room)

        return candidates

    def find_best_room(self, booking, rooms):

        candidates = self.suitable_rooms(
            booking,
            rooms
        )

        if not candidates:
            return None

        accessibility = self.requires_accessibility(
            booking
        )

        candidates.sort(
            key=lambda room: (
                self.ROOM_RANK[room["type"]],
                room["floor"] == 1
                and not accessibility,
                room["room"]
            )
        )

        return candidates[0]

    def plan_relocation(self, booking, rooms):

        current_room = next(
            (
                room for room in rooms
                if room["occupied_by"]
                == booking["booking_id"]
            ),
            None
        )

        if current_room is None:
            return None

        updated_booking = booking.copy()

        if (
            self.ROOM_RANK[current_room["type"]]
            > self.required_room_rank(booking)
        ):

            updated_booking["room_type"] = (
                current_room["type"]
            )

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

        if any(
            room["occupied_by"]
            == booking["booking_id"]
            for room in rooms
        ):

            return True

        best_room = self.find_best_room(
            booking,
            rooms
        )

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

        booking["room"] = best_room["room"]

        print(
            f"Assigned {booking['booking_id']} "
            f"to room {best_room['room']}"
        )

        return True