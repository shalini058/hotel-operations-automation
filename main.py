import time
import requests

from api_client import HotelAPI
from event_processor import EventProcessor
from housekeeping import Housekeeping
from guest_support import GuestSupport
from maintenance import Maintenance
from incident_handler import IncidentHandler


def main():

    api = HotelAPI()

    processor = EventProcessor(api)
    housekeeping = Housekeeping(api)
    support = GuestSupport(api)
    maintenance = Maintenance(api)
    incidents = IncidentHandler(api)

    relocation_plans = []

    print("=" * 50)
    print("HOTEL AUTOMATION ENGINE STARTED")
    print("=" * 50)

    # Initialize booking data
    while True:

        try:

            processor.initialize()
            break

        except requests.RequestException as error:

            response = getattr(error, "response", None)

            status_code = (
                response.status_code
                if response is not None
                else None
            )

            if status_code == 410:
                print("Hotel day has ended.")
                print("Start a fresh practice day.")
                return

            if status_code == 409:
                print("No active hotel day.")
                return

            if status_code in (400, 401, 403, 404):
                print("API configuration error:", error)
                return

            print("Initialization failed:", error)
            print("Retrying initialization in 2 seconds...")

            time.sleep(2)

        except KeyboardInterrupt:

            print("\nInitialization stopped manually.")
            return

    # Main automation loop
    while True:

        try:

            status = api.get_status()

            if status.get("finished"):

                print("Hotel day completed.")
                break

            hotel_time = status["hotel_time"]

            print(f"\nHotel time: {hotel_time}")

            # Fetch and process new events
            processor.process_events()

            # Update guest requirements
            processor.update_guest_requirements()

            # Register unexpected incidents
            for event_id, notice in processor.notices.items():

                incidents.register(
                    event_id,
                    notice
                )

            # Identify restricted rooms
            blocked_rooms = incidents.get_blocked_rooms(
                hotel_time
            )

            # Prevent allocation of restricted rooms
            processor.room_manager.blocked_rooms = (
                blocked_rooms
            )

            # Prioritize inspection room cleaning
            housekeeping.priority_rooms = blocked_rooms

            # Process unreplied guest messages
            messages = [
                message
                for message in processor.messages.values()
                if message["message_id"] not in support.replied
            ]

            # Prioritize safety-related messages
            messages.sort(
                key=lambda message:
                support.classify(message["text"]) != "safety"
            )

            for message in messages:

                try:

                    support.process(message)

                except requests.RequestException as error:

                    if (
                        error.response is not None
                        and error.response.status_code == 410
                    ):
                        raise

                    print("Guest support error:", error)

            # Plan relocation of inspection room guests
            if blocked_rooms:

                relocation_plans = (
                    incidents.process_relocations(
                        processor.bookings,
                        processor.room_manager,
                        hotel_time
                    )
                )

                if relocation_plans:

                    print(
                        "Pending relocation plans:",
                        len(relocation_plans)
                    )

            else:

                relocation_plans = []

            # Process maintenance requests
            maintenance.process(
                support.maintenance_requests
            )

            # Dispatch available cleaners
            housekeeping.process()

            # Allocate rooms to arriving guests
            processor.process_arrivals()

            # Wait before polling again
            time.sleep(0.5)

        except requests.RequestException as error:

            if error.response is not None:

                status_code = error.response.status_code

                if status_code == 410:

                    print("Hotel day completed.")
                    break

                if status_code in (401, 403):

                    print("API authorization failed.")
                    break

                if status_code == 409:

                    print("No active hotel day.")
                    break

            print("API connection error:", error)

            time.sleep(2)

        except KeyboardInterrupt:

            print("\nAutomation stopped manually.")
            break

    # Final execution summary
    print("\n" + "=" * 50)
    print("AUTOMATION SUMMARY")
    print("=" * 50)

    print(
        "Events processed:",
        len(processor.processed_events)
    )

    print(
        "Messages replied:",
        len(support.replied)
    )

    print(
        "Repairs dispatched:",
        len(maintenance.completed)
    )

    print(
        "Pending arrivals:",
        len(processor.pending_arrivals)
    )

    print(
        "Incidents registered:",
        len(incidents.incidents)
    )

    print(
        "Last observed relocation plans:",
        len(relocation_plans)
    )

    print("=" * 50)


if __name__ == "__main__":
    main()