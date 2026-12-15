
import json
import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QLineEdit,
    QVBoxLayout,
    QHBoxLayout,
    QFrame,
    QScrollArea,
    QInputDialog,
)

from PySide6.QtCore import Qt, QThread, Signal

from brain.ollama_client import OllamaClient
from memory.memory_manager import MemoryManager
from memory.contextual_search import ContextualMemorySearch
from memory.memory_candidate import MemoryCandidateDetector
from memory.conversation_manager import ConversationManager
from personality.personality import Personality
from voice.voice_worker import VoiceWorker


PROJECT_ROOT = Path(__file__).resolve().parents[3]
SETTINGS_PATH = PROJECT_ROOT / "11_CONFIG" / "settings.json"


class ChatWorker(QThread):
    response_ready = Signal(str)
    error_occurred = Signal(str)

    def __init__(self, client, message, history, system_prompt):
        super().__init__()

        self.client = client
        self.message = message
        self.history = history
        self.system_prompt = system_prompt

    def run(self):
        try:
            response = self.client.chat(
                self.message,
                self.history,
                self.system_prompt
            )

            self.response_ready.emit(response)

        except Exception as error:
            self.error_occurred.emit(str(error))


class SunnyWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Sunny - Personal AI")
        self.resize(1100, 720)

        self.client = OllamaClient()
        self.memory = MemoryManager()
        self.contextual_search = ContextualMemorySearch()
        self.memory_candidate_detector = MemoryCandidateDetector()
        self.conversations = ConversationManager()
        self.active_conversation_id = self.conversations.create_conversation()
        self.personality = Personality()

        self.history = []
        self.worker = None
        self.voice_worker = None

        self.settings = self.load_settings()
        self.voice_settings = self.settings.get("voice", {})

        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #101114;
                color: #eeeeee;
                font-family: Segoe UI;
            }

            QPushButton {
                background-color: #202228;
                border: none;
                border-radius: 8px;
                padding: 12px;
                color: white;
                text-align: left;
            }

            QPushButton:hover {
                background-color: #30333b;
            }

            QPushButton:disabled {
                color: #777777;
            }

            QLineEdit {
                background-color: #202228;
                border: 1px solid #383b44;
                border-radius: 12px;
                padding: 15px;
                color: white;
                font-size: 14px;
            }
        """)

        root = QWidget()
        self.setCentralWidget(root)

        main_layout = QHBoxLayout(root)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # SIDEBAR
        sidebar = QFrame()
        sidebar.setFixedWidth(240)
        sidebar.setStyleSheet("background-color: #17181d;")

        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(18, 25, 18, 20)

        logo = QLabel("SUNNY")
        logo.setStyleSheet(
            "font-size: 25px; font-weight: bold; color: #f0a45b;"
        )
        side_layout.addWidget(logo)

        side_layout.addSpacing(35)

        new_chat_button = QPushButton("+  Nuevo chat")
        new_chat_button.clicked.connect(self.new_chat)
        side_layout.addWidget(new_chat_button)

        memory_button = QPushButton("◇  Memoria")
        memory_button.clicked.connect(self.show_memories)
        side_layout.addWidget(memory_button)

        conversations_button = QPushButton("Conversaciones")
        conversations_button.clicked.connect(self.show_conversations)
        side_layout.addWidget(conversations_button)

        side_layout.addWidget(
            QPushButton("Configuración")
        )

        side_layout.addStretch()

        self.status = QLabel("Comprobando Ollama...")
        self.status.setStyleSheet(
            "color: #999999; font-size: 11px;"
        )
        side_layout.addWidget(self.status)

        # CHAT AREA
        chat_area = QWidget()
        chat_layout = QVBoxLayout(chat_area)
        chat_layout.setContentsMargins(35, 25, 35, 25)

        header = QLabel("Conversación")
        header.setStyleSheet(
            "font-size: 20px; font-weight: bold;"
        )
        chat_layout.addWidget(header)

        self.messages = QVBoxLayout()
        self.messages.setAlignment(Qt.AlignmentFlag.AlignTop)

        message_container = QWidget()
        message_container.setLayout(self.messages)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(message_container)
        self.scroll.setStyleSheet("border: none;")

        chat_layout.addWidget(self.scroll)

        self.show_welcome()

        # INPUT
        input_layout = QHBoxLayout()

        self.input = QLineEdit()
        self.input.setPlaceholderText(
            "Escribe un mensaje a Sunny..."
        )
        self.input.returnPressed.connect(self.send_message)

        self.mic_button = QPushButton("🎙")
        self.mic_button.setFixedWidth(55)
        self.mic_button.setToolTip(
            "Hablar con Sunny mediante el micrófono"
        )
        self.mic_button.clicked.connect(self.start_listening)

        self.send_button = QPushButton("Enviar")
        self.send_button.setFixedWidth(100)
        self.send_button.clicked.connect(self.send_message)

        input_layout.addWidget(self.input)
        input_layout.addWidget(self.mic_button)
        input_layout.addWidget(self.send_button)

        chat_layout.addLayout(input_layout)

        main_layout.addWidget(sidebar)
        main_layout.addWidget(chat_area)

        self.check_ollama()

    def load_settings(self):
        try:
            with SETTINGS_PATH.open(
                "r",
                encoding="utf-8"
            ) as file:
                return json.load(file)

        except Exception:
            return {}

    def show_welcome(self):
        welcome = QLabel(
            "Hola, soy Sunny.\n\n"
            "Estoy preparada para empezar.\n"
            "Seguimos construyendo mi cerebro y mi memoria."
        )

        welcome.setAlignment(Qt.AlignmentFlag.AlignCenter)
        welcome.setStyleSheet(
            "font-size: 19px; color: #b7b7bd; padding: 30px;"
        )

        self.messages.addWidget(welcome)

    def clear_messages(self):
        while self.messages.count():
            item = self.messages.takeAt(0)
            widget = item.widget()

            if widget:
                widget.deleteLater()

    def new_chat(self):
        if self.worker and self.worker.isRunning():
            return

        self.history.clear()
        self.active_conversation_id = self.conversations.create_conversation()
        self.clear_messages()
        self.show_welcome()

    def check_ollama(self):
        if self.client.is_available():
            models = self.client.get_models()

            if models:
                self.status.setText("● Ollama conectado")
                self.status.setStyleSheet(
                    "color: #75c995; font-size: 11px;"
                )
            else:
                self.status.setText("● Sin modelo instalado")
                self.status.setStyleSheet(
                    "color: #e5ae68; font-size: 11px;"
                )
        else:
            self.status.setText("● Ollama desconectado")

    def add_message(self, speaker, message, color):
        label = QLabel(f"{speaker}\n{message}")
        label.setWordWrap(True)

        label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        label.setStyleSheet(
            f"background-color: {color}; padding: 14px; "
            "border-radius: 10px; font-size: 14px;"
        )

        self.messages.addWidget(label)

        self.scroll.verticalScrollBar().setValue(
            self.scroll.verticalScrollBar().maximum()
        )

    def get_relevant_memories(self, message):
        return self.contextual_search.search(self.memory, message)

    def handle_memory_command(self, message):
        if message.lower().startswith("/recordar "):
            content = message[len("/recordar "):].strip()

            if self.memory.save(content):
                self.add_message(
                    "Sunny",
                    "He guardado ese recuerdo en mi memoria.",
                    "#202b32"
                )
            else:
                self.add_message(
                    "Sunny",
                    "No has escrito nada que pueda guardar.",
                    "#30252a"
                )

            return True

        if message.lower() == "/memoria":
            memories = self.memory.get_all()

            if not memories:
                result = "Todavía no tengo recuerdos guardados."
            else:
                result = "\n".join(
                    f"#{item['id']} — {item['content']}"
                    for item in memories
                )

            self.add_message("Sunny - Memoria", result, "#202b32")
            return True

        if message.lower() == "/pendientes":
            candidates = self.memory.get_candidates()
            if not candidates:
                result = "No tienes recuerdos pendientes."
            else:
                result = "\n".join(
                    f"#{item['id']} ? {item['content']}"
                    for item in candidates
                )
            self.add_message("Sunny - Pendientes", result, "#202b32")
            return True

        if message.lower().startswith("/aceptar "):
            try:
                candidate_id = int(message.split(maxsplit=1)[1])
                success = self.memory.approve_candidate(candidate_id)
                result = (
                    "Recuerdo guardado en mi memoria."
                    if success else "No encontr? ese recuerdo pendiente."
                )
            except (ValueError, IndexError):
                result = "Uso correcto: /aceptar ID"
            self.add_message("Sunny", result, "#202b32")
            return True

        if message.lower().startswith("/rechazar "):
            try:
                candidate_id = int(message.split(maxsplit=1)[1])
                success = self.memory.reject_candidate(candidate_id)
                result = (
                    "Recuerdo descartado."
                    if success else "No encontr? ese recuerdo pendiente."
                )
            except (ValueError, IndexError):
                result = "Uso correcto: /rechazar ID"
            self.add_message("Sunny", result, "#202b32")
            return True

        return False

    def send_message(self):
        message = self.input.text().strip()

        if not message:
            return

        if self.worker and self.worker.isRunning():
            return

        self.add_message("Tú", message, "#252831")
        self.conversations.add_message(self.active_conversation_id, "user", message)
        self.input.clear()

        if self.handle_memory_command(message):
            return

        for candidate in self.memory_candidate_detector.detect(message):
            existing = next(
                (
                    item for item in self.memory.get_candidates()
                    if item["content"] == candidate["content"]
                ),
                None
            )

            if not existing:
                self.memory.save_candidate(
                    candidate["content"],
                    category="general"
                )
                pending = next(
                    (
                        item for item in self.memory.get_candidates()
                        if item["content"] == candidate["content"]
                    ),
                    None
                )
                if pending:
                    self.add_message(
                        "Sunny - Recuerdo pendiente",
                        f"?Quieres que recuerde esto?\n"
                        f"#{pending['id']} ? {pending['content']}\n\n"
                        f"Para guardarlo: /aceptar {pending['id']}\n"
                        f"Para descartarlo: /rechazar {pending['id']}",
                        "#302b24"
                    )

        if not self.client.is_available():
            self.add_message(
                "Sunny",
                "No puedo conectar con Ollama. "
                "Comprueba que esté iniciado.",
                "#30252a"
            )
            return

        if not self.client.model:
            self.add_message(
                "Sunny",
                "Todavía no tengo un modelo de IA configurado. "
                "Lo probaremos cuando estemos en tu ordenador de casa.",
                "#302b24"
            )
            return

        memory_context = self.get_relevant_memories(message)

        previous_messages = self.conversations.search_messages(
            message,
            limit=5,
            exclude_conversation_id=self.active_conversation_id
        )

        conversation_context = "\n".join(
            f"- [{item['title']}] {item['role']}: {item['content']}"
            for item in previous_messages
        )

        combined_context = "\n".join(
            part for part in (
                memory_context,
                "Conversaciones anteriores:\n" + conversation_context
                if conversation_context else ""
            )
            if part
        )

        system_prompt = self.personality.build_system_prompt(
            combined_context
        )

        self.input.setEnabled(False)
        self.send_button.setEnabled(False)

        self.add_message(
            "Sunny",
            "Estoy pensando...",
            "#202b32"
        )

        self.worker = ChatWorker(
            self.client,
            message,
            self.history.copy(),
            system_prompt
        )

        self.worker.response_ready.connect(self.handle_response)
        self.worker.error_occurred.connect(self.handle_error)
        self.worker.finished.connect(self.finish_worker)

        self.worker.start()

    def handle_response(self, response):
        self.history.append({
            "role": "user",
            "content": self.worker.message
        })

        self.history.append({
            "role": "assistant",
            "content": response
        })

        self.conversations.add_message(self.active_conversation_id, "assistant", response)
        self.add_message("Sunny", response, "#202b32")

        self.start_speaking(response)

    def handle_error(self, error):
        self.add_message("Sunny", error, "#30252a")

    def finish_worker(self):
        self.input.setEnabled(True)
        self.send_button.setEnabled(True)
        self.input.setFocus()
        self.worker = None

    def start_voice_worker(self, mode, text=""):
        if self.voice_worker and self.voice_worker.isRunning():
            self.add_message(
                "Sunny",
                "Espera a que termine la tarea de voz anterior.",
                "#302b24"
            )
            return

        self.voice_worker = VoiceWorker(
            mode=mode,
            settings=self.voice_settings,
            text=text
        )

        self.voice_worker.result_ready.connect(
            self.handle_voice_text
        )

        self.voice_worker.error_occurred.connect(
            self.handle_voice_error
        )

        self.voice_worker.finished.connect(
            self.finish_voice_worker
        )

        self.mic_button.setEnabled(False)
        self.voice_worker.start()

    def start_listening(self):
        whisper_path = self.voice_settings.get(
            "whisper_model_path", ""
        )

        if not whisper_path:
            self.add_message(
                "Sunny",
                "Todavía no has configurado Whisper. "
                "Instalaremos el modelo cuando estemos en tu ASUS.",
                "#302b24"
            )
            return

        self.add_message(
            "Sunny",
            "Te estoy escuchando. Habla durante unos segundos...",
            "#202b32"
        )

        self.start_voice_worker("listen")

    def handle_voice_text(self, text):
        self.input.setText(text)
        self.send_message()

    def handle_voice_error(self, error):
        self.add_message(
            "Sunny - Voz",
            error,
            "#30252a"
        )

    def start_speaking(self, text):
        if not self.settings.get("voice_enabled", False):
            return

        if not self.voice_settings.get("piper_executable"):
            return

        if not self.voice_settings.get("piper_model_path"):
            return

        self.start_voice_worker("speak", text)

    def finish_voice_worker(self):
        self.mic_button.setEnabled(True)
        self.voice_worker = None


    def show_conversations(self):
        conversations = self.conversations.list_conversations()

        if not conversations:
            self.add_message("Sunny", "Todav?a no hay conversaciones guardadas.", "#202b32")
            return

        options = [f"{item['title']}  [#{item['id']}]" for item in conversations]

        selected, accepted = QInputDialog.getItem(
            self, "Conversaciones guardadas",
            "Selecciona una conversaci?n:", options, 0, False
        )

        if not accepted or not selected:
            return

        conversation = conversations[options.index(selected)]
        self.active_conversation_id = conversation["id"]
        messages = self.conversations.get_messages(self.active_conversation_id)

        self.history = []
        self.clear_messages()

        for item in messages:
            role = item["role"]
            content = item["content"]

            if role == "user":
                self.history.append({"role": "user", "content": content})
                self.add_message("T?", content, "#252831")
            elif role == "assistant":
                self.history.append({"role": "assistant", "content": content})
                self.add_message("Sunny", content, "#202b32")

        if not messages:
            self.show_welcome()

    def show_memories(self):
        memories = self.memory.get_all()

        if not memories:
            result = "Todavía no tengo recuerdos guardados."
        else:
            result = "\n".join(
                f"#{item['id']} — {item['content']}"
                for item in memories
            )

        self.add_message("Memoria de Sunny", result, "#202b32")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SunnyWindow()
    window.show()
    sys.exit(app.exec())
