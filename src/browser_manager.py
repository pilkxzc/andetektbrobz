import asyncio
import os
import json
import logging
from playwright.async_api import async_playwright
from src.active_browser_registry import browser_registry

class BrowserManager:
    def __init__(self, profile_data):
        self.profile_data = profile_data
        self.profile_id = profile_data.get('id')
        self.profile_path = os.path.join('profiles', self.profile_id)
        os.makedirs(self.profile_path, exist_ok=True)
        self.playwright = None

        # Load fingerprinting script
        try:
            with open(os.path.join('src', 'js', 'fingerprint_spoof.js'), 'r') as f:
                self.fingerprint_script_template = f.read()
        except FileNotFoundError:
            self.fingerprint_script_template = ''

    def get_launch_options(self):
        fp = self.profile_data.get('fingerprint', {})
        proxy_str = self.profile_data.get('proxy')

        proxy_config = None
        if proxy_str:
            parts = proxy_str.split(':')
            if len(parts) >= 2:
                server = f"{parts[0]}:{parts[1]}"
                username = parts[2] if len(parts) > 2 else None
                password = parts[3] if len(parts) > 3 else None
                proxy_config = {
                    'server': server,
                    'username': username,
                    'password': password
                }
        
        return {
            "user_agent": fp.get('userAgent'),
            "locale": fp.get('language'),
            "timezone_id": fp.get('timezone'),
            "viewport": fp.get('viewport'),
            "proxy": proxy_config,
            "args": [
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-infobars',
                '--disable-blink-features=AutomationControlled',
                '--disable-features=IsOOBE,MetricsReporting',
                '--webrtc-ip-handling-policy=disable-non-proxied-udp'
            ]
        }

    async def launch_browser(self):
        fp = self.profile_data.get('fingerprint', {})
        proxy_str = self.profile_data.get('proxy')

        proxy_config = None
        if proxy_str:
            parts = proxy_str.split(':')
            if len(parts) >= 2:
                server = f"{parts[0]}:{parts[1]}"
                username = parts[2] if len(parts) > 2 else None
                password = parts[3] if len(parts) > 3 else None
                proxy_config = {
                    'server': server,
                    'username': username,
                    'password': password
                }

        # Prepare spoofing script
        spoof_data = {
            'webgl_vendor': fp.get('webgl_vendor'),
            'webgl_renderer': fp.get('webgl_renderer'),
        }
        fingerprint_script = self.fingerprint_script_template.replace('/*{{SPOOF_DATA}}*/{}', json.dumps(spoof_data) or '{}')

        self.playwright = await async_playwright().start()
        context = await self.playwright.chromium.launch_persistent_context(
            self.profile_path,
            headless=False,
            ignore_default_args=["--enable-automation"],
            **self.get_launch_options()
        )
        
        await context.add_init_script(fingerprint_script)

        page = await context.new_page()
        profile_name = self.profile_data.get('name')
        browser_registry.register(self.profile_id, profile_name, page, context)
        logging.info(f"Браузер для профілю '{profile_name}' зареєстровано.")

        page.on('close', lambda: browser_registry.unregister(self.profile_id))
        context.on('close', lambda: browser_registry.unregister(self.profile_id))

        await page.goto('https://browserleaks.com/canvas')
        logging.info(f"Браузер запущено для профілю: {profile_name}")

        # Keep the browser open until the user closes it.
        # The loop will keep running because of the persistent context.
        # We can add a handler for when the page/context is closed.
        # This is a handler that will be called when the page is closed.
        closed_event = asyncio.Event()
        page.on('close', lambda: closed_event.set())

        # Wait here until the 'close' event is fired.
        await closed_event.wait()

        logging.info(f"Браузер для профілю '{profile_name}' було закрито користувачем.")
        browser_registry.unregister(self.profile_id)
        await self.playwright.stop()

def run_in_async_loop(coro):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(coro)
    loop.close()
