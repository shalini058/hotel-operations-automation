from room_manager import RoomManager


def make_room(number, floor, room_type, clean=True,
              occupied=None):
    return {
        "room": number,
        "floor": floor,
        "type": room_type,
        "occupied_by": occupied,
        "clean": clean,
        "cleaner_inside": False
    }


def test_accessible_room():
    manager = RoomManager(None)

    booking = {
        "room_type": "single",
        "step_free": True
    }

    rooms = [
        make_room(301, 3, "single"),
        make_room(101, 1, "single")
    ]

    assert manager.find_best_room(booking, rooms)["room"] == 101


def test_dirty_room():
    manager = RoomManager(None)

    booking = {"room_type": "double"}

    rooms = [
        make_room(103, 1, "double", clean=False)
    ]

    assert manager.find_best_room(booking, rooms) is None


def test_no_downgrade():
    manager = RoomManager(None)

    booking = {"room_type": "family"}

    rooms = [
        make_room(101, 1, "single")
    ]

    assert manager.find_best_room(booking, rooms) is None


def test_upgrade_allowed():
    manager = RoomManager(None)

    booking = {"room_type": "single"}

    rooms = [
        make_room(403, 4, "double")
    ]

    assert manager.find_best_room(booking, rooms)["room"] == 403


def test_occupied_room():
    manager = RoomManager(None)

    booking = {"room_type": "single"}

    rooms = [
        make_room(101, 1, "single", occupied="B123")
    ]

    assert manager.find_best_room(booking, rooms) is None