
import tempfile
import unittest
from pathlib import Path

import sys

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "src")
)

from memory.memory_manager import MemoryManager


class MemoryTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        database = Path(self.temp_dir.name) / "test.db"
        self.memory = MemoryManager(database)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_save_and_retrieve(self):
        self.memory.save("Sunny está aprendiendo.")

        memories = self.memory.get_all()

        self.assertEqual(len(memories), 1)
        self.assertEqual(
            memories[0]["content"],
            "Sunny está aprendiendo."
        )

    def test_search(self):
        self.memory.save("El usuario trabaja con Python.")

        results = self.memory.search("Python")

        self.assertEqual(len(results), 1)

    def test_delete(self):
        self.memory.save("Recuerdo de prueba.")

        memory_id = self.memory.get_all()[0]["id"]

        self.assertTrue(self.memory.delete(memory_id))
        self.assertEqual(len(self.memory.get_all()), 0)


if __name__ == "__main__":
    unittest.main()
