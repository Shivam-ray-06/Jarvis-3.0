"""Agent modules for Jarvis 3.0."""
from jarvis.agents.orchestrator import OrchestratorAgent
from jarvis.agents.browser import BrowserAgent
from jarvis.agents.coder import CoderAgent
from jarvis.agents.document import DocumentAgent
from jarvis.agents.system import SystemActionAgent
from jarvis.agents.vision import VisionAgent
from jarvis.agents.voice import VoiceAgent

__all__ = [
    "OrchestratorAgent",
    "BrowserAgent",
    "CoderAgent",
    "DocumentAgent",
    "SystemActionAgent",
    "VisionAgent",
    "VoiceAgent",
]
