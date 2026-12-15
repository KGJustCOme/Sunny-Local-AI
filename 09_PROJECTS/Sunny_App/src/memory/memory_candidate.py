import re


class MemoryCandidateDetector:

    PATTERNS = [
        r"\brecuerda que\b",
        r"\bno olvides que\b",
        r"\bmi proyecto es\b",
        r"\bestoy desarrollando\b",
        r"\bmi objetivo es\b",
        r"\bmi preferencia es\b",
        r"\bsiempre quiero\b",
        r"\bprefiero\b",
        r"\butilizo\b",
        r"\btrabajo con\b",
    ]

    def detect(self, message):
        if not message or not message.strip():
            return []

        text = message.strip()
        normalized = text.lower()

        if not any(re.search(pattern, normalized) for pattern in self.PATTERNS):
            return []

        if len(text) < 15 or len(text) > 300:
            return []

        return [{
            "content": text,
            "category": "pending"
        }]
