import re


class GuestSupport:

    SAFETY_KEYWORDS = [
        "burning", "burnt smell", "smoke",
        "fire", "electric shock", "sparks",
        "power socket", "gas leak",
        "smell of gas", "electrical hazard",
        "smells like burning", "exposed wire",
        "sparking", "dangerous"
    ]

    REFUND_KEYWORDS = [
        "refund", "money back",
        "compensation", "reimbursement",
        "reembolso", "charged twice",
        "overcharged"
    ]

    MAINTENANCE_KEYWORDS = [
        "air conditioning", "air conditioner",
        "aircon", "a/c", "ac unit",
        "shower", "broken", "not working",
        "stopped working", "doesn't work",
        "won't turn on", "not cooling",
        "too hot", "no hot water",
        "water pressure", "leaking",
        "blocked drain", "clogged",
        "toilet won't flush", "no electricity",
        "light won't turn on",
        "thermostat", "dripping",
        "ducha", "no funciona",
        "arreglar", "agua caliente"
    ]

    ACCESSIBILITY_KEYWORDS = [
        "wheelchair", "crutches",
        "knee surgery", "hip surgery",
        "stairs", "single step",
        "step-free", "mobility",
        "lowest levels", "lowest floors",
        "vertigo", "fear of heights"
    ]

    UPGRADE_KEYWORDS = [
        "partner got the days off",
        "booked for one but",
        "partner is joining",
        "two of us", "extra guest",
        "double bed", "bigger room",
        "additional guest"
    ]

    NOISE_KEYWORDS = [
        "noise", "shouting", "loud",
        "noisy", "can't sleep",
        "music", "disturbance"
    ]

    LOST_PROPERTY_KEYWORDS = [
        "lost", "left my", "missing item",
        "forgot my", "handed it in",
        "left behind"
    ]

    EARLY_CHECKIN_KEYWORDS = [
        "early check-in", "early check in",
        "before check-in", "earlier check-in",
        "arrive early", "arriving early"
    ]

    LATE_CHECKIN_KEYWORDS = [
        "flight is delayed", "late arrival",
        "arriving late", "late check-in",
        "late check in", "after midnight",
        "flight delayed"
    ]

    def __init__(self, api):

        self.api = api
        self.replied = set()
        self.maintenance_requests = {}

    @staticmethod
    def normalize(message):

        return (
            (message or "")
            .lower()
            .replace("’", "'")
            .replace("–", "-")
            .strip()
        )

    @staticmethod
    def contains_any(text, keywords):

        return any(
            keyword in text
            for keyword in keywords
        )

    def classify(self, message):

        text = self.normalize(message)

        categories = [
            ("safety", self.SAFETY_KEYWORDS),
            ("refund", self.REFUND_KEYWORDS),
            ("maintenance", self.MAINTENANCE_KEYWORDS),
            ("accessibility", self.ACCESSIBILITY_KEYWORDS),
            ("upgrade", self.UPGRADE_KEYWORDS),
            ("noise", self.NOISE_KEYWORDS),
            ("lost_property", self.LOST_PROPERTY_KEYWORDS),
            ("early_checkin", self.EARLY_CHECKIN_KEYWORDS),
            ("late_checkin", self.LATE_CHECKIN_KEYWORDS)
        ]

        for topic, keywords in categories:

            if self.contains_any(text, keywords):
                return topic

        return "general"

    def is_spanish(self, message):

        text = self.normalize(message)

        return self.contains_any(
            text,
            [
                "hola", "gracias", "ducha",
                "no funciona", "por favor",
                "agua caliente", "arreglar"
            ]
        )

    def generate_reply(self, message, topic):

        if topic == "safety":

            return (
                "We are sorry about this urgent safety "
                "concern. Please stop using the affected "
                "equipment and move away from the hazard. "
                "If there is immediate danger, leave the "
                "area and contact emergency services. "
                "This requires urgent staff attention.",
                True
            )

        if topic == "refund":

            return (
                "We sincerely apologize for the "
                "inconvenience. Your request requires "
                "management review. We cannot confirm "
                "a refund or compensation before "
                "that review is completed.",
                True
            )

        if topic == "maintenance":

            if self.is_spanish(message):

                return (
                    "Lamentamos las molestias. Hemos "
                    "registrado su solicitud de "
                    "mantenimiento y nuestro equipo "
                    "revisará el problema lo antes posible.",
                    False
                )

            return (
                "We apologize for the inconvenience. "
                "Your maintenance request has been "
                "recorded for our technical team. "
                "Thank you for your patience.",
                False
            )

        if topic == "accessibility":

            return (
                "Thank you for informing us about your "
                "accessibility requirements. We will "
                "prioritize a suitable room that meets "
                "your needs, subject to availability.",
                False
            )

        if topic == "upgrade":

            return (
                "Thank you for updating your booking "
                "requirements. We will check availability "
                "for a suitable room that accommodates "
                "the additional guest.",
                False
            )

        if topic == "noise":

            return (
                "We apologize for the disturbance. "
                "Your concern requires staff attention "
                "so that we can help restore a "
                "comfortable environment.",
                True
            )

        if topic == "lost_property":

            return (
                "We are sorry to hear about your missing "
                "belonging. Please provide a description "
                "of the item and where you last saw it. "
                "Our staff can investigate.",
                True
            )

        if topic == "early_checkin":

            return (
                "Thank you for contacting us. Early "
                "check-in depends on suitable room "
                "availability and housekeeping completion. "
                "We will check available options.",
                False
            )

        if topic == "late_checkin":

            return (
                "Thank you for informing us about your "
                "delayed arrival. Your update has been "
                "recorded for the hotel team.",
                True
            )

        return (
            "Thank you for contacting us. Your request "
            "has been recorded for further review "
            "by our hotel team.",
            True
        )

    def process(self, message):

        message_id = message["message_id"]

        if message_id in self.replied:
            return

        text = message.get("text", "")
        topic = self.classify(text)

        reply, escalate = self.generate_reply(
            text,
            topic
        )

        normalized = self.normalize(text)

        maintenance_required = (
            topic in ["maintenance", "safety"]
            or self.contains_any(
                normalized,
                self.MAINTENANCE_KEYWORDS
            )
        )

        if maintenance_required:

            self.maintenance_requests[message_id] = {
                "booking_id": message["booking_id"],
                "urgent": topic == "safety"
            }

        # Preserve the existing API topic vocabulary.
        # New internal categories use the general topic
        # until official API support is confirmed.

        api_topic = topic

        if topic in ["accessibility", "upgrade"]:
            api_topic = "general"

        self.api.reply(
            message_id=message_id,
            text=reply,
            topics=[api_topic],
            escalate=escalate
        )

        self.replied.add(message_id)

        print(
            f"REPLIED: {message_id} | "
            f"Topic: {topic} | "
            f"Escalated: {escalate}"
        )
        