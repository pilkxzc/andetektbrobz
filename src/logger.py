import logging
from PyQt5.QtCore import QObject, pyqtSignal

class QtLogHandler(logging.Handler, QObject):
    new_record = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        QObject.__init__(self)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
        self.setFormatter(formatter)

    def emit(self, record):
        msg = self.format(record)
        self.new_record.emit(msg)

def setup_logger():
    handler = QtLogHandler()
    logging.basicConfig(level=logging.INFO,
                        handlers=[
                            logging.FileHandler('app.log'), # Also log to a file
                            handler
                        ])
    return handler
