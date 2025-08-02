from PyQt5.QtWidgets import QWidget, QVBoxLayout, QTextEdit
from PyQt5.QtGui import QFont

class LogView(QWidget):
    def __init__(self, log_handler):
        super().__init__()
        self.init_ui()
        log_handler.new_record.connect(self.append_log)

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)

        self.log_display = QTextEdit()
        self.log_display.setReadOnly(True)
        
        # Use a monospaced font for better log readability
        font = QFont("Consolas", 10)
        self.log_display.setFont(font)
        
        layout.addWidget(self.log_display)

    def append_log(self, message):
        self.log_display.append(message)
