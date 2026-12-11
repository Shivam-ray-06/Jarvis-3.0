import base64
import os
import subprocess
import tempfile
import sys
import json
import re
from typing import Optional, Dict
try:
    from jarvis.core.llm import LLMClient
    from jarvis.core.config import settings
except (ImportError, ValueError):
    from ..core.llm import LLMClient
    from ..core.config import settings


class VisionAgent:
    """Agent for analyzing the screen, grounding UI elements, and enabling visual computer use."""
    
    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or settings.VISION_MODEL
        self.llm = LLMClient(model_name=self.model_name)
        self.retina_scale = settings.RETINA_SCALE
        
    def capture_screen_base64(self) -> str:
        """Takes a screenshot of the primary screen and returns it as a base64 encoded JPEG."""
        temp_img = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False)
        temp_img_path = temp_img.name
        temp_img.close()

        try:
            if sys.platform == "darwin":
                # High-speed native macOS screen capture
                subprocess.run(["screencapture", "-x", "-t", "jpg", temp_img_path], check=True)
            else:
                import importlib
                pyautogui = importlib.import_module("pyautogui")
                screenshot = pyautogui.screenshot()
                screenshot.save(temp_img_path, format="JPEG")

            with open(temp_img_path, "rb") as f:
                encoded = base64.b64encode(f.read()).decode("utf-8")
            return encoded
        finally:
            if os.path.exists(temp_img_path):
                os.remove(temp_img_path)

    def analyze_screen(self, prompt: str = "Describe what is on the screen and identify any UI elements.") -> str:
        """Captures the screen and asks the vision model to analyze it."""
        try:
            b64_img = self.capture_screen_base64()
            messages = [
                {
                    "role": "user",
                    "content": prompt,
                    "images": [b64_img]
                }
            ]
            response = self.llm.chat(messages, stream=False)
            return response.get("content", "No response from vision model.")
        except Exception as e:
            return f"Error analyzing screen: {e}"

    def locate_ui_element(self, element_description: str) -> Optional[Dict[str, int]]:
        """Uses vision model to locate pixel coordinates of a specified UI element on the screen."""
        prompt = (
            f"You are a computer vision UI locator. Examine this screenshot and locate the: '{element_description}'.\n"
            "Return ONLY a JSON object with the estimated center pixel coordinates like this:\n"
            '{"x": 450, "y": 320}\n'
            "If you cannot locate the element with certainty, return: {\"error\": \"Element not found\"}"
        )
        try:
            b64_img = self.capture_screen_base64()
            messages = [
                {
                    "role": "user",
                    "content": prompt,
                    "images": [b64_img]
                }
            ]
            response = self.llm.chat(messages, stream=False)
            content = response.get("content", "")
            
            # Extract JSON block
            json_match = re.search(r'\{[^{}]*\}', content)
            if json_match:
                data = json.loads(json_match.group(0))
                if "x" in data and "y" in data:
                    raw_x = int(data["x"])
                    raw_y = int(data["y"])
                    # Apply Retina scaling if needed
                    logical_x = int(raw_x / self.retina_scale) if sys.platform == "darwin" and self.retina_scale > 1.0 else raw_x
                    logical_y = int(raw_y / self.retina_scale) if sys.platform == "darwin" and self.retina_scale > 1.0 else raw_y
                    return {"x": logical_x, "y": logical_y, "raw_x": raw_x, "raw_y": raw_y}
            return None
        except Exception:
            return None
