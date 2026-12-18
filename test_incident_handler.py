from incident_handler import IncidentHandler


def test_extract_rooms():

    handler = IncidentHandler(None)

    result = handler.parse_notice(
        "Rooms 102 and 402 must be empty "
        "and clean at 17:03 for one hour."
    )

    assert set(result["rooms"]) == {102, 402}


def test_extract_deadline():

    handler = IncidentHandler(None)

    result = handler.parse_notice(
        "Room 203 must be empty at 17:00 "
        "for one hour."
    )

    assert result["deadline"] == 1020


def test_release_time():

    handler = IncidentHandler(None)

    result = handler.parse_notice(
        "Room 301 must be empty at 15:00 "
        "for two hours."
    )

    assert result["release_time"] == 1020


def test_blocked_room():

    handler = IncidentHandler(None)

    handler.register("E100", {
        "text": "Room 102 must be empty "
                "and clean at 17:00 for one hour."
    })

    assert handler.is_blocked(102, "16:00")


def test_room_released():

    handler = IncidentHandler(None)

    handler.register("E101", {
        "text": "Room 102 must be empty "
                "and clean at 17:00 for one hour."
    })

    assert not handler.is_blocked(102, "18:01")