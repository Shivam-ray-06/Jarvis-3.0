import threading
from jarvis.agents.orchestrator import OrchestratorAgent
from jarvis.core.config import settings
from jarvis.ui.hud import launch_hud

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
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

    class DummyPanel:
        def __init__(self, content, **kwargs):
            self.content = content
        def __str__(self):
            return str(self.content)

    class DummyTable:
        def __init__(self, title="", **kwargs):
            self.title = title
            self.rows = []
        def add_column(self, *args, **kwargs):
            pass
        def add_row(self, *args):
            self.rows.append(" | ".join(str(a) for a in args))
        def __str__(self):
            return f"--- {self.title} ---\n" + "\n".join(self.rows)

    Panel = DummyPanel
    Table = DummyTable
    console = DummyConsole()


def display_banner():
    banner = (
        "[bold cyan]JARVIS 3.0 AI OPERATING SYSTEM[/bold cyan]\n"
        "[dim]Multimodal • Multi-Model Routing • ReAct Agent • Computer Use • Hands-Free Voice • Sentinel[/dim]\n\n"
        f"[green]• LLM Provider:[/green] [bold]{settings.LLM_PROVIDER}[/bold]  "
        f"[green]• Primary Model:[/green] [bold]{settings.PRIMARY_MODEL}[/bold]\n"
        f"[green]• Voice Output (TTS):[/green] [bold]{'Enabled' if settings.TTS_ENABLED else 'Disabled'}[/bold] ({settings.TTS_ENGINE})  "
        f"[green]• Docker Sandbox:[/green] [bold]{'Ready' if settings.DOCKER_SANDBOX_ENABLED else 'Disabled'}[/bold]\n\n"
        "[yellow]Quick Commands:[/yellow]\n"
        "  [cyan]/hud[/cyan]       - Launch Floating Glass Desktop HUD Overlay\n"
        "  [cyan]/listen[/cyan]    - Toggle Always-On Hands-Free Voice Listener\n"
        "  [cyan]/briefing[/cyan]  - Trigger Morning Briefing Aloud\n"
        "  [cyan]/daemon[/cyan]    - Inspect Sentinel Background Health Status\n"
        "  [cyan]/voice[/cyan]     - Record audio from microphone\n"
        "  [cyan]/tools[/cyan]     - List all registered agent tools\n"
        "  [cyan]exit[/cyan]       - Shutdown Jarvis\n"
    )
    console.print(Panel(banner, border_style="cyan"))


