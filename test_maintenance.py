from maintenance import Maintenance
from unittest.mock import Mock


def create_api():

    api = Mock()

    api.get_rooms.return_value = {
        "hotel_time": "10:00",
        "rooms": [
            {
                "room": 101,
                "occupied_by": "B100"
            },
            {
                "room": 102,
                "occupied_by": "B101"
            }
        ]
    }

    return api


def test_time_conversion():

    assert Maintenance.to_minutes("10:30") == 630


def test_maintenance_dispatch():

    api = create_api()

    maintenance = Maintenance(api)

    maintenance.process({
        "M100": {
            "booking_id": "B100",
            "urgent": False
        }
    })

    api.repair_room.assert_called_once_with(101)


def test_safety_priority():

    api = create_api()

    maintenance = Maintenance(api)

    maintenance.process({
        "M100": {
            "booking_id": "B100",
            "urgent": False
        },
        "M101": {
            "booking_id": "B101",
            "urgent": True
        }
    })

    api.repair_room.assert_called_once_with(102)


def test_busy_technician():

    api = create_api()

    maintenance = Maintenance(api)

    maintenance.busy_until = 645

    maintenance.process({
        "M100": {
            "booking_id": "B100",
            "urgent": False
        }
    })

    api.repair_room.assert_not_called()


def test_duplicate_repair():

    api = create_api()

    maintenance = Maintenance(api)

    maintenance.completed.add("M100")

    maintenance.process({
        "M100": {
            "booking_id": "B100",
            "urgent": False
        }
    })

    api.repair_room.assert_not_called()