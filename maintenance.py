class Maintenance:

    REPAIR_DURATION = 45

    def __init__(self, api):

        self.api = api
        self.completed = set()
        self.busy_until = 0

    @staticmethod
    def to_minutes(hotel_time):

        hours, minutes = map(
            int, hotel_time.split(":")
        )

        return hours * 60 + minutes

    def process(self, requests):

        if not requests:
            return

        response = self.api.get_rooms()

        rooms = response["rooms"]

        hotel_time = response["hotel_time"]

        current_time = self.to_minutes(hotel_time)

        if current_time < self.busy_until:
            return

        pending = [
            (message_id, request)
            for message_id, request in requests.items()
            if message_id not in self.completed
        ]

        # Safety requests receive higher priority
        pending.sort(
            key=lambda item: not item[1]["urgent"]
        )

        for message_id, request in pending:

            booking_id = request["booking_id"]

            room = next(
                (
                    room for room in rooms
                    if room["occupied_by"] == booking_id
                ),
                None
            )

            if room is None:
                continue

            try:

                self.api.repair_room(room["room"])

                self.busy_until = (
                    current_time + self.REPAIR_DURATION
                )

                self.completed.add(message_id)

                print(
                    f"[{hotel_time}] Technician "
                    f"dispatched to room {room['room']}"
                )

                return

            except Exception as error:

                print("Maintenance error:", error)

                return