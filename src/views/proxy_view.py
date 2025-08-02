import asyncio
import logging
import csv
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QPushButton, QTableWidget, QTableWidgetItem, QHBoxLayout, QHeaderView, QMessageBox, QLineEdit, QFileDialog
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QObject
from src.proxy_checker import check_all_proxies

class Worker(QObject):
    finished = pyqtSignal(object)

    def __init__(self, proxies):
        super().__init__()
        self.proxies = proxies

    def run(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(check_all_proxies(self.proxies))
        self.finished.emit(result)

class ProxyView(QWidget):
    def __init__(self, database):
        super().__init__()
        self.database = database
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)

        # Button layout
        button_layout = QHBoxLayout()
        self.add_proxy_btn = QPushButton("➕ Додати проксі")
        self.delete_proxy_btn = QPushButton("❌ Видалити проксі")
        self.check_proxies_btn = QPushButton("🔄 Перевірити проксі")
        self.import_csv_btn = QPushButton("📥 Імпорт CSV")
        self.export_csv_btn = QPushButton("📤 Експорт CSV")

        button_layout.addWidget(self.add_proxy_btn)
        button_layout.addWidget(self.delete_proxy_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.import_csv_btn)
        button_layout.addWidget(self.export_csv_btn)
        button_layout.addWidget(self.check_proxies_btn)
        layout.addLayout(button_layout)

        # Proxies table
        self.proxy_table = QTableWidget()
        self.proxy_table.setColumnCount(3)
        self.proxy_table.setHorizontalHeaderLabels(["ID", "Проксі (ip:port:user:pass)", "Статус"])
        self.proxy_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.proxy_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.proxy_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.proxy_table.hideColumn(0) # Hide ID column
        layout.addWidget(self.proxy_table)

        self.load_proxy_data()

        # Connect signals
        self.add_proxy_btn.clicked.connect(self.add_proxy)
        self.delete_proxy_btn.clicked.connect(self.delete_proxy)
        self.check_proxies_btn.clicked.connect(self.run_proxy_check_thread)
        self.import_csv_btn.clicked.connect(self.import_from_csv)
        self.export_csv_btn.clicked.connect(self.export_to_csv)

    def load_proxy_data(self):
        proxies = self.database.get_proxies()
        self.proxy_table.setRowCount(len(proxies))

        for row, proxy in enumerate(proxies):
            self.proxy_table.setItem(row, 0, QTableWidgetItem(proxy.get('id')))
            self.proxy_table.setItem(row, 1, QTableWidgetItem(proxy.get('value')))
            self.proxy_table.setItem(row, 2, QTableWidgetItem(proxy.get('status')))
            for col in range(1, 3):
                self.proxy_table.item(row, col).setTextAlignment(Qt.AlignCenter)

    def add_proxy(self):
        text, ok = QInputDialog.getText(self, 'Додати проксі', 'Введіть проксі (ip:port або ip:port:user:pass):')
        if ok and text:
            self.database.add_proxy(text)
            self.load_proxy_data()

    def delete_proxy(self):
        selected_rows = self.proxy_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Помилка", "Будь ласка, виберіть проксі для видалення.")
            return

        reply = QMessageBox.question(self, 'Видалити проксі',
                                     f"Ви впевнені, що хочете видалити обрані проксі?",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)

        if reply == QMessageBox.Yes:
            for row_item in selected_rows:
                proxy_id = self.proxy_table.item(row_item.row(), 0).text()
                self.database.delete_proxy(proxy_id)
            self.load_proxy_data()

    def run_proxy_check_thread(self):
        proxies_to_check = self.database.get_proxies()
        if not proxies_to_check:
            QMessageBox.information(self, "Інфо", "Немає проксі для перевірки.")
            return

        self.check_proxies_btn.setEnabled(False)
        self.check_proxies_btn.setText("Перевірка...")

        self.worker = Worker(proxies_to_check)
        self.thread = QThread()
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.on_proxy_check_finished)
        self.worker.finished.connect(self.thread.quit)
        self.thread.start()

    def on_proxy_check_finished(self, updated_proxies):
        for updated_proxy in updated_proxies:
            self.database.update_proxy(updated_proxy['id'], updated_proxy)
        
        self.check_proxies_btn.setEnabled(True)
        self.check_proxies_btn.setText("🔄 Перевірити проксі")
        self.load_proxy_data()
        logging.info("Перевірку проксі завершено.")
        QMessageBox.information(self, "Завершено", "Перевірку проксі завершено.")

    def import_from_csv(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Імпорт проксі з CSV", "", "CSV Files (*.csv);;Text Files (*.txt)")
        if not file_path:
            return

        try:
            proxies_to_add = []
            with open(file_path, mode='r', encoding='utf-8') as infile:
                if file_path.endswith('.csv'):
                    reader = csv.DictReader(infile)
                    # Assuming a column named 'proxy' or 'value'
                    for row in reader:
                        if 'proxy' in row:
                            proxies_to_add.append(row['proxy'])
                        elif 'value' in row:
                            proxies_to_add.append(row['value'])
                else: # Assuming .txt file with one proxy per line
                    for line in infile:
                        proxy = line.strip()
                        if proxy:
                            proxies_to_add.append(proxy)

            if proxies_to_add:
                self.database.add_proxies_bulk(proxies_to_add)
                self.load_proxy_data()
                QMessageBox.information(self, "Успіх", f"{len(proxies_to_add)} проксі було успішно імпортовано.")
                logging.info(f"{len(proxies_to_add)} проксі імпортовано з {file_path}")

        except Exception as e:
            QMessageBox.critical(self, "Помилка імпорту", f"Не вдалося імпортувати файл: {e}")
            logging.error(f"Помилка імпорту CSV/TXT проксі: {e}")

    def export_to_csv(self):
        proxies = self.database.get_proxies()
        if not proxies:
            QMessageBox.information(self, "Інфо", "Немає проксі для експорту.")
            return

        file_path, _ = QFileDialog.getSaveFileName(self, "Експорт проксі у CSV", "proxies_export.csv", "CSV Files (*.csv)")
        if not file_path:
            return

        try:
            with open(file_path, mode='w', encoding='utf-8', newline='') as outfile:
                fieldnames = ['id', 'value', 'status']
                writer = csv.DictWriter(outfile, fieldnames=fieldnames)

                writer.writeheader()
                writer.writerows(proxies)
            
            QMessageBox.information(self, "Успіх", f"Усі {len(proxies)} проксі було експортовано.")
            logging.info(f"{len(proxies)} проксі експортовано до {file_path}")

        except Exception as e:
            QMessageBox.critical(self, "Помилка експорту", f"Не вдалося експортувати файл: {e}")
            logging.error(f"Помилка експорту CSV проксі: {e}")
