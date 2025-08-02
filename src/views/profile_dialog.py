from PyQt5.QtWidgets import QDialog, QVBoxLayout, QLineEdit, QDialogButtonBox, QFormLayout, QLabel, QGroupBox, QGridLayout
from fake_useragent import UserAgent
import uuid
import logging

class ProfileDialog(QDialog):
    def __init__(self, profile_data=None):
        super().__init__()

        self.profile_data = profile_data if profile_data else {}
        self.is_edit = bool(profile_data)

        self.setWindowTitle("Створити новий профіль" if not self.is_edit else f"Редагувати профіль: {self.profile_data.get('name')}")
        self.setMinimumWidth(500)

        # --- Create UI Elements ---
        layout = QVBoxLayout(self)
        form_layout = QFormLayout()
        fp = self.profile_data.get('fingerprint', {})

        self.name_input = QLineEdit()
        self.proxy_input = QLineEdit()
        self.user_agent_input = QLineEdit()
        self.language_input = QLineEdit()
        self.timezone_input = QLineEdit()
        self.resolution_input = QLineEdit()
        self.webgl_vendor_input = QLineEdit()
        self.webgl_renderer_input = QLineEdit()

        form_layout.addRow(QLabel("Назва профілю:"), self.name_input)
        form_layout.addRow(QLabel("Проксі (ip:port:login:pass):"), self.proxy_input)
        form_layout.addRow(QLabel("User-Agent:"), self.user_agent_input)
        form_layout.addRow(QLabel("Мова (напр. en-US,en):"), self.language_input)
        form_layout.addRow(QLabel("Часова зона (напр. Europe/Kiev):"), self.timezone_input)
        form_layout.addRow(QLabel("Роздільна здатність (WxH):"), self.resolution_input)
        form_layout.addRow(QLabel("WebGL Vendor:"), self.webgl_vendor_input)
        form_layout.addRow(QLabel("WebGL Renderer:"), self.webgl_renderer_input)

        layout.addLayout(form_layout)

        # --- Populate Fields ---
        if self.is_edit:
            self.load_data()
        else:
            self.generate_and_set_defaults()

        # --- Dialog Buttons ---
        self.button_box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        layout.addWidget(self.button_box)

    def load_data(self):
        fp = self.profile_data.get('fingerprint', {})
        self.name_input.setText(self.profile_data.get('name', ''))
        self.proxy_input.setText(self.profile_data.get('proxy', ''))
        self.user_agent_input.setText(fp.get('userAgent', ''))
        self.language_input.setText(fp.get('language', 'en-US,en'))
        self.timezone_input.setText(fp.get('timezone', 'Europe/Kiev'))
        self.resolution_input.setText(fp.get('resolution', '1920x1080'))
        self.webgl_vendor_input.setText(fp.get('webgl_vendor', 'Intel Inc.'))
        self.webgl_renderer_input.setText(fp.get('webgl_renderer', 'Intel Iris OpenGL Engine'))

    def generate_and_set_defaults(self):
        try:
            ua = UserAgent()
            self.user_agent_input.setText(ua.random)
        except Exception as e:
            logging.warning(f"Could not generate User-Agent, using default: {e}")
            self.user_agent_input.setText("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/108.0.0.0 Safari/537.36")
        
        self.language_input.setText('en-US,en')
        self.timezone_input.setText('Europe/Kiev')
        self.resolution_input.setText('1920x1080')
        self.webgl_vendor_input.setText('Intel Inc.')
        self.webgl_renderer_input.setText('Intel Iris OpenGL Engine')

    def get_data(self):
        profile_id = self.profile_data.get('id', str(uuid.uuid4()))
        resolution = self.resolution_input.text().split('x')
        width = int(resolution[0]) if len(resolution) > 0 else 1920
        height = int(resolution[1]) if len(resolution) > 1 else 1080

        return {
            'id': profile_id,
            'name': self.name_input.text(),
            'proxy': self.proxy_input.text(),
            'fingerprint': {
                'userAgent': self.user_agent_input.text(),
                'language': self.language_input.text(),
                'timezone': self.timezone_input.text(),
                'resolution': self.resolution_input.text(),
                'viewport': {'width': width, 'height': height},
                'webgl_vendor': self.webgl_vendor_input.text(),
                'webgl_renderer': self.webgl_renderer_input.text(),
            },
            'status': self.profile_data.get('status', 'Новий'),
            'last_activity': self.profile_data.get('last_activity', 'Ніколи')
        }
