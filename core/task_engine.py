import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path
from urllib.parse import quote_plus


class TaskEngine:
    """Windows app launcher and dedicated YouTube browser controller."""

    APPS = {
        "Notepad": (("notepad",), ["notepad.exe"]),
        "Calculator": (("calculator", "calc"), ["calc.exe"]),
        "File Explorer": (("file explorer", "explorer", "file manager"), ["explorer.exe"]),
        "Paint": (("paint", "mspaint"), ["mspaint.exe"]),
        "Task Manager": (("task manager", "taskmgr"), ["taskmgr.exe"]),
    }

    WEBSITES = {
        "youtube": "https://www.youtube.com",
        "google": "https://www.google.com",
        "gmail": "https://mail.google.com",
        "github": "https://github.com",
    }

    ACTIONS = (
        "open", "launch", "start", "run",
        "khol", "kholo", "chalao", "shuru karo"
    )

    def _chrome_path(self):
        found = shutil.which("chrome")
        if found:
            return found

        candidates = [
            Path(os.environ.get("PROGRAMFILES", "")) / "Google/Chrome/Application/chrome.exe",
            Path(os.environ.get("PROGRAMFILES(X86)", "")) / "Google/Chrome/Application/chrome.exe",
            Path(os.environ.get("LOCALAPPDATA", "")) / "Google/Chrome/Application/chrome.exe",
        ]
        for candidate in candidates:
            if candidate.is_file():
                return str(candidate)
        return None

    def _open_url(self, url):
        chrome = self._chrome_path()
        try:
            if chrome:
                subprocess.Popen([chrome, url], shell=False)
                return "Opening in Google Chrome, Sir."
            webbrowser.open(url)
            return "Chrome not found. Opened in your default browser, Sir."
        except Exception as error:
            return f"Could not open the page: {error}"

    def _browser_command(self, action, query=""):
        service = Path(__file__).with_name("browser_service.py")
        if not service.exists():
            return "Browser service file is missing."

        payload = json.dumps({"action": action, "query": query}).encode("utf-8")
        request = urllib.request.Request(
            "http://127.0.0.1:8765/command",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        def send():
            with urllib.request.urlopen(request, timeout=50) as response:
                return json.loads(response.read().decode("utf-8"))

        try:
            return send().get("message", "Browser command completed.")
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            pass
        except Exception as error:
            return f"Browser service error: {error}"

        # Start the dedicated browser service if it is not running.
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            subprocess.Popen(
                [sys.executable, str(service)],
                cwd=str(service.parent.parent),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=flags
            )
        except Exception as error:
            return f"Could not start browser service: {error}"

        for _ in range(50):
            time.sleep(0.5)
            try:
                return send().get("message", "Browser command completed.")
            except Exception:
                continue

        return "Browser service did not start. Check Playwright installation."

    def execute(self, command):
        text = command.lower().strip()
        if not text:
            return None

        if text in ("pause", "pause video", "video pause"):
            return self._browser_command("pause")

        if text in ("resume", "resume video", "continue video", "play video"):
            return self._browser_command("resume")

        if text in ("next", "next video", "play next video", "skip video"):
            return self._browser_command("next")

        match = re.match(
            r"^(?:please\s+)?(?:play|bajao|chalao)\s+(.+)$",
            text
        )
        if match:
            query = match.group(1).strip()
            query = re.sub(r"\s+on\s+youtube$", "", query).strip()
            if query:
                return self._open_url("https://www.youtube.com/results?search_query=" + quote_plus(query))

        match = re.match(r"^(?:search\s+)?youtube(?:\s+for)?\s+(.+)$", text)
        if match:
            query = match.group(1).strip()
            return self._open_url(
                "https://www.youtube.com/results?search_query=" + quote_plus(query)
            )

        for name, url in self.WEBSITES.items():
            if text in (
                f"open {name}", f"launch {name}", f"start {name}",
                f"{name} kholo", f"{name} khol do"
            ):
                return self._open_url(url)

        if any(phrase in text for phrase in (
            "open chrome", "launch chrome", "start chrome",
            "google chrome kholo", "chrome kholo", "chrome chalao"
        )):
            chrome = self._chrome_path()
            if chrome:
                try:
                    subprocess.Popen([chrome], shell=False)
                    return "Opening Google Chrome, Sir."
                except Exception as error:
                    return f"Could not open Chrome: {error}"
            return "Google Chrome was not found on this PC, Sir."

        if any(action in text for action in self.ACTIONS):
            for app_name, (aliases, executable) in self.APPS.items():
                if any(alias in text for alias in aliases):
                    try:
                        subprocess.Popen(executable, shell=False)
                        return f"Opening {app_name}, Sir."
                    except FileNotFoundError:
                        return f"Sorry Sir, {app_name} was not found."
                    except Exception as error:
                        return f"Could not open {app_name}: {error}"

        return None


