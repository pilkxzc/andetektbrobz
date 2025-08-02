import sys
import os
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QStackedWidget, QListWidget, QListWidgetItem, QHBoxLayout, QLabel, QPushButton, QDialog, QLineEdit, QDialogButtonBox, QMessageBox
from PyQt5.QtGui import QFont, QIcon
from PyQt5.QtCore import Qt, QSize



import logging
import traceback
from src.views.profiles_view import ProfilesView
from src.views.proxy_view import ProxyView
from src.views.tasks_view import TasksView
from src.views.log_view import LogView
from src.views.console_view import ConsoleView
from src.views.settings_view import SettingsView
from src.database import Database
from src.logger import setup_logger
from src.config_manager import ConfigManager
from src.encryption import EncryptionManager, generate_salt

class PasswordDialog(QDialog):
    def __init__(self, is_creating=False):
        super().__init__()
        self.is_creating = is_creating
        self.setWindowTitle("Майстер-пароль")
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        layout = QVBoxLayout(self)
        if is_creating:
            layout.addWidget(QLabel("Схоже, це ваш перший запуск. Будь ласка, створіть майстер-пароль."))
            layout.addWidget(QLabel("Цей пароль буде використовуватися для шифрування всіх ваших даних."))
            self.password_input = QLineEdit()
            self.password_input.setEchoMode(QLineEdit.Password)
            layout.addWidget(self.password_input)

            self.confirm_input = QLineEdit()
            self.confirm_input.setEchoMode(QLineEdit.Password)
            layout.addWidget(QLabel("Підтвердіть пароль:"))
            layout.addWidget(self.confirm_input)
        else:
            layout.addWidget(QLabel("Будь ласка, введіть ваш майстер-пароль для доступу:"))
            self.password_input = QLineEdit()
            self.password_input.setEchoMode(QLineEdit.Password)
            layout.addWidget(self.password_input)

        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        layout.addWidget(self.button_box)

    def get_password(self):
        if self.is_creating:
            if self.password_input.text() != self.confirm_input.text():
                QMessageBox.warning(self, "Помилка", "Паролі не співпадають.")
                return None
            if not self.password_input.text():
                QMessageBox.warning(self, "Помилка", "Пароль не може бути порожнім.")
                return None
        return self.password_input.text()

class MainWindow(QMainWindow):
    def __init__(self, db, config):
        super().__init__()
        self.db = db
        self.config = config
        self.log_handler = setup_logger()
        self.setWindowTitle("Anti-Detect Browser")
        self.setGeometry(100, 100, 1200, 800)
        logging.info("Застосунок запущено, вхід виконано успішно.")

        # Load styles
        with open('ui/styles.qss', 'r') as f:
            self.setStyleSheet(f.read())

        # Main widget and layout
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Navigation Menu
        nav_bar = QListWidget()
        nav_bar.setObjectName("navBar")
        nav_bar.setFixedWidth(200)
        main_layout.addWidget(nav_bar)

        # Content Area
        self.stacked_widget = QStackedWidget()
        main_layout.addWidget(self.stacked_widget)

        # Menu items
        self.profiles_page = ProfilesView(self.db)
        self.proxy_page = ProxyView(self.db)
        self.tasks_page = TasksView(self.db)
        self.log_page = LogView(self.log_handler)
        self.console_page = ConsoleView()
        self.settings_page = SettingsView(self.db, self.config)

        self.add_menu_item(nav_bar, "Профілі", "ui/icons/profiles.svg", self.profiles_page)
        self.add_menu_item(nav_bar, "Проксі", "ui/icons/proxy.svg", self.proxy_page)
        self.add_menu_item(nav_bar, "Задачі", "ui/icons/tasks.svg", self.tasks_page)
        self.add_menu_item(nav_bar, "Журнал", "ui/icons/logs.svg", self.log_page)
        self.add_menu_item(nav_bar, "Консоль", "ui/icons/console.svg", self.console_page)
        self.add_menu_item(nav_bar, "Налаштування", "ui/icons/settings.svg", self.settings_page)

        nav_bar.currentRowChanged.connect(self.stacked_widget.setCurrentIndex)
        nav_bar.setCurrentRow(0)

    def add_menu_item(self, nav_bar, text, icon_path, widget):
        item = QListWidgetItem(QIcon(icon_path), text)
        item.setTextAlignment(Qt.AlignCenter)
        item.setSizeHint(QSize(0, 50))
        nav_bar.addItem(item)

        # If the widget is a placeholder, create a default page
        if not widget.layout():
            page = QWidget()
            layout = QVBoxLayout(page)
            label = QLabel(f"Сторінка '{text}'")
            label.setAlignment(Qt.AlignCenter)
            layout.addWidget(label)
            self.stacked_widget.addWidget(page)
        else:
            self.stacked_widget.addWidget(widget)


def log_uncaught_exceptions(ex_cls, ex, tb):
    logging.critical(''.join(traceback.format_exception(ex_cls, ex, tb)))

if __name__ == '__main__':
    sys.excepthook = log_uncaught_exceptions
    app = QApplication(sys.argv)

    config = ConfigManager()
    encryption_manager = None

    if not config.is_password_set():
        dialog = PasswordDialog(is_creating=True)
        if dialog.exec_() == QDialog.Accepted:
            password = dialog.get_password()
            if password:
                salt = generate_salt()
                config.set_password(password, salt)
                encryption_manager = EncryptionManager(password, salt)
    else:
        dialog = PasswordDialog()
        if dialog.exec_() == QDialog.Accepted:
            password = dialog.get_password()
            if config.verify_password(password):
                salt = config.get_salt()
                encryption_manager = EncryptionManager(password, salt)
            else:
                QMessageBox.critical(None, "Помилка", "Неправильний пароль.")

    if encryption_manager:
        db = Database(encryption_manager)
        window = MainWindow(db, config)
        window.show()
        sys.exit(app.exec_())
    else:
        logging.info("Вхід скасовано або невдалий. Застосунок закрито.")
        sys.exit(0)
