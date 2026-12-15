import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from memory.memory_manager import MemoryManager
from memory.contextual_search import ContextualMemorySearch


class MemorySearchTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.memory = MemoryManager(Path(self.temp.name) / "test.db")
        self.search = ContextualMemorySearch()

    def tearDown(self):
        self.temp.cleanup()

    def test_search_finds_related_memories(self):
        self.memory.save("El usuario desarrolla Sunny con Python.")
        self.memory.save("El usuario disfruta de la historia medieval.")

        result = self.search.search(
            self.memory, "Estoy trabajando en Sunny con Python"
        )

        self.assertIn("Sunny", result)
        self.assertIn("Python", result)
        self.assertNotIn("historia medieval", result)

    def test_unrelated_query_returns_no_matches(self):
        self.memory.save("El usuario desarrolla Sunny con Python.")

        result = self.search.search(
            self.memory, "Me interesa la astronomía"
        )

        self.assertEqual(result, "")

    def test_limit_is_respected(self):
        for i in range(7):
            self.memory.save(f"Proyecto Python numero {i}")

        result = self.search.search(
            self.memory, "Proyecto Python", limit=3
        )

        self.assertEqual(len(result.splitlines()), 3)


if __name__ == "__main__":
    unittest.main()
