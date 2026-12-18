import re
import requests


class IncidentHandler:

    NUMBER_WORDS = {
        "a": 1,
        "an": 1,
        "one": 1,
        "two": 2,
        "three": 3,
        "four": 4,
        "five": 5,
        "six": 6,
        "fifteen": 15,
        "twenty": 20,
        "thirty": 30,
        "forty-five": 45,
        "sixty": 60,
        "ninety": 90
    }

    def __init__(self, api):
        self.api = api
        self.incidents = {}
        self.blocked_rooms = {}
        self.completed_relocations = set()
        self.unrecognized_notices = set()

    @staticmethod
    def to_minutes(value):
        hours, minutes = map(int, value.split(":"))
        return hours * 60 + minutes

    def extract_deadline(self, text):

        pattern = (
            r"\b(?P<hour>\d{1,2})"
            r":(?P<minute>\d{2})"
            r"\s*(?P<period>am|pm)?\b"
        )

        matches = list(
            re.finditer(pattern, text, re.IGNORECASE)
        )

        for match in matches:

            hour = int(match.group("hour"))
            minute = int(match.group("minute"))
            period = match.group("period")

            if minute > 59:
                continue

            if period:

                if not 1 <= hour <= 12:
                    continue

                hour %= 12

                if period.lower() == "pm":
                    hour += 12

            if hour > 23:
                continue

            return hour * 60 + minute

        # Support formats such as 5 PM.

        match = re.search(
            r"\b(\d{1,2})\s*(am|pm)\b",
            text,
            re.IGNORECASE
        )

        if match:

            hour = int(match.group(1))

            if not 1 <= hour <= 12:
                return None

            hour %= 12

            if match.group(2).lower() == "pm":
                hour += 12

            return hour * 60

        return None

    def extract_duration(self, text):

        text = text.lower()

        if re.search(
            r"\b(?:half an hour|half hour)\b",
            text
        ):
            return 30

        if re.search(
            r"\b(?:one and a half hours|an hour and a half)\b",
            text
        ):
            return 90

        number_words = "|".join(
            sorted(
                self.NUMBER_WORDS,
                key=len,
                reverse=True
            )
        )

        pattern = (
            rf"\b(\d+(?:\.\d+)?|{number_words})"
            r"[\s-]+(hours?|minutes?|hrs?|mins?)\b"
        )

        # Prefer explicit holding-duration phrases.

        duration_pattern = (
            r"(?:for|remain.*?for|stay.*?for)"
            r"\s+(?:the next\s+)?"
            + pattern
        )

        match = re.search(duration_pattern, text)

        if not match:
            match = re.search(pattern, text)

        if not match:
            return None

        value = match.group(1)
        unit = match.group(2)

        if value in self.NUMBER_WORDS:
            amount = self.NUMBER_WORDS[value]
        else:
            amount = float(value)

        if unit.startswith(("hour", "hr")):
            amount *= 60

        return int(amount) if amount > 0 else None

    def extract_rooms(self, text):

        return sorted(
            {
                int(number)
                for number in re.findall(
                    r"\b[1-4]0[1-5]\b",
                    text
                )
            }
        )

    def is_inspection_notice(self, text):

        text = text.lower()

        inspection_terms = [
            "inspection",
            "inspector",
            "audit",
            "safety check",
            "compliance check",
            "fire marshal",
            "health officer"
        ]

        vacancy_terms = [
            "empty",
            "vacant",
            "unoccupied",
            "clear",
            "vacate",
            "no guests",
            "guest-free",
            "move",
            "relocate",
            "transfer"
        ]

        cleaning_terms = [
            "clean",
            "spotless",
            "sanitized",
            "sanitised",
            "tidy",
            "ready",
            "prepared"
        ]

        inspection = any(
            term in text
            for term in inspection_terms
        )

        vacancy = any(
            term in text
            for term in vacancy_terms
        )

        cleaning = any(
            term in text
            for term in cleaning_terms
        )

        return vacancy and (inspection or cleaning)

    def parse_notice(self, text):

        rooms = self.extract_rooms(text)
        deadline = self.extract_deadline(text)
        duration = self.extract_duration(text)

        if not rooms or deadline is None:
            return None

        if duration is None:

            # Support an explicit ending time.

            end_match = re.search(
                r"\b(?:until|through|ending at)\s+"
                r"(\d{1,2}:\d{2}\s*(?:am|pm)?)",
                text,
                re.IGNORECASE
            )

            if not end_match:
                return None

            release_time = self.extract_deadline(
                end_match.group(1)
            )

            if (
                release_time is None
                or release_time <= deadline
            ):
                return None

        else:
            release_time = deadline + duration

        return {
            "rooms": rooms,
            "deadline": deadline,
            "release_time": release_time
        }

    def register(self, event_id, notice):

        if event_id in self.incidents:
            return

        if event_id in self.unrecognized_notices:
            return

        text = notice.get("text", "")

        if not self.is_inspection_notice(text):

            self.unrecognized_notices.add(event_id)

            print("Manual review required:", text)
            return

        incident = self.parse_notice(text)

        if incident is None:

            self.unrecognized_notices.add(event_id)

            print("Unable to parse notice:", text)
            return

        self.incidents[event_id] = incident

        for room in incident["rooms"]:

            self.blocked_rooms[room] = max(
                self.blocked_rooms.get(room, 0),
                incident["release_time"]
            )

        print("INCIDENT REGISTERED:", incident)

    def is_blocked(self, room, hotel_time):

        current_time = self.to_minutes(hotel_time)

        return current_time < self.blocked_rooms.get(
            room, 0
        )

    def get_blocked_rooms(self, hotel_time):

        return {
            room
            for room in self.blocked_rooms
            if self.is_blocked(room, hotel_time)
        }

    def process_relocations(
        self,
        bookings,
        room_manager,
        hotel_time
    ):

        blocked_rooms = self.get_blocked_rooms(
            hotel_time
        )

        room_manager.blocked_rooms = blocked_rooms

        if not blocked_rooms:
            return []

        pending_plans = []

        for room_number in sorted(blocked_rooms):

            response = self.api.get_rooms()
            rooms = response["rooms"]

            current_room = next(
                (
                    room for room in rooms
                    if room["room"] == room_number
                ),
                None
            )

            if current_room is None:
                continue

            booking_id = current_room["occupied_by"]

            if booking_id is None:
                continue

            booking = bookings.get(booking_id)

            if booking is None:

                print(
                    "Booking unavailable:",
                    booking_id
                )

                continue

            plan = room_manager.plan_relocation(
                booking,
                rooms
            )

            if plan is None:

                print(
                    "No suitable relocation:",
                    booking_id
                )

                continue

            try:

                print(
                    f"RELOCATING {booking_id}: "
                    f"{plan['from_room']} -> "
                    f"{plan['to_room']}"
                )

                self.api.assign_room(
                    booking_id,
                    plan["to_room"]
                )

            except requests.RequestException as error:

                if (
                    error.response is not None
                    and error.response.status_code
                    in (401, 403, 409, 410)
                ):
                    raise

                print("Relocation API error:", error)

            updated_rooms = self.api.get_rooms()["rooms"]

            occupied_rooms = [
                room["room"]
                for room in updated_rooms
                if room["occupied_by"] == booking_id
            ]

            if occupied_rooms == [plan["to_room"]]:

                self.completed_relocations.add(
                    (
                        booking_id,
                        plan["from_room"],
                        plan["to_room"]
                    )
                )

                booking["room"] = plan["to_room"]

                print(
                    f"RELOCATION SUCCESS: "
                    f"{booking_id} moved to "
                    f"{plan['to_room']}"
                )

                print(
                    f"Room {plan['from_room']} "
                    "ready for housekeeping."
                )

            else:

                pending_plans.append(plan)

                print(
                    "Relocation not confirmed:",
                    booking_id
                )

        return pending_plans