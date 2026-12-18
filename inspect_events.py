import json
from api_client import HotelAPI

api = HotelAPI()

try:
    response = api.get_events(after=0)

    events = response["events"]

    print("Total events:", len(events))
    print("Hotel time:", response["hotel_time"])

    event_types = {}

    for event in events:
        event_type = event["type"]

        if event_type not in event_types:
            event_types[event_type] = event

    print("\nUNIQUE EVENT TYPES:")

    for event_type, event in event_types.items():

        print("\nEvent:", event_type)

        print(json.dumps(event["data"], indent=2))

    print("\nNext cursor:", response["next"])

except Exception as error:
    print("Error:", error)