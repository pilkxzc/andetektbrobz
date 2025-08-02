# Anti-Detect Browser

This is a custom anti-detect browser built with Python and PyQt5 for managing multiple unique browsing sessions with custom fingerprints and automating tasks on social media platforms.

## Features

- **Profile Management**: Create, edit, and manage isolated browser profiles.
- **Fingerprint Spoofing**: Customize User-Agent, WebGL, Canvas, and more.
- **Proxy Manager**: Integrated support for HTTP/SOCKS5 proxies.
- **Task Automation**: Automate actions on platforms like X (Twitter).
- **Secure Storage**: Encrypted storage for profiles and session data.

## Installation

1. Clone the repository:
   ```bash
   git clone <repository-url>
   ```
2. Create a virtual environment:
   ```bash
   python -m venv venv
   ```
3. Activate the virtual environment:
   - On Windows:
     ```bash
     .\venv\Scripts\activate
     ```
   - On macOS/Linux:
     ```bash
     source venv/bin/activate
     ```
4. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```
5. Install Playwright browsers:
    ```bash
    playwright install
    ```

## Usage

Run the application:
```bash
python main.py
```
