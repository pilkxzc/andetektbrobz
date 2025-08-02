import threading
import csv
import json
import logging
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QPushButton, QTableWidget, QTableWidgetItem, QHBoxLayout, QHeaderView, QMessageBox, QFileDialog
from PyQt5.QtCore import Qt
from src.views.profile_dialog import ProfileDialog
from src.browser_manager import BrowserManager, run_in_async_loop
from src.active_browser_registry import browser_registry

class ProfilesView(QWidget):
    def __init__(self, database):
        super().__init__()
        self.database = database
        self.browser_threads = {}
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)

        # Button layout
        button_layout = QHBoxLayout()
        self.launch_btn = QPushButton("🚀 Запустити")
        self.add_profile_btn = QPushButton("➕ Створити")
        self.edit_profile_btn = QPushButton("✏️ Редагувати")
        self.delete_profile_btn = QPushButton("🗑️ Видалити")
        self.import_csv_btn = QPushButton("📥 Імпорт CSV")
        self.export_csv_btn = QPushButton("📤 Експорт CSV")

        button_layout.addWidget(self.launch_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.add_profile_btn)
        button_layout.addWidget(self.edit_profile_btn)
        button_layout.addWidget(self.delete_profile_btn)
        button_layout.addWidget(self.import_csv_btn)
        button_layout.addWidget(self.export_csv_btn)
        
        layout.addLayout(button_layout)

        # Profiles table
        self.profiles_table = QTableWidget()
        self.profiles_table.setColumnCount(6)
        self.profiles_table.setHorizontalHeaderLabels([
            "ID", "Назва", "Статус", "Остання активність", "Проксі", "Fingerprint"
        ])
        self.profiles_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.profiles_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.profiles_table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.profiles_table)

        self.load_profiles_data()

        # Connect signals
        self.launch_btn.clicked.connect(self.launch_profile)
        self.add_profile_btn.clicked.connect(self.add_profile)
        self.edit_profile_btn.clicked.connect(self.edit_profile)
        self.delete_profile_btn.clicked.connect(self.delete_profile)
        self.import_csv_btn.clicked.connect(self.import_from_csv)
        self.export_csv_btn.clicked.connect(self.export_to_csv)

    def load_profiles_data(self):
        profiles = self.database.get_profiles()
        self.profiles_table.setRowCount(len(profiles))

        for row, profile in enumerate(profiles):
            self.profiles_table.setItem(row, 0, QTableWidgetItem(str(profile.get('id', ''))))
            self.profiles_table.setItem(row, 1, QTableWidgetItem(profile.get('name', '')))
            self.profiles_table.setItem(row, 2, QTableWidgetItem(profile.get('status', 'N/A')))
            self.profiles_table.setItem(row, 3, QTableWidgetItem(profile.get('last_activity', 'N/A')))
            self.profiles_table.setItem(row, 4, QTableWidgetItem(profile.get('proxy', '')))
            self.profiles_table.setItem(row, 5, QTableWidgetItem(str(profile.get('fingerprint', {}))[:30] + '...'))

            # Set text alignment to center
            for col in range(self.profiles_table.columnCount()):
                item = self.profiles_table.item(row, col)
                if item:
                    item.setTextAlignment(Qt.AlignCenter)

    def add_profile(self):
        dialog = ProfileDialog()
        if dialog.exec_():
            profile_data = dialog.get_data()
            self.database.add_profile(profile_data)
            self.load_profiles_data()

    def edit_profile(self):
        selected_rows = self.profiles_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Помилка", "Будь ласка, виберіть профіль для редагування.")
            return

        row = selected_rows[0].row()
        profile_id = self.profiles_table.item(row, 0).text()
        
        # Find the full profile data from the database
        profiles = self.database.get_profiles()
        profile_data = next((p for p in profiles if p.get('id') == profile_id), None)

        if profile_data:
            dialog = ProfileDialog(profile_data)
            if dialog.exec_():
                updated_data = dialog.get_data()
                self.database.update_profile(profile_id, updated_data)
                self.load_profiles_data()

    def delete_profile(self):
        selected_rows = self.profiles_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Помилка", "Будь ласка, виберіть профіль для видалення.")
            return

        row = selected_rows[0].row()
        profile_id = self.profiles_table.item(row, 0).text()
        profile_name = self.profiles_table.item(row, 1).text()

        reply = QMessageBox.question(self, 'Видалити профіль',
                                     f"Ви впевнені, що хочете видалити профіль '{profile_name}'?",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)

        if reply == QMessageBox.Yes:
            self.database.delete_profile(profile_id)
            self.load_profiles_data()

    def launch_profile(self):
        selected_rows = self.profiles_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Помилка", "Будь ласка, виберіть профіль для запуску.")
            return

        row = selected_rows[0].row()
        profile_id = self.profiles_table.item(row, 0).text()
        profile_data = next((p for p in self.database.get_profiles() if p.get('id') == profile_id), None)

        if profile_data:
            if profile_id in self.browser_threads and self.browser_threads[profile_id].is_alive():
                QMessageBox.information(self, "Інфо", f"Профіль '{profile_data.get('name')}' вже запущений.")
                return

            manager = BrowserManager(profile_data)
            # Run the async browser launch in a separate thread to avoid freezing the GUI
            thread = threading.Thread(target=run_in_async_loop, args=(manager.launch_browser(),), daemon=True)
            self.browser_threads[profile_id] = thread
            thread.start()
            QMessageBox.information(self, "Запуск", f"Запускаємо профіль '{profile_data.get('name')}'...")

    def import_from_csv(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Імпорт профілів з CSV", "", "CSV Files (*.csv)")
        if not file_path:
            return

        try:
            with open(file_path, mode='r', encoding='utf-8') as infile:
                reader = csv.DictReader(infile)
                profiles_to_add = []
                for row in reader:
                    # The 'fingerprint' column is expected to contain a JSON string
                    profile = {
                        'name': row.get('name'),
                        'proxy': row.get('proxy'),
                        'fingerprint': json.loads(row.get('fingerprint', '{}'))
                    }
                    profiles_to_add.append(profile)
                
                if profiles_to_add:
                    self.database.add_profiles_bulk(profiles_to_add)
                    self.load_profiles_data()
                    QMessageBox.information(self, "Успіх", f"{len(profiles_to_add)} профілів було успішно імпортовано.")
                    logging.info(f"{len(profiles_to_add)} профілів імпортовано з {file_path}")

        except Exception as e:
            QMessageBox.critical(self, "Помилка імпорту", f"Не вдалося імпортувати файл: {e}")
            logging.error(f"Помилка імпорту CSV профілів: {e}")

    def export_to_csv(self):
        profiles = self.database.get_profiles()
        if not profiles:
            QMessageBox.information(self, "Інфо", "Немає профілів для експорту.")
            return

        file_path, _ = QFileDialog.getSaveFileName(self, "Експорт профілів у CSV", "profiles_export.csv", "CSV Files (*.csv)")
        if not file_path:
            return

        try:
            with open(file_path, mode='w', encoding='utf-8', newline='') as outfile:
                # Define headers. 'fingerprint' will be a JSON string.
                fieldnames = ['id', 'name', 'proxy', 'fingerprint']
                writer = csv.DictWriter(outfile, fieldnames=fieldnames, extrasaction='ignore')

                writer.writeheader()
                for profile in profiles:
                    # Make a copy to avoid modifying the original data
                    profile_copy = profile.copy()
                    # Convert fingerprint dict to JSON string for CSV storage
                    profile_copy['fingerprint'] = json.dumps(profile_copy.get('fingerprint', {}))
                    writer.writerow(profile_copy)
            
            QMessageBox.information(self, "Успіх", f"Усі {len(profiles)} профілів було експортовано.")
            logging.info(f"{len(profiles)} профілів експортовано до {file_path}")

        except Exception as e:
            QMessageBox.critical(self, "Помилка експорту", f"Не вдалося експортувати файл: {e}")
            logging.error(f"Помилка експорту CSV профілів: {e}")
