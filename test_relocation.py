from unittest.mock import Mock
from room_manager import RoomManager


def create_room(number, room_type, occupied=None, clean=True):
    return {
        "room": number,
        "floor": number // 100,
        "type": room_type,
        "occupied_by": occupied,
        "clean": clean,
        "cleaner_inside": False
    }


def create_booking():
    return {
        "booking_id": "B100",
        "room_type": "double",
        "step_free": False,
        "comment": ""
    }


def test_successful_relocation():

    manager = RoomManager(Mock())

    rooms = [
        create_room(102, "double", "B100"),
        create_room(202, "double")
    ]

    plan = manager.plan_relocation(create_booking(), rooms)

    assert plan["from_room"] == 102
    assert plan["to_room"] == 202


def test_relocation_avoids_blocked_room():

    manager = RoomManager(Mock())
    manager.blocked_rooms = {102, 202}

    rooms = [
        create_room(102, "double", "B100"),
        create_room(202, "double"),
        create_room(302, "double")
    ]

    plan = manager.plan_relocation(create_booking(), rooms)

    assert plan["to_room"] == 302


def test_relocation_no_downgrade():

    manager = RoomManager(Mock())

    rooms = [
        create_room(102, "double", "B100"),
        create_room(201, "single")
    ]

    assert manager.plan_relocation(
        create_booking(), rooms
    ) is None


def test_relocation_avoids_dirty_room():

    manager = RoomManager(Mock())

    rooms = [
        create_room(102, "double", "B100"),
        create_room(202, "double", clean=False)
    ]

    assert manager.plan_relocation(
        create_booking(), rooms
    ) is None


def test_accessible_relocation():

    manager = RoomManager(Mock())

    booking = create_booking()
    booking["step_free"] = True

    rooms = [
        create_room(102, "double", "B100"),
        create_room(104, "double"),
        create_room(202, "double")
    ]

    plan = manager.plan_relocation(booking, rooms)

    assert plan["to_room"] == 104


def test_preserve_upgraded_room():

    manager = RoomManager(Mock())

    rooms = [
        create_room(105, "family", "B100"),
        create_room(202, "double"),
        create_room(305, "family")
    ]

    plan = manager.plan_relocation(create_booking(), rooms)

    assert plan["to_room"] == 305