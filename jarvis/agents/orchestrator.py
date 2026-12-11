import sys
import os
from typing import List, Dict, Any, Optional

# Ensure workspace root is in sys.path
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

try:
    from jarvis.core.llm import LLMClient
    from jarvis.core.config import settings
    from jarvis.agents.browser import BrowserAgent
    from jarvis.agents.coder import CoderAgent
    from jarvis.agents.document import DocumentAgent
    from jarvis.agents.system import SystemActionAgent
    from jarvis.agents.vision import VisionAgent
    from jarvis.agents.voice import VoiceAgent
    from jarvis.core.memory import MemoryManager
    from jarvis.core.daemon import SentinelDaemon
except (ImportError, ValueError):
    from ..core.llm import LLMClient
    from ..core.config import settings
    from .browser import BrowserAgent
    from .coder import CoderAgent
    from .document import DocumentAgent
    from .system import SystemActionAgent
    from .vision import VisionAgent
    from .voice import VoiceAgent
    from ..core.memory import MemoryManager
    from ..core.daemon import SentinelDaemon

try:
    from rich.console import Console
    console = Console()
except ImportError:
    import re

    class DummyConsole:
        def print(self, *args, **kwargs):
            cleaned = [re.sub(r'\[/?[a-zA-Z0-9_\s#=]+\]', '', str(a)) for a in args]
            print(*cleaned)

        def input(self, prompt=""):
            clean_prompt = re.sub(r'\[/?[a-zA-Z0-9_\s#=]+\]', '', str(prompt))
            return input(clean_prompt)

    console = DummyConsole()


