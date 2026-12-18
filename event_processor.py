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

        self.messages = {}
        self.notices = {}

        self.arrival_times = {}

    def initialize(self):

        bookings = self.api.get_all_bookings()

        self.bookings = {
            booking["booking_id"]: booking
            for booking in bookings
        }

        print(f"Loaded {len(self.bookings)} bookings")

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
            f"[{event['occurred_at']}] "
            f"{event_type}"
        )

        if event_type == "booking.created":

            if booking_id not in self.cancelled:
                if booking_id not in self.departed:
                    self.bookings[booking_id] = data

        elif event_type == "booking.cancelled":

            self.cancelled.add(booking_id)

            self.pending_arrivals.discard(booking_id)

            self.arrival_times.pop(booking_id, None)

            if booking_id in self.bookings:
                self.bookings[booking_id]["status"] = (
                    "cancelled"
                )

        elif event_type == "guest.arrived":

            if booking_id not in self.cancelled:
                if booking_id not in self.departed:

                    self.pending_arrivals.add(booking_id)

                    self.arrival_times.setdefault(
                        booking_id,
                        event["occurred_at"]
                    )

        elif event_type == "guest.checked_out":

            self.departed.add(booking_id)

            self.pending_arrivals.discard(booking_id)

            self.arrival_times.pop(booking_id, None)

            if booking_id in self.bookings:
                self.bookings[booking_id]["status"] = (
                    "checked_out"
                )

        elif event_type == "message.received":

            self.messages[data["message_id"]] = data

        elif event_type == "notice":

            self.notices[event["event_id"]] = data

            print("IMPORTANT NOTICE:", data["text"])

        else:

            print("Unknown event:", event_type)

    def update_guest_requirements(self):

        for message in self.messages.values():

            booking_id = message.get("booking_id")

            if booking_id in self.cancelled:
                continue

            if booking_id in self.departed:
                continue

            booking = self.bookings.get(booking_id)

            if booking is None:
                continue

            text = message.get("text", "").lower()

            accessibility = any(
                word in text
                for word in RoomManager.ACCESSIBILITY_KEYWORDS
            )

            bigger_room = any(
                word in text
                for word in RoomManager.BIGGER_ROOM_KEYWORDS
            )

            if not accessibility and not bigger_room:
                continue

            comment = booking.get("comment") or ""

            if text not in comment.lower():

                booking["comment"] = (
                    comment + " " + text
                ).strip()

                print(
                    f"Updated guest requirements: "
                    f"{booking_id}"
                )

            if accessibility:

                booking["step_free"] = True

            if bigger_room:

                if booking["room_type"] == "single":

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
        # followed by accessibility and room size

        pending.sort(
            key=lambda booking: (

                self.arrival_times.get(
                    booking["booking_id"],
                    "00:00"
                ),

                not self.room_manager.requires_accessibility(
                    booking
                ),

                -self.room_manager.required_room_rank(
                    booking
                )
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

                print("Allocation error:", error)