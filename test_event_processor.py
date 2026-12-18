from event_processor import EventProcessor


def test_cancelled_booking_not_recreated():

    processor = EventProcessor(None)

    processor.handle_event({
        "type": "booking.cancelled",
        "occurred_at": "12:00",
        "data": {
            "booking_id": "B100"
        }
    })

    processor.handle_event({
        "type": "booking.created",
        "occurred_at": "11:45",
        "data": {
            "booking_id": "B100",
            "room_type": "single"
        }
    })

    assert "B100" not in processor.bookings


def test_guest_arrival():

    processor = EventProcessor(None)

    processor.handle_event({
        "type": "guest.arrived",
        "occurred_at": "13:00",
        "data": {
            "booking_id": "B101"
        }
    })

    assert "B101" in processor.pending_arrivals


def test_duplicate_arrival():

    processor = EventProcessor(None)

    event = {
        "type": "guest.arrived",
        "occurred_at": "13:00",
        "data": {
            "booking_id": "B102"
        }
    }

    processor.handle_event(event)
    processor.handle_event(event)

    assert len(processor.pending_arrivals) == 1


def test_checkout_removes_pending_arrival():

    processor = EventProcessor(None)

    processor.pending_arrivals.add("B103")

    processor.handle_event({
        "type": "guest.checked_out",
        "occurred_at": "14:00",
        "data": {
            "booking_id": "B103",
            "room": 101
        }
    })

    assert "B103" not in processor.pending_arrivals