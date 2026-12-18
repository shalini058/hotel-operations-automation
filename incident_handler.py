import re


class IncidentHandler:

    def __init__(self, api):

        self.api = api
        self.incidents = {}
        self.blocked_rooms = {}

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

        if "one hour" in text.lower():
            duration = 60

        elif "two hours" in text.lower():
            duration = 120

        else:
            match = re.search(
                r"(\d+)\s*(hour|minute)",
                text.lower()
            )

            if match:
                duration = int(match.group(1))

                if match.group(2) == "hour":
                    duration *= 60

        if duration is None:
            return None

        return {
            "rooms": list(set(rooms)),
            "deadline": deadline_minutes,
            "release_time": deadline_minutes + duration
        }

    def register(self, event_id, notice):

        if event_id in self.incidents:
            return

        text = notice["text"]

        if not all(word in text.lower() for word in [
            "empty", "clean"
        ]):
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