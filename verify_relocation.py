import requests

from api_client import HotelAPI
from room_manager import RoomManager


def main():

    api = HotelAPI()
    manager = RoomManager(api)

    status = api.get_status()

    if status.get("finished"):
        print("Start a fresh practice day.")
        return

    bookings = api.get_all_bookings()
    rooms = api.get_rooms()["rooms"]

    for booking in bookings:

        if booking.get("status") != "in_house":
            continue

        plan = manager.plan_relocation(
            booking, rooms
        )

        if plan is None:
            continue

        print("\nRELOCATION API TEST")
        print("Booking:", plan["booking_id"])
        print("Current room:", plan["from_room"])
        print("Target room:", plan["to_room"])

        confirmation = input(
            "Confirm this is a PRACTICE day "
            "by typing PRACTICE: "
        )

        if confirmation != "PRACTICE":
            print("Test cancelled.")
            return

        try:

            response = api.assign_room(
                plan["booking_id"],
                plan["to_room"]
            )

            print("API response:", response)

        except requests.RequestException as error:

            print("Relocation request failed:", error)

            if error.response is not None:
                print("Status:", error.response.status_code)
                print("Response:", error.response.text)

        # Verify actual occupancy after the request
        updated_rooms = api.get_rooms()["rooms"]

        occupied_rooms = [
            room["room"]
            for room in updated_rooms
            if room["occupied_by"] == plan["booking_id"]
        ]

        print("Current occupied rooms:", occupied_rooms)

        if occupied_rooms == [plan["to_room"]]:

            print(
                "SUCCESS: /assign supports "
                "guest relocation."
            )

        else:

            print(
                "Relocation not confirmed. "
                "Check the API documentation."
            )

        return

    print("No suitable relocation candidate found.")


if __name__ == "__main__":
    main()
    