import os
import time
import requests
from dotenv import load_dotenv

load_dotenv(override=True)


class HotelAPI:

    def __init__(self):
        self.base_url = os.getenv("HOTEL_API_URL")
        self.api_key = os.getenv("HOTEL_API_KEY")

        if not self.base_url or not self.api_key:
            raise ValueError("API URL or API key is missing")

        self.base_url = self.base_url.rstrip("/")

        self.session = requests.Session()

        self.session.headers.update({
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        })

        self.last_request = 0

    def request(self, method, endpoint, data=None):

        max_attempts = 5 if method.upper() == "GET" else 1

        for attempt in range(max_attempts):

            elapsed = time.monotonic() - self.last_request

            if elapsed < 0.25:
                time.sleep(0.25 - elapsed)

            self.last_request = time.monotonic()

            try:

                response = self.session.request(
                    method=method,
                    url=f"{self.base_url}{endpoint}",
                    json=data,
                    timeout=10
                )

                if response.status_code in [
                    429, 500, 502, 503, 504
                ]:

                    if attempt < max_attempts - 1:

                        delay = min(2 ** attempt, 8)

                        print(
                            f"API unavailable "
                            f"({response.status_code}). "
                            f"Retrying in {delay}s..."
                        )

                        time.sleep(delay)
                        continue

                if not response.ok:
                    print("API error:", response.text)

                response.raise_for_status()

                if not response.content:
                    return {}

                return response.json()

            except (
                requests.ConnectionError,
                requests.Timeout
            ):

                if attempt == max_attempts - 1:
                    raise

                delay = min(2 ** attempt, 8)

                print(
                    f"Connection failed. "
                    f"Retrying in {delay}s..."
                )

                time.sleep(delay)

    def get_status(self):
        return self.request("GET", "/status")

    def get_rooms(self):
        return self.request("GET", "/rooms")

    def get_bookings(self, page=1):
        return self.request(
            "GET", f"/bookings?page={page}"
        )

    def get_all_bookings(self):

        first_page = self.get_bookings(1)

        bookings = first_page["bookings"].copy()
        total_pages = first_page.get("pages", 1)

        for page in range(2, total_pages + 1):

            response = self.get_bookings(page)

            if response.get("page") != page:
                raise ValueError("Booking pagination failed")

            bookings.extend(response["bookings"])

        return bookings

    def get_events(self, after=0):
        return self.request(
            "GET", f"/events?after={after}"
        )

    def assign_room(self, booking_id, room):
        return self.request("POST", "/assign", {
            "booking_id": booking_id,
            "room": room
        })

    def clean_room(self, room):
        return self.request("POST", "/clean", {
            "room": room
        })

    def repair_room(self, room):
        return self.request("POST", "/repair", {
            "room": room
        })

    def reply(self, message_id, text, topics, escalate=False):
        return self.request("POST", "/reply", {
            "message_id": message_id,
            "text": text,
            "topics": topics,
            "escalate": escalate
        })