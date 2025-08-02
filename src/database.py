import json
import os
import uuid
import logging
from .encryption import EncryptionManager

PROFILES_FILE = 'profiles.json'
PROXIES_FILE = 'proxies.json'
TASKS_FILE = 'tasks.json'

class Database:
    def __init__(self, encryption_manager):
        self.encryption_manager = encryption_manager
        self.profiles = self.load_data(PROFILES_FILE)
        self.proxies = self.load_data(PROXIES_FILE)
        self.tasks = self.load_data(TASKS_FILE)

    def load_data(self, file_path):
        if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
            return []
        try:
            with open(file_path, 'rb') as f:
                encrypted_data = f.read()
            decrypted_data = self.encryption_manager.decrypt(encrypted_data)
            return json.loads(decrypted_data)
        except Exception as e:
            logging.error(f"Не вдалося завантажити та розшифрувати {file_path}: {e}. Файл може бути пошкодженим або створеним з іншим паролем.")
            return []

    def save_data(self, data, file_path):
        try:
            json_data = json.dumps(data, indent=4).encode('utf-8')
            encrypted_data = self.encryption_manager.encrypt(json_data)
            with open(file_path, 'wb') as f:
                f.write(encrypted_data)
        except Exception as e:
            logging.error(f"Не вдалося зашифрувати та зберегти {file_path}: {e}")

    # Profile Methods
    def get_profiles(self):
        return self.profiles

    def save_profiles(self):
        self.save_data(self.profiles, PROFILES_FILE)

    def add_profile(self, profile_data):
        profile_data['id'] = str(uuid.uuid4())
        self.profiles.append(profile_data)
        self.save_profiles()

    def add_profiles_bulk(self, profiles_data):
        for profile in profiles_data:
            profile['id'] = str(uuid.uuid4())
            self.profiles.append(profile)
        self.save_profiles()

    def get_profiles(self):
        return self.profiles

    def update_profile(self, profile_id, updated_data):
        for i, profile in enumerate(self.profiles):
            if profile.get('id') == profile_id:
                self.profiles[i] = updated_data
                self.save_profiles()
                return True
        return False

    def delete_profile(self, profile_id):
        initial_len = len(self.profiles)
        self.profiles = [p for p in self.profiles if p.get('id') != profile_id]
        if len(self.profiles) < initial_len:
            self.save_profiles()
            return True
        return False

    # Proxy Methods
    def get_proxies(self):
        return self.proxies

    def save_proxies(self):
        self.save_data(self.proxies, PROXIES_FILE)

    def add_proxy(self, proxy_str):
        proxy_data = {
            'id': str(uuid.uuid4()),
            'value': proxy_str,
            'status': 'Не перевірено'
        }
        self.proxies.append(proxy_data)
        self.save_proxies()

    def add_proxies_bulk(self, proxies_list):
        for proxy_str in proxies_list:
            proxy_data = {
                'id': str(uuid.uuid4()),
                'value': proxy_str,
                'status': 'Не перевірено'
            }
            self.proxies.append(proxy_data)
        self.save_proxies()

    def update_proxy(self, proxy_id, updated_data):
        for i, proxy in enumerate(self.proxies):
            if proxy.get('id') == proxy_id:
                self.proxies[i] = updated_data
                self.save_proxies()
                return True
        return False

    def delete_proxy(self, proxy_id):
        initial_len = len(self.proxies)
        self.proxies = [p for p in self.proxies if p.get('id') != proxy_id]
        if len(self.proxies) < initial_len:
            self.save_proxies()
            return True
        return False

    # Task Methods
    def get_tasks(self):
        return self.tasks

    def save_tasks(self):
        self.save_data(self.tasks, TASKS_FILE)

    def add_task(self, task_data):
        task_data['id'] = str(uuid.uuid4())
        task_data['status'] = 'В очікуванні'
        self.tasks.append(task_data)
        self.save_tasks()
        return task_data['id']

    def update_task_status(self, task_id, status):
        for task in self.tasks:
            if task.get('id') == task_id:
                task['status'] = status
                self.save_tasks()
                break
