from unittest.mock import Mock

from event_processor import EventProcessor


def create_processor():

    processor = EventProcessor(Mock())

    processor.bookings["B100"] = {
        "booking_id": "B100",
        "room_type": "single",
        "step_free": False,
        "comment": ""
    }

    return processor


def test_wheelchair_request():

    processor = create_processor()

    processor.messages["M1"] = {
        "message_id": "M1",
        "booking_id": "B100",
        "text": "My father uses a wheelchair."
    }

    processor.update_guest_requirements()

    assert processor.bookings["B100"]["step_free"] is True


def test_bigger_bed_request():

    processor = create_processor()

    processor.messages["M2"] = {
        "message_id": "M2",
        "booking_id": "B100",
        "text": "My sister is joining me now, so we need a bigger bed."
    }

    processor.update_guest_requirements()

    assert processor.bookings["B100"]["room_type"] == "double"


def test_duplicate_message():

    processor = create_processor()

    processor.messages["M1"] = {
        "message_id": "M1",
        "booking_id": "B100",
        "text": "My father uses a wheelchair."
    }

    processor.update_guest_requirements()

    original = processor.bookings["B100"]["comment"]

    processor.update_guest_requirements()

    assert processor.bookings["B100"]["comment"] == original


def test_cancelled_booking():

    processor = create_processor()

    processor.cancelled.add("B100")

    processor.messages["M1"] = {
        "message_id": "M1",
        "booking_id": "B100",
        "text": "I use a wheelchair."
    }

    processor.update_guest_requirements()

    assert processor.bookings["B100"]["step_free"] is False


def test_unknown_booking():

    processor = create_processor()

    processor.messages["M1"] = {
        "message_id": "M1",
        "booking_id": "UNKNOWN",
        "text": "I need a bigger bed."
    }

    processor.update_guest_requirements()

    assert len(processor.bookings) == 1