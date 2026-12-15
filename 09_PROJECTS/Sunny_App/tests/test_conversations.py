import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "src")
)

from memory.conversation_manager import ConversationManager


class ConversationTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database = Path(self.temp_dir.name) / "test.db"
        self.manager = ConversationManager(database)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_create_conversation(self):
        conversation_id = self.manager.create_conversation()

        conversations = self.manager.list_conversations()

        self.assertEqual(len(conversations), 1)
        self.assertEqual(conversations[0]["id"], conversation_id)

    def test_save_and_retrieve_messages(self):
        conversation_id = self.manager.create_conversation()

        self.manager.add_message(conversation_id, "user", "Hola Sunny")
        self.manager.add_message(conversation_id, "assistant", "Hola, ¿qué tal?")

        messages = self.manager.get_messages(conversation_id)

        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0]["role"], "user")
        self.assertEqual(messages[0]["content"], "Hola Sunny")
        self.assertEqual(messages[1]["role"], "assistant")

    def test_conversation_title_updates(self):
        conversation_id = self.manager.create_conversation()
        self.manager.add_message(conversation_id, "user", "Mi primera conversación")

        conversation = self.manager.list_conversations()[0]

        self.assertEqual(conversation["title"], "Mi primera conversación")

    def test_delete_conversation(self):
        conversation_id = self.manager.create_conversation()
        self.manager.add_message(conversation_id, "user", "Mensaje de prueba")

        self.assertTrue(self.manager.delete_conversation(conversation_id))
        self.assertEqual(self.manager.list_conversations(), [])

    def test_empty_message_is_ignored(self):
        conversation_id = self.manager.create_conversation()

        result = self.manager.add_message(conversation_id, "user", "   ")

        self.assertFalse(result)
        self.assertEqual(self.manager.get_messages(conversation_id), [])


    def test_search_messages_across_conversations(self):
        first = self.manager.create_conversation()
        second = self.manager.create_conversation()

        self.manager.add_message(
            first, "user", "Estamos desarrollando Sunny con Python."
        )
        self.manager.add_message(
            second, "assistant", "Sunny utiliza memoria SQLite."
        )

        results = self.manager.search_messages("Sunny Python")

        self.assertEqual(len(results), 2)
        contents = [item["content"] for item in results]
        self.assertTrue(any("Python" in text for text in contents))
        self.assertTrue(any("SQLite" in text for text in contents))



    def test_search_excludes_current_conversation(self):
        current = self.manager.create_conversation()
        previous = self.manager.create_conversation()

        self.manager.add_message(
            current, "user", "Sunny utiliza Python"
        )
        self.manager.add_message(
            previous, "user", "Sunny utiliza Python y SQLite"
        )

        results = self.manager.search_messages(
            "Sunny Python",
            exclude_conversation_id=current
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["conversation_id"], previous)



if __name__ == "__main__":
    unittest.main()
