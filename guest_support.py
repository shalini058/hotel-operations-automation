class GuestSupport:

    def __init__(self, api):
        self.api = api
        self.replied = set()
        self.maintenance_requests = {}

    def classify(self, message):

        text = message.lower()

        if any(word in text for word in [
            "burning", "smoke", "fire",
            "electric shock", "sparks",
            "power socket", "gas leak"
        ]):
            return "safety"

        if any(word in text for word in [
            "refund", "money back",
            "compensation", "reembolso"
        ]):
            return "refund"

        if any(word in text for word in [
            "air conditioning", "shower",
            "broken", "not working",
            "stopped working", "ducha",
            "no funciona", "arreglar"
        ]):
            return "maintenance"

        if any(word in text for word in [
            "noise", "shouting", "loud"
        ]):
            return "noise"

        if any(word in text for word in [
            "lost", "left my", "handed it in"
        ]):
            return "lost_property"

        if any(word in text for word in [
            "early check-in", "before check-in",
            "earlier check-in"
        ]):
            return "early_checkin"

        if any(word in text for word in [
            "flight is delayed", "late arrival",
            "11pm", "arriving late"
        ]):
            return "late_checkin"

        return "general"

    def generate_reply(self, message, topic):

        text = message.lower()

        if topic == "safety":
            return (
                "Please stop using the affected socket "
                "and move away from the area immediately. "
                "If there is smoke or fire, leave the room "
                "and contact emergency services. "
                "This requires urgent staff attention.",
                True
            )

        if topic == "refund":
            return (
                "We sincerely apologize for your experience. "
                "Your refund request will require management "
                "review. We cannot confirm compensation "
                "until the review is completed.",
                True
            )

        if topic == "maintenance":

            if any(word in text for word in [
                "ducha", "no funciona", "arreglar"
            ]):
                return (
                    "Lamentamos las molestias. "
                    "Hemos registrado su solicitud "
                    "de mantenimiento para revisar "
                    "el problema lo antes posible.",
                    False
                )

            return (
                "We apologize for the inconvenience. "
                "Your maintenance request has been "
                "recorded for further assistance.",
                False
            )

        if topic == "noise":
            return (
                "We apologize for the disturbance. "
                "Your complaint requires attention "
                "from our hotel staff.",
                True
            )

        if topic == "lost_property":
            return (
                "We are sorry to hear about your missing "
                "item. Our staff will need to check "
                "the lost property records.",
                True
            )

        if topic == "early_checkin":
            return (
                "Early check-in is subject to room "
                "availability and housekeeping completion. "
                "We will do our best to accommodate you.",
                False
            )

        if topic == "late_checkin":
            return (
                "Thank you for informing us about your delay. "
                "Please confirm your estimated arrival time. "
                "Our team will need to confirm late "
                "check-in arrangements.",
                True
            )

        return (
            "Thank you for contacting us. "
            "Your request requires further review.",
            True
        )

    def process(self, message):

        message_id = message["message_id"]

        if message_id in self.replied:
            return

        topic = self.classify(message["text"])

        reply, escalate = self.generate_reply(
            message["text"], topic
        )

        if topic in ["maintenance", "safety"]:

            self.maintenance_requests[message_id] = {
                "booking_id": message["booking_id"],
                "urgent": topic == "safety"
            }

        self.api.reply(
            message_id=message_id,
            text=reply,
            topics=[topic],
            escalate=escalate
        )

        self.replied.add(message_id)

        print(
            f"Replied to {message_id} | "
            f"Topic: {topic} | "
            f"Escalated: {escalate}"
        )