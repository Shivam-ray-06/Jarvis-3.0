import time
import threading
import datetime
import os
import subprocess
import shutil
from typing import Optional, Dict, Any, Callable
from jarvis.core.config import settings


class SentinelDaemon:
    """Background autonomous daemon for proactive alerts, scheduled morning briefings, and system health."""

    def __init__(self, on_alert: Optional[Callable[[str, str], None]] = None, speak_fn: Optional[Callable[[str], None]] = None):
        self.enabled = settings.PROACTIVE_DAEMON_ENABLED
        self.briefing_time = settings.BRIEFING_TIME  # "HH:MM" e.g. "08:00"
        self.check_interval = settings.SENTINEL_CHECK_INTERVAL_SECONDS
        self.battery_threshold = settings.BATTERY_ALERT_THRESHOLD
        
        self.on_alert = on_alert
        self.speak_fn = speak_fn
        
        self._running = False
        self._thread = None
        self._last_briefing_date = None
        self._last_battery_alert_time = 0

    def start(self):
        """Starts the proactive sentinel daemon thread."""
        if not self.enabled or self._running:
            return

        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def stop(self):
        """Stops the daemon."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=1.0)
            self._thread = None

    def _run_loop(self):
        while self._running:
            try:
                self._check_scheduled_briefing()
                self._check_system_health()
            except Exception:
                pass
            
            # Sleep in 1-second chunks so stop() is responsive
            for _ in range(self.check_interval):
                if not self._running:
                    break
                time.sleep(1)

    def _check_scheduled_briefing(self):
        now = datetime.datetime.now()
        current_time_str = now.strftime("%H:%M")
        current_date_str = now.strftime("%Y-%m-%d")

        if current_time_str == self.briefing_time and self._last_briefing_date != current_date_str:
            self._last_briefing_date = current_date_str
            self.trigger_briefing()

    def trigger_briefing(self) -> str:
        """Compiles and announces the autonomous morning briefing."""
        now = datetime.datetime.now()
        date_str = now.strftime("%A, %B %d, %Y")
        time_str = now.strftime("%I:%M %p")

        # System battery check
        battery_info = self._get_battery_level()
        batt_text = f"Battery is at {battery_info}%" if battery_info is not None else "System is on AC power"

        # Check free disk space
        free_gb = self._get_free_disk_gb()

        briefing = (
            f"Good morning, sir. Today is {date_str}, currently {time_str}. "
            f"{batt_text}, with {free_gb:.1f} gigabytes of free disk space. "
            f"Jarvis is standing by and all operating systems are nominal."
        )

        if self.on_alert:
            self.on_alert("Jarvis Morning Briefing", briefing)
        else:
            self._send_macos_notification("Jarvis Morning Briefing", briefing)

        if self.speak_fn:
            self.speak_fn(briefing)

        return briefing

    def _check_system_health(self):
        # Battery alert
        battery = self._get_battery_level()
        if battery is not None and battery <= self.battery_threshold:
            now = time.time()
            if now - self._last_battery_alert_time > 1800:  # Alert at most once per 30 minutes
                self._last_battery_alert_time = now
                msg = f"Battery warning: Level has dropped to {battery}%. Please connect a charger."
                if self.on_alert:
                    self.on_alert("Jarvis Battery Alert", msg)
                else:
                    self._send_macos_notification("Jarvis Battery Alert", msg)
                if self.speak_fn:
                    self.speak_fn(f"Sir, battery is low at {battery} percent.")

    def _get_battery_level(self) -> Optional[int]:
        """Gets current battery percentage on macOS."""
        try:
            res = subprocess.run(
                ["pmset", "-g", "batt"],
                capture_output=True,
                text=True,
                timeout=3
            )
            import re
            match = re.search(r'(\d+)%', res.stdout)
            if match:
                return int(match.group(1))
        except Exception:
            pass
        return None

    def _get_free_disk_gb(self) -> float:
        """Returns free disk space on primary drive in gigabytes."""
        try:
            total, used, free = shutil.disk_usage(os.path.expanduser("~"))
            return free / (1024 ** 3)
        except Exception:
            return 0.0

    def _send_macos_notification(self, title: str, message: str):
        try:
            escaped_title = title.replace('"', '\\"')
            escaped_msg = message.replace('"', '\\"')
            subprocess.run([
                "osascript", "-e",
                f'display notification "{escaped_msg}" with title "{escaped_title}"'
            ], check=False)
        except Exception:
            pass

    def get_status(self) -> Dict[str, Any]:
        """Returns current sentinel health status."""
        return {
            "running": self._running,
            "briefing_time": self.briefing_time,
            "battery_level": self._get_battery_level(),
            "free_disk_gb": round(self._get_free_disk_gb(), 1),
            "last_briefing": self._last_briefing_date
        }
