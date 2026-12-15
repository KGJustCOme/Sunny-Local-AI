import re


class ContextualMemorySearch:

    STOPWORDS = {
        "para", "como", "cuando", "donde", "porque",
        "pero", "esto", "esta", "este", "tiene",
        "tengo", "quiero", "puedes", "podrias",
        "sobre", "desde", "hasta", "tambien",
        "hola", "buenas", "algo", "todo", "nada",
        "estoy", "trabajando", "me", "interesa",
        "what", "that", "with", "have", "this",
        "from", "your", "about", "there"
    }

    @staticmethod
    def tokenize(text):
        text = text.lower().translate(
            str.maketrans("??????", "aeiouu")
        )
        return set(re.findall(r"\b[a-z0-9]{3,}\b", text))

    def search(self, memory_manager, message, limit=5):
        query_words = self.tokenize(message) - self.STOPWORDS

        if not query_words:
            return ""

        scored = {}

        for word in query_words:
            for memory in memory_manager.search(word):
                content_words = self.tokenize(memory["content"])
                overlap = query_words & content_words
                score = len(overlap) / len(query_words)

                if message.lower() in memory["content"].lower():
                    score += 1

                memory_id = memory["id"]

                if memory_id not in scored or score > scored[memory_id][0]:
                    scored[memory_id] = (score, memory)

        selected = sorted(
            scored.values(),
            key=lambda item: (item[0], item[1]["created_at"]),
            reverse=True
        )

        selected = [
            memory for score, memory in selected if score > 0
        ][:limit]

        return "\n".join(
            f"- {item['content']}" for item in selected
        )
