import asyncio
import threading
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QPushButton, QTableWidget, QTableWidgetItem, QHBoxLayout, QHeaderView, QComboBox, QLineEdit, QLabel, QFormLayout, QDialog, QDialogButtonBox, QGroupBox, QMessageBox
from PyQt5.QtCore import QObject, pyqtSignal
from src.task_manager import TaskManager


class TaskDialog(QDialog):
    def __init__(self, profiles):
        super().__init__()
        self.setWindowTitle("Створити нову задачу")
        self.setMinimumWidth(500)

        layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        self.task_type_combo = QComboBox()
        self.task_type_combo.addItems(["Лайк", "Підписка", "Репост", "Коментар"])
        form_layout.addRow(QLabel("Тип задачі:"), self.task_type_combo)

        self.target_url_input = QLineEdit()
        form_layout.addRow(QLabel("URL цілі (пост/профіль):"), self.target_url_input)

        self.comment_text_input = QLineEdit()
        self.comment_text_input.setVisible(False) # Show only for comment task
        form_layout.addRow(QLabel("Текст коментаря:"), self.comment_text_input)

        self.profile_combo = QComboBox()
        self.profile_combo.addItem("Всі профілі", "all")
        for profile in profiles:
            self.profile_combo.addItem(profile.get('name'), profile.get('id'))
        form_layout.addRow(QLabel("Виконати для:"), self.profile_combo)

        layout.addLayout(form_layout)

        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        layout.addWidget(self.button_box)

        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        self.task_type_combo.currentTextChanged.connect(self.toggle_comment_field)

    def toggle_comment_field(self, text):
        self.comment_text_input.setVisible(text == "Коментар")

    def get_data(self):
        return {
            "task_type": self.task_type_combo.currentText(),
            "target_url": self.target_url_input.text(),
            "comment_text": self.comment_text_input.text(),
            "profile_id": self.profile_combo.currentData()
        }

class TaskWorker(QObject):
    finished = pyqtSignal(str, str)  # task_id, status

    def __init__(self, task_data, profile_data):
        super().__init__()
        self.task_data = task_data
        self.profile_data = profile_data

    def run(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        manager = TaskManager(self.task_data, self.profile_data)
        status = loop.run_until_complete(manager.run_task())
        self.finished.emit(self.task_data['id'], status)

class TasksView(QWidget):
    def __init__(self, database):
        super().__init__()
        self.database = database
        self.threads = {}
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)

        # Controls
        control_layout = QHBoxLayout()
        self.create_task_btn = QPushButton("🛠️ Створити задачу")
        control_layout.addWidget(self.create_task_btn)
        control_layout.addStretch()
        layout.addLayout(control_layout)

        # Tasks table
        self.tasks_table = QTableWidget()
        self.tasks_table.setColumnCount(5)
        self.tasks_table.setHorizontalHeaderLabels(["ID", "Тип задачі", "Ціль", "Профіль", "Статус"])
        self.tasks_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tasks_table.hideColumn(0)
        layout.addWidget(self.tasks_table)

        self.create_task_btn.clicked.connect(self.create_task)
        self.load_tasks()

    def load_tasks(self):
        tasks = self.database.get_tasks()
        self.tasks_table.setRowCount(len(tasks))
        for row, task in enumerate(tasks):
            profile_name = self.get_profile_name(task.get('profile_id'))
            self.tasks_table.setItem(row, 0, QTableWidgetItem(task.get('id')))
            self.tasks_table.setItem(row, 1, QTableWidgetItem(task.get('task_type')))
            self.tasks_table.setItem(row, 2, QTableWidgetItem(task.get('target_url')))
            self.tasks_table.setItem(row, 3, QTableWidgetItem(profile_name))
            self.tasks_table.setItem(row, 4, QTableWidgetItem(task.get('status')))

    def get_profile_name(self, profile_id):
        if profile_id == 'all':
            return "Всі профілі"
        profiles = self.database.get_profiles()
        profile = next((p for p in profiles if p.get('id') == profile_id), None)
        return profile.get('name', 'Невідомо') if profile else 'Невідомо'

    def create_task(self):
        profiles = self.database.get_profiles()
        if not profiles:
            QMessageBox.warning(self, "Помилка", "Спочатку створіть хоча б один профіль.")
            return

        dialog = TaskDialog(profiles)
        if dialog.exec_():
            task_data = dialog.get_data()
            self.start_task(task_data)

    def start_task(self, task_data):
        profile_id = task_data.get('profile_id')
        profiles_to_run = []

        if profile_id == 'all':
            profiles_to_run = self.database.get_profiles()
        else:
            profile = next((p for p in self.database.get_profiles() if p.get('id') == profile_id), None)
            if profile:
                profiles_to_run.append(profile)

        for profile_data in profiles_to_run:
            task_id = self.database.add_task(task_data)
            self.load_tasks()

            worker = TaskWorker(self.database.get_tasks()[-1], profile_data)
            thread = threading.Thread(target=worker.run)
            worker.finished.connect(self.on_task_finished)
            self.threads[task_id] = (thread, worker)
            thread.start()

    def on_task_finished(self, task_id, status):
        self.database.update_task_status(task_id, status)
        self.load_tasks()
        del self.threads[task_id]
