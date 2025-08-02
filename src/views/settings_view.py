import logging
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QPushButton, QGroupBox, QFormLayout, QMessageBox, QDialog, QLineEdit, QLabel
from PyQt5.QtCore import Qt

from src.config_manager import ConfigManager
from src.encryption import EncryptionManager, generate_salt

class ChangePasswordDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Зміна майстер-пароля")
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        self.old_password = QLineEdit()
        self.old_password.setEchoMode(QLineEdit.Password)
        form_layout.addRow(QLabel("Старий пароль:"), self.old_password)

        self.new_password = QLineEdit()
        self.new_password.setEchoMode(QLineEdit.Password)
        form_layout.addRow(QLabel("Новий пароль:"), self.new_password)

        self.confirm_password = QLineEdit()
        self.confirm_password.setEchoMode(QLineEdit.Password)
        form_layout.addRow(QLabel("Підтвердіть новий пароль:"), self.confirm_password)

        layout.addLayout(form_layout)

        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        layout.addWidget(self.button_box)

        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)

    def get_passwords(self):
        return self.old_password.text(), self.new_password.text(), self.confirm_password.text()

class SettingsView(QWidget):
    def __init__(self, db, config):
        super().__init__()
        self.db = db
        self.config = config
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setAlignment(Qt.AlignTop)

        # Security Group
        security_group = QGroupBox("Безпека")
        security_layout = QFormLayout()
        
        self.change_password_btn = QPushButton("🔑 Змінити майстер-пароль")
        self.change_password_btn.clicked.connect(self.change_password)
        security_layout.addRow(self.change_password_btn)

        security_group.setLayout(security_layout)
        layout.addWidget(security_group)

    def change_password(self):
        dialog = ChangePasswordDialog()
        if not dialog.exec_():
            return

        old_pass, new_pass, confirm_pass = dialog.get_passwords()

        if not self.config.verify_password(old_pass):
            QMessageBox.critical(self, "Помилка", "Старий пароль невірний.")
            return

        if not new_pass or new_pass != confirm_pass:
            QMessageBox.critical(self, "Помилка", "Нові паролі не співпадають або порожні.")
            return

        try:
            # 1. Re-encrypt all data with the new password
            logging.info("Початок процесу зміни пароля. Перешифровую дані...")
            new_salt = generate_salt()
            new_encryption_manager = EncryptionManager(new_pass, new_salt)

            # Re-encrypt profiles, proxies, tasks
            self.db.encryption_manager = new_encryption_manager
            self.db.save_profiles()
            self.db.save_proxies()
            self.db.save_tasks()

            # 2. Update config with new password hash and salt
            self.config.set_password(new_pass, new_salt)
            logging.info("Дані успішно перешифровано. Пароль змінено.")
            QMessageBox.information(self, "Успіх", "Майстер-пароль успішно змінено.")

        except Exception as e:
            logging.critical(f"Критична помилка під час зміни пароля: {e}")
            QMessageBox.critical(self, "Критична помилка", f"Не вдалося змінити пароль. Дивіться app.log для деталей. {e}")