def main():
    display_banner()
    agent = OrchestratorAgent()
    console.print("[bold green]Jarvis 3.0 is online and standing by.[/bold green]\n")

    hands_free_active = False

    while True:
        try:
            user_input = console.input("[bold yellow]User:[/bold yellow] ")
            clean_input = user_input.strip()

            if not clean_input:
                continue

            lower_input = clean_input.lower()
            if lower_input in ['exit', 'quit']:
                console.print("[bold red]Shutting down Jarvis 3.0. Goodbye, sir.[/bold red]")
                agent.shutdown()
                break

            if lower_input == '/help':
                console.print(
                    "\n[bold cyan]Available Commands:[/bold cyan]\n"
                    "  [yellow]/hud[/yellow]          - Launch Floating Glass Desktop HUD Overlay\n"
                    "  [yellow]/listen[/yellow]       - Toggle Hands-Free continuous voice loop\n"
                    "  [yellow]/briefing[/yellow]     - Trigger Morning Briefing\n"
                    "  [yellow]/daemon[/yellow]       - View Sentinel background health status\n"
                    "  [yellow]/voice[/yellow]        - Record audio from microphone and execute command\n"
                    "  [yellow]/speak on|off[/yellow] - Toggle spoken audio responses\n"
                    "  [yellow]/tools[/yellow]        - List registered agent tools\n"
                    "  [yellow]/model <name>[/yellow]- Switch active LLM model\n"
                    "  [yellow]/clear[/yellow]        - Reset conversation history\n"
                    "  [yellow]exit[/yellow]          - Shutdown Jarvis\n"
                )
                continue

            if lower_input == '/hud':
                console.print("[cyan]Launching Jarvis 3.0 Floating Desktop HUD...[/cyan]")
                threading.Thread(target=launch_hud, args=(agent,), daemon=True).start()
                continue

            if lower_input == '/briefing':
                console.print("[cyan]Compiling and announcing morning briefing...[/cyan]")
                briefing_res = agent.daemon.trigger_briefing()
                console.print(f"[green]{briefing_res}[/green]")
                continue

            if lower_input == '/daemon':
                status = agent.daemon.get_status()
                table = Table(title="Jarvis Sentinel Background Health", border_style="cyan")
                table.add_column("Metric", style="bold green")
                table.add_column("Value", style="white")
                for k, v in status.items():
                    table.add_row(str(k), str(v))
                console.print(table)
                continue

            if lower_input == '/listen':
                hands_free_active = not hands_free_active
                if hands_free_active:
                    console.print("[green]Always-on hands-free voice listener [bold]ENABLED[/bold]. Listening for 'Hey Jarvis'...[/green]")
                    agent.voice.start_hands_free_loop(
                        on_command=lambda cmd: agent.handle_input(cmd, speak_response=True)
                    )
                else:
                    console.print("[yellow]Always-on hands-free voice listener [bold]DISABLED[/bold].[/yellow]")
                    agent.voice.stop_hands_free_loop()
                continue

            if lower_input == '/tools':
                table = Table(title="Jarvis 3.0 Registered Tools", border_style="cyan")
                table.add_column("Tool Name", style="bold green")
                table.add_column("Description", style="white")
                for tool in agent.tools:
                    fn = tool.get("function", {})
                    table.add_row(fn.get("name", ""), fn.get("description", ""))
                console.print(table)
                continue

            if lower_input == '/clear':
                agent.conversation_history = [{'role': 'system', 'content': agent.system_prompt}]
                console.print("[green]Conversation context cleared.[/green]")
                continue

            if lower_input.startswith('/speak'):
                parts = lower_input.split()
                if len(parts) > 1 and parts[1] == 'off':
                    settings.TTS_ENABLED = False
                    agent.voice.tts_enabled = False
                    console.print("[yellow]Voice output disabled.[/yellow]")
                else:
                    settings.TTS_ENABLED = True
                    agent.voice.tts_enabled = True
                    console.print("[green]Voice output enabled.[/green]")
                continue

            if lower_input.startswith('/model'):
                parts = clean_input.split(maxsplit=1)
                if len(parts) > 1:
                    new_model = parts[1].strip()
                    agent.llm.model_name = new_model
                    console.print(f"[green]Switched active model to: [bold]{new_model}[/bold][/green]")
                else:
                    console.print(f"[yellow]Current model: {agent.llm.model_name}[/yellow]")
                continue

            if lower_input == '/voice':
                console.print("[bold cyan]Listening for speech (VAD or 5 seconds)...[/bold cyan]")
                transcribed = agent.voice.listen_and_transcribe(duration=5)
                if transcribed and not transcribed.startswith("Error"):
                    console.print(f"[bold yellow]User (Voice):[/bold yellow] {transcribed}")
                    agent.handle_input(transcribed, speak_response=True)
                else:
                    console.print(f"[red]{transcribed or 'No speech detected.'}[/red]")
                continue

            # Standard user prompt execution
            agent.handle_input(clean_input)

        except KeyboardInterrupt:
            console.print("\n[bold red]Interrupted. Shutting down Jarvis.[/bold red]")
            agent.shutdown()
            break
        except Exception as e:
            console.print(f"[bold red]An error occurred: {e}[/bold red]")


if __name__ == "__main__":
    main()
