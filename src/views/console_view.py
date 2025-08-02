import asyncio
import logging
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QTextEdit, QPushButton, QLabel, QMessageBox
from PyQt5.QtGui import QFont
from src.active_browser_registry import browser_registry

class ConsoleView(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)

        # Controls
        control_layout = QHBoxLayout()
        control_layout.addWidget(QLabel("Вибрати активну сесію:"))
        self.session_combo = QComboBox()
        self.session_combo.setMinimumWidth(200)
        self.refresh_sessions()
        control_layout.addWidget(self.session_combo)

        self.refresh_btn = QPushButton("🔄 Оновити")
        self.refresh_btn.clicked.connect(self.refresh_sessions)
        control_layout.addWidget(self.refresh_btn)
        control_layout.addStretch()
        layout.addLayout(control_layout)

        # JS Code Input
        layout.addWidget(QLabel("Введіть JavaScript код для виконання:"))
        self.code_input = QTextEdit()
        self.code_input.setFont(QFont("Consolas", 11))
        self.code_input.setPlaceholderText("// Наприклад: return document.title;")
        self.code_input.setFixedHeight(150)
        layout.addWidget(self.code_input)

        self.execute_btn = QPushButton("🚀 Виконати")
        self.execute_btn.clicked.connect(self.execute_script)
        layout.addWidget(self.execute_btn)

        # Output Display
        layout.addWidget(QLabel("Результат виконання:"))
        self.output_display = QTextEdit()
        self.output_display.setReadOnly(True)
        self.output_display.setFont(QFont("Consolas", 10))
        layout.addWidget(self.output_display)

    def refresh_sessions(self):
        self.session_combo.clear()
        active_sessions = browser_registry.get_active_sessions()
        if not active_sessions:
            self.session_combo.addItem("Немає активних сесій", None)
            self.session_combo.setEnabled(False)
        else:
            for profile_id, profile_name in active_sessions.items():
                self.session_combo.addItem(f"{profile_name} ({profile_id[:8]}...)", profile_id)
            self.session_combo.setEnabled(True)

    def execute_script(self):
        profile_id = self.session_combo.currentData()
        script = self.code_input.toPlainText()

        if not profile_id:
            QMessageBox.warning(self, "Помилка", "Будь ласка, виберіть активну сесію.")
            return
        if not script.strip():
            QMessageBox.warning(self, "Помилка", "Поле для коду не може бути порожнім.")
            return

        page = browser_registry.get_page(profile_id)
        if not page:
            QMessageBox.critical(self, "Помилка", "Не вдалося знайти сторінку для цієї сесії. Можливо, її було закрито.")
            self.refresh_sessions()
            return

        self.output_display.append(f">>> {script}")
        try:
            # Run async evaluate in the existing event loop
            future = asyncio.run_coroutine_threadsafe(page.evaluate(script), asyncio.get_event_loop())
            result = future.result(timeout=30) # 30 seconds timeout
            self.output_display.append(f"<<< {result}")
            logging.info(f"JS виконано в сесії {profile_id}: {script[:100]}...")
        except Exception as e:
            self.output_display.append(f"<<< Помилка: {e}")
            logging.error(f"Помилка виконання JS в сесії {profile_id}: {e}")
