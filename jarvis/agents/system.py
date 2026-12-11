import subprocess
import sys
import re
from typing import Dict
from jarvis.core.config import settings


class SystemActionAgent:
    """Agent for controlling host OS actions, desktop automation, and native app control."""

    def __init__(self):
        self.retina_scale = settings.RETINA_SCALE

    def run_applescript(self, script: str, timeout: int = 15) -> str:
        """Executes an AppleScript command on macOS."""
        if sys.platform != "darwin":
            return "AppleScript is only supported on macOS."

        try:
            result = subprocess.run(
                ["osascript", "-e", script],
                capture_output=True,
                text=True,
                timeout=timeout
            )
            if result.returncode == 0:
                return result.stdout.strip() if result.stdout else "Script executed successfully."
            else:
                return f"AppleScript error: {result.stderr.strip()}"
        except subprocess.TimeoutExpired:
            return f"Error: AppleScript execution timed out after {timeout} seconds."
        except Exception as e:
            return f"Error executing AppleScript: {e}"

    def open_application(self, app_name: str) -> str:
        """Launches or brings a macOS application to the foreground."""
        escaped_name = app_name.replace('"', '\\"')
        script = f'tell application "{escaped_name}" to activate'
        res = self.run_applescript(script)
        if "error" not in res.lower():
            return f"Opened application: '{app_name}'."
        return res

    def show_notification(self, title: str, message: str) -> str:
        """Displays a native macOS desktop notification."""
        if sys.platform == "darwin":
            escaped_title = title.replace('"', '\\"')
            escaped_msg = message.replace('"', '\\"')
            script = f'display notification "{escaped_msg}" with title "{escaped_title}"'
            return self.run_applescript(script)
        return "Notifications currently supported on macOS."

    def get_system_info(self) -> str:
        """Returns current system status (battery, active app, date)."""
        if sys.platform != "darwin":
            return f"Platform: {sys.platform}"

        script = '''
        set activeApp to name of application (path to frontmost application as text)
        return "Active App: " & activeApp
        '''
        active_app = self.run_applescript(script)
        
        # Battery query
        battery_script = "do shell script \"pmset -g batt | grep -Eo '[0-9]+%'\""
        battery_res = self.run_applescript(battery_script)
        battery_str = f"Battery: {battery_res}" if "%" in battery_res else "Battery: AC / Not Available"

        return f"System Info:\n- OS: macOS\n- {active_app}\n- {battery_str}"

    def get_screen_dimensions(self) -> Dict[str, int]:
        """Gets logical desktop width and height with safe fallbacks."""
        # Attempt PyAutoGUI first if available
        try:
            import importlib
            pyautogui = importlib.import_module("pyautogui")
            size = pyautogui.size()
            if size and size[0] > 0 and size[1] > 0:
                return {"width": int(size[0]), "height": int(size[1])}
        except Exception:
            pass

        # AppleScript query
        script = 'tell application "Finder" to get bounds of window of desktop'
        output = self.run_applescript(script)
        if "error" not in output.lower():
            numbers = [int(n.strip()) for n in re.findall(r'\d+', output)]
            if len(numbers) >= 4:
                w = numbers[2] - numbers[0]
                h = numbers[3] - numbers[1]
                if w > 0 and h > 0:
                    return {"width": w, "height": h}

        return {"width": 1440, "height": 900}

    def click(self, x: int, y: int) -> str:
        """Clicks at a specific screen coordinate (with native macOS fallback)."""
        # Attempt PyAutoGUI first
        try:
            import importlib
            pyautogui = importlib.import_module("pyautogui")
            pyautogui.click(x, y)
            return f"Clicked at coordinates ({x}, {y}) via PyAutoGUI."
        except Exception:
            pass

        # Native AppleScript System Events fallback
        script = f'''
        tell application "System Events"
            click at {{{x}, {y}}}
        end tell
        '''
        res = self.run_applescript(script)
        if "error" not in res.lower():
            return f"Clicked at coordinates ({x}, {y}) via macOS System Events."
        return f"Clicked at ({x}, {y}) (Result: {res})"

    def type_text(self, text: str, press_enter: bool = False) -> str:
        """Types text using keyboard emulation (with native macOS fallback)."""
        # Attempt PyAutoGUI first
        try:
            import importlib
            pyautogui = importlib.import_module("pyautogui")
            pyautogui.write(text, interval=0.02)
            if press_enter:
                pyautogui.press('enter')
            return f"Typed text successfully ({len(text)} chars)."
        except Exception:
            pass

        # Native AppleScript fallback
        escaped = text.replace('\\', '\\\\').replace('"', '\\"')
        script = f'''
        tell application "System Events"
            keystroke "{escaped}"
        '''
        if press_enter:
            script += '\n    key code 36\n'
        script += 'end tell'
        return self.run_applescript(script)

    def press_key(self, key_name: str) -> str:
        """Presses a special keyboard key (e.g. enter, space, escape, tab)."""
        key_codes = {
            "enter": 36, "return": 36,
            "tab": 48,
            "space": 49,
            "escape": 53, "esc": 53,
            "left": 123, "right": 124, "down": 125, "up": 126
        }
        code = key_codes.get(key_name.lower())
        if code:
            script = f'tell application "System Events" to key code {code}'
            return self.run_applescript(script)
        else:
            return self.type_text(key_name)

    def scroll(self, direction: str = "down", amount: int = 5) -> str:
        """Scrolls the active window."""
        clicks = -amount if direction.lower() == "down" else amount
        try:
            import importlib
            pyautogui = importlib.import_module("pyautogui")
            pyautogui.scroll(clicks)
            return f"Scrolled {direction} by {amount} units."
        except Exception:
            # Fallback arrow keys
            key = "down" if direction.lower() == "down" else "up"
            for _ in range(min(amount, 10)):
                self.press_key(key)
            return f"Scrolled {direction} via navigation keys."
