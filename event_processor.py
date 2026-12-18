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
            f"Initialized {len(self.bookings)} bookings"
        )

    def process_events(self):

        response = self.api.get_events(
            after=self.cursor
        )

        events = response["events"]

        # Process events in chronological order
        events.sort(
            key=lambda event: (
                event["occurred_at"],
                event["seq"]
            )
        )

        for event in events:

            event_id = event["event_id"]

            # Prevent duplicate event processing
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
            f"[{event['occurred_at']}] "
            f"Processing {event_type}"
        )

        # New booking
        if event_type == "booking.created":

            if (
                booking_id not in self.cancelled
                and booking_id not in self.departed
            ):
                self.bookings[booking_id] = data

        # Booking cancellation
        elif event_type == "booking.cancelled":

            self.cancelled.add(booking_id)

            self.pending_arrivals.discard(
                booking_id
            )

            self.arrival_times.pop(
                booking_id, None
            )

            if booking_id in self.bookings:

                self.bookings[booking_id]["status"] = (
                    "cancelled"
                )

        # Guest arrival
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

        # Guest checkout
        elif event_type == "guest.checked_out":

            self.departed.add(booking_id)

            self.pending_arrivals.discard(
                booking_id
            )

            self.arrival_times.pop(
                booking_id, None
            )

            if booking_id in self.bookings:

                self.bookings[booking_id]["status"] = (
                    "checked_out"
                )

        # Guest message
        elif event_type == "message.received":

            self.messages[data["message_id"]] = data

        # Unexpected hotel incident
        elif event_type == "notice":

            self.notices[event["event_id"]] = data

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

            booking_id = message.get("booking_id")

            # Ignore cancelled and departed guests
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

            text = (
                message.get("text") or ""
            ).lower()

            # Detect accessibility requirements
            accessibility = any(
                word in text
                for word in
                RoomManager.ACCESSIBILITY_KEYWORDS
            )

            # Detect bigger room requirements
            bigger_room = any(
                word in text
                for word in
                RoomManager.BIGGER_ROOM_KEYWORDS
            )

            # Detect maximum floor restrictions
            maximum_floor = (
                self.room_manager.maximum_floor(
                    {"comment": text}
                )
            )

            floor_restriction = maximum_floor < 4

            # Ignore unrelated guest messages
            if not (
                accessibility
                or bigger_room
                or floor_restriction
            ):
                continue

            comment = booking.get("comment") or ""

            # Prevent duplicate booking comments
            if text not in comment.lower():

                booking["comment"] = (
                    comment + " " + text
                ).strip()

                print(
                    f"Updated guest requirements "
                    f"for {booking_id}"
                )

                if floor_restriction:

                    print(
                        f"Maximum permitted floor: "
                        f"{maximum_floor}"
                    )

            # Update accessibility flag
            if accessibility:

                booking["step_free"] = True

            # Upgrade single-room requirement
            if (
                bigger_room
                and booking["room_type"] == "single"
            ):

                booking["room_type"] = "double"

    def process_arrivals(self):

        pending = [
            self.bookings[booking_id]

            for booking_id in self.pending_arrivals

            if booking_id in self.bookings

            and booking_id not in self.cancelled

            and booking_id not in self.departed
        ]

        # Prioritize guests waiting longest,
        # followed by more restrictive room requirements
        pending.sort(
            key=lambda booking: (

                self.arrival_times.get(
                    booking["booking_id"],
                    "00:00"
                ),

                not self.room_manager.requires_accessibility(
                    booking
                ),

                self.room_manager.maximum_floor(
                    booking
                ),

                -self.room_manager.required_room_rank(
                    booking
                ),

                booking["booking_id"]
            )
        )

        for booking in pending:

            try:

                success = self.room_manager.allocate(
                    booking
                )

                if success:

                    self.pending_arrivals.discard(
                        booking["booking_id"]
                    )

                    self.arrival_times.pop(
                        booking["booking_id"],
                        None
                    )

            except Exception as error:

                print(
                    f"Allocation error for "
                    f"{booking['booking_id']}: "
                    f"{error}"
                )