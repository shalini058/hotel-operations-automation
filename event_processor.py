import requests

from room_manager import RoomManager


class EventProcessor:

    def __init__(self, api):

        self.api = api
        self.room_manager = RoomManager(api)

        self.cursor = 0
        self.processed_events = set()

        self.bookings = {}
        self.cancelled = set()
        self.departed = set()

        self.pending_arrivals = set()
        self.arrival_times = {}

        self.messages = {}
        self.notices = {}

    def initialize(self):

        bookings = self.api.get_all_bookings()

        self.bookings = {
            booking["booking_id"]: booking
            for booking in bookings
        }

        print(
            f"Loaded {len(self.bookings)} bookings"
        )

    def process_events(self):

        response = self.api.get_events(
            after=self.cursor
        )

        events = response["events"]

        events.sort(
            key=lambda event: (
                event["occurred_at"],
                event["seq"]
            )
        )

        for event in events:

            event_id = event["event_id"]

            if event_id in self.processed_events:
                continue

            self.handle_event(event)

            self.processed_events.add(event_id)

        self.cursor = response["next"]

    def handle_event(self, event):

        event_type = event["type"]
        data = event["data"]

        booking_id = data.get("booking_id")

        print(
            f"EVENT: {event_type} | "
            f"{event['occurred_at']}"
        )

        if event_type == "booking.created":

            if (
                booking_id not in self.cancelled
                and booking_id not in self.departed
            ):

                self.bookings[booking_id] = data

        elif event_type == "booking.cancelled":

            self.cancelled.add(booking_id)

            self.pending_arrivals.discard(
                booking_id
            )

            self.arrival_times.pop(
                booking_id,
                None
            )

            if booking_id in self.bookings:

                self.bookings[booking_id][
                    "status"
                ] = "cancelled"

        elif event_type == "guest.arrived":

            if (
                booking_id not in self.cancelled
                and booking_id not in self.departed
            ):

                self.pending_arrivals.add(
                    booking_id
                )

                self.arrival_times.setdefault(
                    booking_id,
                    event["occurred_at"]
                )

        elif event_type == "guest.checked_out":

            self.departed.add(booking_id)

            self.pending_arrivals.discard(
                booking_id
            )

            self.arrival_times.pop(
                booking_id,
                None
            )

            if booking_id in self.bookings:

                self.bookings[booking_id][
                    "status"
                ] = "checked_out"

        elif event_type == "message.received":

            self.messages[
                data["message_id"]
            ] = data

        elif event_type == "notice":

            self.notices[
                event["event_id"]
            ] = data

            print(
                "IMPORTANT NOTICE:",
                data["text"]
            )

        else:

            print(
                "Unknown event:",
                event_type
            )

    def update_guest_requirements(self):

        for message in self.messages.values():

            booking_id = message.get(
                "booking_id"
            )

            if (
                booking_id in self.cancelled
                or booking_id in self.departed
            ):
                continue

            booking = self.bookings.get(
                booking_id
            )

            if booking is None:
                continue

            text = self.room_manager.normalize(
                message.get("text")
            )

            if not text:
                continue

            candidate = booking.copy()

            candidate["comment"] = text

            accessibility = (
                self.room_manager
                .requires_accessibility(candidate)
            )

            required_rank = (
                self.room_manager
                .required_room_rank(candidate)
            )

            maximum_floor = (
                self.room_manager
                .maximum_floor(candidate)
            )

            current_rank = RoomManager.ROOM_RANK[
                booking["room_type"]
            ]

            relevant = (
                accessibility
                or required_rank > current_rank
                or maximum_floor < 4
            )

            if not relevant:
                continue

            existing_comment = (
                booking.get("comment") or ""
            )

            if text not in existing_comment.lower():

                booking["comment"] = (
                    existing_comment + " " + text
                ).strip()

                print(
                    f"REQUIREMENT UPDATED: "
                    f"{booking_id}"
                )

            if accessibility:

                booking["step_free"] = True

            if required_rank > current_rank:

                for room_type, rank in (
                    RoomManager.ROOM_RANK.items()
                ):

                    if rank == required_rank:

                        booking["room_type"] = (
                            room_type
                        )

                        break

    def refresh_missing_bookings(self):

        missing = [
            booking_id
            for booking_id in self.pending_arrivals
            if booking_id not in self.bookings
        ]

        if not missing:
            return

        latest_bookings = (
            self.api.get_all_bookings()
        )

        for booking in latest_bookings:

            booking_id = booking["booking_id"]

            if (
                booking_id not in self.cancelled
                and booking_id not in self.departed
            ):

                self.bookings.setdefault(
                    booking_id,
                    booking
                )

    def process_arrivals(self):

        if not self.pending_arrivals:
            return

        self.refresh_missing_bookings()

        pending = [
            self.bookings[booking_id]
            for booking_id in self.pending_arrivals
            if booking_id in self.bookings
            and booking_id not in self.cancelled
            and booking_id not in self.departed
        ]

        if not pending:
            return

        rooms = self.api.get_rooms()["rooms"]

        available_options = {}

        for booking in pending:

            booking_id = booking["booking_id"]

            available_options[booking_id] = len(
                self.room_manager.suitable_rooms(
                    booking,
                    rooms
                )
            )

        pending.sort(
            key=lambda booking: (
                self.arrival_times.get(
                    booking["booking_id"],
                    "00:00"
                ),

                available_options[
                    booking["booking_id"]
                ],

                not self.room_manager
                .requires_accessibility(booking),

                self.room_manager
                .maximum_floor(booking),

                -self.room_manager
                .required_room_rank(booking),

                booking["booking_id"]
            )
        )

        for booking in pending:

            booking_id = booking["booking_id"]

            try:

                success = (
                    self.room_manager.allocate(
                        booking
                    )
                )

                if success:

                    self.pending_arrivals.discard(
                        booking_id
                    )

                    self.arrival_times.pop(
                        booking_id,
                        None
                    )

            except requests.RequestException as error:

                if (
                    error.response is not None
                    and error.response.status_code
                    in (401, 403, 410)
                ):
                    raise

                print(
                    "Allocation API error:",
                    error
                )