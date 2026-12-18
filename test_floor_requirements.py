from unittest.mock import Mock

from room_manager import RoomManager
from event_processor import EventProcessor


def create_booking(comment=""):
    return {
        "booking_id": "B100",
        "room_type": "double",
        "step_free": False,
        "comment": comment
    }


def create_room(number):
    return {
        "room": number,
        "floor": number // 100,
        "type": "double",
        "occupied_by": None,
        "clean": True,
        "cleaner_inside": False
    }


def test_second_floor_restriction():

    manager = RoomManager(Mock())

    booking = create_booking(
        "Nothing above the second floor please."
    )

    assert manager.maximum_floor(booking) == 2


def test_numeric_floor_restriction():

    manager = RoomManager(Mock())

    booking = create_booking(
        "No higher than the 2nd floor."
    )

    assert manager.maximum_floor(booking) == 2


def test_fear_of_heights():

    manager = RoomManager(Mock())

    booking = create_booking(
        "I am scared of heights."
    )

    assert manager.maximum_floor(booking) == 2


def test_no_floor_restriction():

    manager = RoomManager(Mock())

    assert manager.maximum_floor(
        create_booking()
    ) == 4


def test_reject_higher_floors():

    manager = RoomManager(Mock())

    booking = create_booking(
        "Nothing above the second floor."
    )

    rooms = [
        create_room(102),
        create_room(202),
        create_room(304),
        create_room(404)
    ]

    candidates = manager.suitable_rooms(
        booking, rooms
    )

    assert {
        room["room"] for room in candidates
    } == {102, 202}


def test_no_suitable_lower_floor():

    manager = RoomManager(Mock())

    booking = create_booking(
        "Nothing above the second floor."
    )

    rooms = [
        create_room(304),
        create_room(404)
    ]

    assert manager.find_best_room(
        booking, rooms
    ) is None


def test_floor_requirement_from_message():

    processor = EventProcessor(Mock())

    processor.bookings["B100"] = create_booking()

    processor.messages["M100"] = {
        "message_id": "M100",
        "booking_id": "B100",
        "text": (
            "I am scared of heights, "
            "nothing above the second floor please."
        )
    }

    processor.update_guest_requirements()

    booking = processor.bookings["B100"]

    assert processor.room_manager.maximum_floor(
        booking
    ) == 2