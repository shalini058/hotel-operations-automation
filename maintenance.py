import requests


class Maintenance:

    REPAIR_DURATION = 45

    def __init__(self, api):

        self.api = api
        self.completed = set()
        self.busy_until = 0
        self.first_seen = {}
        self.last_repair_by_room = {}

    @staticmethod
    def to_minutes(hotel_time):

        hours, minutes = map(
            int,
            hotel_time.split(":")
        )

        return hours * 60 + minutes

    def find_guest_room(self, booking_id, rooms):

        return next(
            (
                room for room in rooms
                if room["occupied_by"] == booking_id
            ),
            None
        )

    def process(self, maintenance_requests):

        if not maintenance_requests:
            return

        pending = [
            (message_id, request)
            for message_id, request
            in maintenance_requests.items()
            if message_id not in self.completed
        ]

        if not pending:
            return

        response = self.api.get_rooms()

        rooms = response["rooms"]
        hotel_time = response["hotel_time"]

        current_time = self.to_minutes(
            hotel_time
        )

        for message_id, request in pending:

            self.first_seen.setdefault(
                message_id,
                current_time
            )

        if current_time < self.busy_until:
            return

        pending.sort(
            key=lambda item: (
                not item[1].get("urgent", False),
                self.first_seen[item[0]]
            )
        )

        for message_id, request in pending:

            booking_id = request.get("booking_id")

            room = self.find_guest_room(
                booking_id,
                rooms
            )

            if room is None:

                print(
                    f"Maintenance waiting: "
                    f"{booking_id} has no occupied room"
                )

                continue

            room_number = room["room"]

            try:

                result = self.api.repair_room(
                    room_number
                )

                dispatch_time = current_time

                # Safely handle optional API response time.

                if isinstance(result, dict):

                    response_time = result.get(
                        "hotel_time"
                    )

                    if isinstance(response_time, str):

                        try:

                            dispatch_time = self.to_minutes(
                                response_time
                            )

                        except ValueError:

                            dispatch_time = current_time

                self.busy_until = (
                    dispatch_time
                    + self.REPAIR_DURATION
                )

                self.completed.add(message_id)

                self.last_repair_by_room[
                    room_number
                ] = dispatch_time

                waiting_time = (
                    dispatch_time
                    - self.first_seen[message_id]
                )

                priority = (
                    "URGENT"
                    if request.get("urgent")
                    else "NORMAL"
                )

                print(
                    f"REPAIR DISPATCHED | "
                    f"Room: {room_number} | "
                    f"Booking: {booking_id} | "
                    f"Priority: {priority} | "
                    f"Waiting: {waiting_time} minutes"
                )

                return

            except requests.RequestException as error:

                response = error.response

                if response is not None:

                    status = response.status_code

                    if status in (401, 403, 410):
                        raise

                    if status == 409:

                        print(
                            "Repair conflict. "
                            "Will check again next cycle."
                        )

                        return

                print(
                    f"Maintenance API error: {error}"
                )

                return