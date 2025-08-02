import threading

class ActiveBrowserRegistry:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(ActiveBrowserRegistry, cls).__new__(cls)
                # {profile_id: {'page': page, 'context': context, 'profile_name': name}}
                cls._instance.active_browsers = {}
        return cls._instance

    def register(self, profile_id, profile_name, page, context):
        self.active_browsers[profile_id] = {
            'page': page, 
            'context': context, 
            'profile_name': profile_name
        }

    def unregister(self, profile_id):
        if profile_id in self.active_browsers:
            del self.active_browsers[profile_id]

    def get_page(self, profile_id):
        browser_info = self.active_browsers.get(profile_id)
        return browser_info['page'] if browser_info else None

    def get_active_sessions(self):
        """Returns a dict of {profile_id: profile_name}"""
        return {pid: b['profile_name'] for pid, b in self.active_browsers.items()}

# Singleton instance
browser_registry = ActiveBrowserRegistry()
