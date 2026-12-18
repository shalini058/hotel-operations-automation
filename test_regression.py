from unittest.mock import Mock

import pytest

from room_manager import RoomManager
from incident_handler import IncidentHandler
from guest_support import GuestSupport
from maintenance import Maintenance
from event_processor import EventProcessor


@pytest.mark.parametrize("comment", [
    "I am on crutches after knee surgery.",
    "I cannot use stairs.",
    "I need a room without stairs.",
    "I use a walking frame.",
    "I can't manage a single step."
])
def test_accessibility_variations(comment):

    manager = RoomManager(None)

    booking = {
        "room_type": "single",
        "step_free": False,
        "comment": comment
    }

    assert manager.requires_accessibility(booking)
    assert manager.maximum_floor(booking) == 1


@pytest.mark.parametrize("comment", [
    "One of the two lowest levels.",
    "One of the two bottom floors.",
    "Nothing above the second floor.",
    "No higher than the second level.",
    "I suffer from vertigo."
])
def test_indirect_floor_restrictions(comment):

    manager = RoomManager(None)

    booking = {
        "room_type": "single",
        "step_free": False,
        "comment": comment
    }

    assert manager.maximum_floor(booking) == 2


@pytest.mark.parametrize("comment", [
    "Booked for one but my partner got the days off.",
    "My partner will join me.",
    "There will be two of us.",
    "I have an additional guest.",
    "We need a double bed."
])
def test_additional_guest_variations(comment):

    manager = RoomManager(None)

    booking = {
        "room_type": "single",
        "step_free": False,
        "comment": comment
    }

    assert manager.required_room_rank(booking) == 2


@pytest.mark.parametrize(
    "notice,deadline,release",
    [
        (
            "Rooms 102 and 402 must be empty and clean "
            "at 17:03 for one hour.",
            1023,
            1083
        ),
        (
            "The inspector requires rooms 102 and 402 "
            "to be vacant and spotless by 5:15 PM "
            "for ninety minutes.",
            1035,
            1125
        ),
        (
            "Rooms 102 and 402 must remain vacant "
            "from 16:00 until 17:30.",
            960,
            1050
        ),
        (
            "The safety inspector needs rooms 102 "
            "and 402 empty by 4 PM for half an hour.",
            960,
            990
        ),
        (
            "Rooms 102 and 402 must be vacant "
            "by 15:00 for 1.5 hours.",
            900,
            990
        )
    ]
)
def test_inspection_notice_variations(
    notice,
    deadline,
    release
):

    handler = IncidentHandler(None)

    result = handler.parse_notice(notice)

    assert result is not None
    assert result["rooms"] == [102, 402]
    assert result["deadline"] == deadline
    assert result["release_time"] == release


@pytest.mark.parametrize(
    "message,expected",
    [
        (
            "The thermostat is broken.",
            "maintenance"
        ),
        (
            "There is no hot water.",
            "maintenance"
        ),
        (
            "The shower has low water pressure.",
            "maintenance"
        ),
        (
            "Hola, la ducha no funciona.",
            "maintenance"
        ),
        (
            "There are sparks coming from the socket.",
            "safety"
        ),
        (
            "I have been charged twice.",
            "refund"
        ),
        (
            "I am on crutches after knee surgery.",
            "accessibility"
        ),
        (
            "Booked for one but my partner got the days off.",
            "upgrade"
        ),
        (
            "The room next door is noisy.",
            "noise"
        ),
        (
            "I forgot my jacket.",
            "lost_property"
        )
    ]
)
def test_message_classification_variations(
    message,
    expected
):

    support = GuestSupport(None)

    assert support.classify(message) == expected


def test_maintenance_response_timestamp():

    api = Mock()

    api.get_rooms.return_value = {
        "hotel_time": "10:00",
        "rooms": [
            {
                "room": 101,
                "occupied_by": "B100"
            }
        ]
    }

    api.repair_room.return_value = {
        "ok": True,
        "hotel_time": "10:02"
    }

    maintenance = Maintenance(api)

    maintenance.process({
        "M100": {
            "booking_id": "B100",
            "urgent": True
        }
    })

    api.repair_room.assert_called_once_with(101)

    assert "M100" in maintenance.completed
    assert maintenance.busy_until == 647


def test_duplicate_maintenance_prevention():

    api = Mock()

    api.get_rooms.return_value = {
        "hotel_time": "10:00",
        "rooms": [
            {
                "room": 101,
                "occupied_by": "B100"
            }
        ]
    }

    api.repair_room.return_value = {
        "ok": True,
        "hotel_time": "10:00"
    }

    maintenance = Maintenance(api)

    requests = {
        "M100": {
            "booking_id": "B100",
            "urgent": False
        }
    }

    maintenance.process(requests)
    maintenance.process(requests)

    api.repair_room.assert_called_once_with(101)


def test_guest_requirement_integration():

    processor = EventProcessor(Mock())

    processor.bookings["B100"] = {
        "booking_id": "B100",
        "room_type": "single",
        "step_free": False,
        "comment": ""
    }

    processor.messages["M100"] = {
        "message_id": "M100",
        "booking_id": "B100",
        "text": "I am on crutches after knee surgery."
    }

    processor.update_guest_requirements()

    assert processor.bookings["B100"]["step_free"]


def test_inspection_room_blocking():

    handler = IncidentHandler(None)

    handler.register(
        "E100",
        {
            "text": (
                "The inspector requires rooms "
                "102 and 402 vacant and spotless "
                "by 17:00 for one hour."
            )
        }
    )

    assert handler.get_blocked_rooms(
        "16:30"
    ) == {102, 402}

    assert handler.get_blocked_rooms(
        "18:00"
    ) == set()