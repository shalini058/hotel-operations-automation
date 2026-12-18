from guest_support import GuestSupport

support = GuestSupport(None)


def test_safety():
    assert support.classify(
        "Burning smell from power socket"
    ) == "safety"


def test_refund():
    assert support.classify(
        "I want my money back"
    ) == "refund"


def test_maintenance():
    assert support.classify(
        "Air conditioning stopped working"
    ) == "maintenance"


def test_spanish():
    assert support.classify(
        "La ducha no funciona"
    ) == "maintenance"


def test_noise():
    assert support.classify(
        "People next door are shouting"
    ) == "noise"


def test_lost_property():
    assert support.classify(
        "I left my jacket"
    ) == "lost_property"


def test_early_checkin():
    assert support.classify(
        "Can I arrive before check-in?"
    ) == "early_checkin"


def test_late_checkin():
    assert support.classify(
        "My flight is delayed"
    ) == "late_checkin"


def test_refund_escalation():
    reply, escalate = support.generate_reply(
        "I want a refund", "refund"
    )

    assert escalate is True


def test_safety_escalation():
    reply, escalate = support.generate_reply(
        "Burning smell", "safety"
    )

    assert escalate is True