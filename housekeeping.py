import requests


class Housekeeping:

    MAX_CLEANERS = 2

    def __init__(self, api):
        self.api = api
        self.dirty_since = {}
        self.priority_rooms = set()

    def process(self):

        data = self.api.get_rooms()
        rooms = data["rooms"]
        hotel_time = data["hotel_time"]

        # Count cleaners currently working
        busy_cleaners = sum(
            1 for room in rooms
            if room["cleaner_inside"]
        )

        available_cleaners = max(
            0, self.MAX_CLEANERS - busy_cleaners
        )

        # Track when dirty rooms were first observed
        for room in rooms:

            number = room["room"]

            if not room["clean"]:
                self.dirty_since.setdefault(
                    number, hotel_time
                )
            else:
                self.dirty_since.pop(number, None)

        if available_cleaners == 0:
            return

        # Identify vacant rooms requiring cleaning
        dirty_rooms = [
            room for room in rooms
            if not room["clean"]
            and room["occupied_by"] is None
            and not room["cleaner_inside"]
        ]

        # Prioritize inspection rooms,
        # followed by rooms waiting longest
        dirty_rooms.sort(
            key=lambda room: (
                room["room"] not in self.priority_rooms,
                self.dirty_since[room["room"]],
                room["floor"] != 1,
                room["room"]
            )
        )

        for room in dirty_rooms[:available_cleaners]:

            try:

                self.api.clean_room(room["room"])

                priority = (
                    "PRIORITY CLEANING"
                    if room["room"] in self.priority_rooms
                    else "REGULAR CLEANING"
                )

                print(
                    f"[{hotel_time}] {priority}: "
                    f"Cleaner dispatched to room "
                    f"{room['room']}"
                )

            except requests.RequestException as error:

                if (
                    error.response is not None
                    and error.response.status_code == 410
                ):
                    raise

                print(
                    f"Cleaning request failed for "
                    f"room {room['room']}: {error}"
                )

                break