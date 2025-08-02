import configparser
import hashlib
import os

CONFIG_FILE = 'config.ini'

class ConfigManager:
    def __init__(self):
        self.config = configparser.ConfigParser()
        if os.path.exists(CONFIG_FILE):
            self.config.read(CONFIG_FILE)

    def is_password_set(self):
        return 'Credentials' in self.config and 'PasswordHash' in self.config['Credentials']

    def get_salt(self):
        return bytes.fromhex(self.config['Credentials']['Salt'])

    def set_password(self, password: str, salt: bytes):
        password_hash = hashlib.sha256(password.encode() + salt).hexdigest()
        if 'Credentials' not in self.config:
            self.config['Credentials'] = {}
        self.config['Credentials']['PasswordHash'] = password_hash
        self.config['Credentials']['Salt'] = salt.hex()
        self._save()

    def verify_password(self, password: str):
        if not self.is_password_set():
            return False
        salt = self.get_salt()
        stored_hash = self.config['Credentials']['PasswordHash']
        input_hash = hashlib.sha256(password.encode() + salt).hexdigest()
        return input_hash == stored_hash

    def _save(self):
        with open(CONFIG_FILE, 'w') as configfile:
            self.config.write(configfile)