class OrchestratorAgent:
    """The central intelligence of Jarvis 3.0.
    
    Coordinates tool execution, ReAct loops, multi-tiered memory, 
    and multimodal input/output.
    """

    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or settings.PRIMARY_MODEL
        self.llm = LLMClient(model_name=self.model_name)
        
        # Sub-agents
        self.browser = BrowserAgent()
        self.coder = CoderAgent()
        self.document = DocumentAgent()
        self.system = SystemActionAgent()
        self.vision = VisionAgent()
        self.voice = VoiceAgent()
        
        # Memory
        self.memory = MemoryManager()
        
        # Background Sentinel Daemon
        self.daemon = SentinelDaemon(
            on_alert=lambda title, msg: self.system.show_notification(title, msg),
            speak_fn=lambda txt: self.voice.speak(txt, async_mode=True)
        )
        self.daemon.start()

        self.system_prompt = (
            "You are Jarvis 3.0, a state-of-the-art AI Operating System. "
            "You have full desktop and web capabilities via tools: execute code (in Docker sandbox or locally), "
            "read/write files, search the web, fetch pages, analyze PDFs, control macOS apps and keyboard/mouse, "
            "capture and visually ground UI elements on screen, trigger morning briefings, and speak out loud. "
            "Rules:\n"
            "1. When asked for current information, use 'search_web' or 'fetch_page_content'.\n"
            "2. When interacting with files, use 'read_file' or 'write_file'.\n"
            "3. When operating the GUI, you can open apps, locate and click visual elements, or click exact coordinates.\n"
            "4. Be concise, intelligent, precise, and proactive in accomplishing the user's goals."
        )
        
        self.conversation_history: List[Dict[str, Any]] = [
            {'role': 'system', 'content': self.system_prompt}
        ]
        
        self._init_tools()

    def _init_tools(self):
        """Registers the full suite of multimodal and OS tools."""
        self.tools = [
            {
                "type": "function",
                "function": {
                    "name": "search_web",
                    "description": "Searches the live web via DuckDuckGo for real-time information, news, or technical documentation.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "The search query keywords."}
                        },
                        "required": ["query"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "fetch_page_content",
                    "description": "Navigates to a specific URL and returns its clean textual content.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "url": {"type": "string", "description": "The full HTTP/HTTPS URL to fetch."}
                        },
                        "required": ["url"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "execute_python_code",
                    "description": "Executes Python code in a secure Docker sandbox (or isolated local subprocess) and returns stdout/stderr.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "code": {"type": "string", "description": "The Python code to execute."}
                        },
                        "required": ["code"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "read_file",
                    "description": "Reads contents from a local file on the filesystem.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "file_path": {"type": "string", "description": "Path to the file."}
                        },
                        "required": ["file_path"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "write_file",
                    "description": "Writes or overwrites content to a local file on the filesystem.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "file_path": {"type": "string", "description": "Path to the file."},
                            "content": {"type": "string", "description": "Text content to write."}
                        },
                        "required": ["file_path", "content"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "list_files",
                    "description": "Lists files and subdirectories in a given directory.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "directory": {"type": "string", "description": "Directory path (defaults to current dir '.')."}
                        }
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "extract_text_from_pdf",
                    "description": "Extracts text from a local PDF document with page chunking.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "file_path": {"type": "string", "description": "Path to the PDF file."}
                        },
                        "required": ["file_path"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "open_application",
                    "description": "Launches or switches to a desktop application (e.g. 'Spotify', 'Finder', 'Google Chrome', 'Mail').",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "app_name": {"type": "string", "description": "Name of the application."}
                        },
                        "required": ["app_name"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "click_screen",
                    "description": "Clicks at specific logical screen coordinates (x, y).",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "x": {"type": "integer", "description": "Horizontal pixel coordinate."},
                            "y": {"type": "integer", "description": "Vertical pixel coordinate."}
                        },
                        "required": ["x", "y"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "type_on_screen",
                    "description": "Types text into the currently active window or input field.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "text": {"type": "string", "description": "Text to type."},
                            "press_enter": {"type": "boolean", "description": "Whether to press enter key after typing."}
                        },
                        "required": ["text"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "scroll_screen",
                    "description": "Scrolls the active window up or down.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "direction": {"type": "string", "enum": ["up", "down"], "description": "Scroll direction."},
                            "amount": {"type": "integer", "description": "Number of scroll clicks/units."}
                        },
                        "required": ["direction"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "locate_and_click_element",
                    "description": "Uses screen vision to visually locate a UI button or text field and clicks it.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "element_description": {"type": "string", "description": "Description of the UI element (e.g. 'search bar', 'blue submit button')."}
                        },
                        "required": ["element_description"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "run_applescript",
                    "description": "Executes an AppleScript command on macOS to control apps, volume, settings, etc.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "script": {"type": "string", "description": "The AppleScript command string."}
                        },
                        "required": ["script"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "show_notification",
                    "description": "Shows a native desktop notification.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string", "description": "Notification title."},
                            "message": {"type": "string", "description": "Notification body message."}
                        },
                        "required": ["title", "message"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_system_info",
                    "description": "Gets current OS, battery level, and active application info.",
                    "parameters": {
                        "type": "object",
                        "properties": {}
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "analyze_screen",
                    "description": "Takes a screenshot of the primary screen and analyzes it with a vision model.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "prompt": {"type": "string", "description": "The question or task regarding the screen."}
                        },
                        "required": ["prompt"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "trigger_morning_briefing",
                    "description": "Compiles and speaks the autonomous morning briefing (weather, date, system health).",
                    "parameters": {
                        "type": "object",
                        "properties": {}
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "speak_aloud",
                    "description": "Speaks a message out loud to the user using Text-to-Speech (TTS).",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "text": {"type": "string", "description": "The text to speak."}
                        },
                        "required": ["text"]
                    }
                }
            }
        ]

    def _execute_tool(self, name: str, args: Dict[str, Any]) -> str:
        """Dispatches tool execution to the appropriate agent."""
        try:
            if name == "search_web":
                return self.browser.search_web(args.get("query", ""))
            elif name == "fetch_page_content":
                return self.browser.fetch_page_content(args.get("url", ""))
            elif name == "execute_python_code":
                return self.coder.execute_python_code(args.get("code", ""))
            elif name == "read_file":
                return self.coder.read_file(args.get("file_path", ""))
            elif name == "write_file":
                return self.coder.write_file(args.get("file_path", ""), args.get("content", ""))
            elif name == "list_files":
                return self.coder.list_files(args.get("directory", "."))
            elif name == "extract_text_from_pdf":
                return self.document.extract_text_from_pdf(args.get("file_path", ""))
            elif name == "open_application":
                return self.system.open_application(args.get("app_name", ""))
            elif name == "click_screen":
                return self.system.click(args.get("x", 0), args.get("y", 0))
            elif name == "type_on_screen":
                return self.system.type_text(args.get("text", ""), press_enter=args.get("press_enter", False))
            elif name == "scroll_screen":
                return self.system.scroll(direction=args.get("direction", "down"), amount=args.get("amount", 5))
            elif name == "locate_and_click_element":
                coords = self.vision.locate_ui_element(args.get("element_description", ""))
                if coords and "x" in coords and "y" in coords:
                    click_res = self.system.click(coords["x"], coords["y"])
                    return f"Located '{args.get('element_description')}' at ({coords['x']}, {coords['y']}). {click_res}"
                return f"Could not visually locate '{args.get('element_description')}' on screen."
            elif name == "run_applescript":
                return self.system.run_applescript(args.get("script", ""))
            elif name == "show_notification":
                return self.system.show_notification(args.get("title", "Jarvis"), args.get("message", ""))
            elif name == "get_system_info":
                return self.system.get_system_info()
            elif name == "analyze_screen":
                return self.vision.analyze_screen(args.get("prompt", "Describe what is on screen."))
            elif name == "trigger_morning_briefing":
                return self.daemon.trigger_briefing()
            elif name == "speak_aloud":
                self.voice.speak(args.get("text", ""))
                return "Spoke message out loud."
            else:
                return f"Error: Unknown tool '{name}'."
        except Exception as e:
            return f"Error executing tool '{name}': {e}"

    def _prune_conversation(self):
        """Keeps conversation within token bounds by retaining system prompt + recent N turns."""
        max_messages = settings.MAX_CONVERSATION_TURNS * 2 + 1
        if len(self.conversation_history) > max_messages:
            system_msg = self.conversation_history[0]
            recent = self.conversation_history[-(max_messages - 1):]
            self.conversation_history = [system_msg] + recent

    def handle_input(self, user_input: str, speak_response: bool = False) -> str:
        """Processes user input using a multi-step ReAct loop."""
        memories = self.memory.retrieve(user_input, n_results=2)
        if memories:
            memory_block = "\n".join([f"- {m}" for m in memories])
            augmented_input = f"[Context from Memory]:\n{memory_block}\n\n[User Input]:\n{user_input}"
        else:
            augmented_input = user_input

        self.conversation_history.append({'role': 'user', 'content': augmented_input})
        self._prune_conversation()

        console.print("\n[bold cyan]Jarvis:[/bold cyan] ", end="")

        max_iterations = 6
        final_text = ""

        for iteration in range(max_iterations):
            response = self.llm.chat(self.conversation_history, tools=self.tools, stream=False)

            tool_calls = response.get("tool_calls")
            if tool_calls:
                self.conversation_history.append(response)
                for tc in tool_calls:
                    fn = tc.get("function", {})
                    fn_name = fn.get("name", "")
                    fn_args = fn.get("arguments", {})
                    
                    console.print(f"\n[dim italic]⚙ Action: {fn_name}({fn_args})...[/dim italic]", end="")
                    tool_result = self._execute_tool(fn_name, fn_args)
                    
                    self.conversation_history.append({
                        "role": "tool",
                        "content": str(tool_result),
                        "name": fn_name,
                        "tool_call_id": tc.get("id", f"call_{fn_name}")
                    })
                continue

            final_text = response.get("content", "")
            console.print(final_text)
            self.conversation_history.append(response)

            if final_text:
                self.memory.store(user_input, final_text)

            if speak_response or (settings.TTS_ENABLED and len(final_text) < 400):
                self.voice.speak(final_text, async_mode=True)

            break

        return final_text

    def shutdown(self):
        """Cleans up background listeners, daemons, and processes."""
        if hasattr(self, 'daemon') and self.daemon:
            self.daemon.stop()
        if hasattr(self, 'voice') and self.voice:
            self.voice.stop_speaking()
            self.voice.stop_hands_free_loop()
