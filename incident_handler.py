import re
import requests


class IncidentHandler:

    def __init__(self, api):
        self.api = api
        self.incidents = {}
        self.blocked_rooms = {}
        self.completed_relocations = set()

    @staticmethod
    def to_minutes(value):
        hours, minutes = map(int, value.split(":"))
        return hours * 60 + minutes

    def parse_notice(self, text):

        rooms = [
            int(number)
            for number in re.findall(
                r"\b[1-4]0[1-5]\b", text
            )
        ]

        deadline = re.search(
            r"\b\d{1,2}:\d{2}\b", text
        )

        if not rooms or not deadline:
            return None

        deadline_minutes = self.to_minutes(
            deadline.group()
        )

        duration = None
        lower_text = text.lower()

        if "one hour" in lower_text:
            duration = 60

        elif "two hours" in lower_text:
            duration = 120

        else:
            match = re.search(
                r"(\d+)\s*(hour|minute)",
                lower_text
            )

            if match:
                duration = int(match.group(1))

                if match.group(2) == "hour":
                    duration *= 60

        if duration is None:
            return None

        return {
            "rooms": sorted(set(rooms)),
            "deadline": deadline_minutes,
            "release_time": deadline_minutes + duration
        }

    def register(self, event_id, notice):

        if event_id in self.incidents:
            return

        text = notice["text"]

        if not all(
            word in text.lower()
            for word in ["empty", "clean"]
        ):
            print("Manual review required:", text)
            return

        incident = self.parse_notice(text)

        if incident is None:
            print("Manual review required:", text)
            return

        self.incidents[event_id] = incident

        for room in incident["rooms"]:

            self.blocked_rooms[room] = max(
                self.blocked_rooms.get(room, 0),
                incident["release_time"]
            )

        print("Incident registered:", incident)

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
                    "No relocation available:",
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
                    and error.response.status_code == 410
                ):
                    raise

                print("Relocation API error:", error)

            # Verify actual occupancy before marking
            # relocation successful.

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