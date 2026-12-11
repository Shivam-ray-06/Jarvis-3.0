import threading
import sys
import os

# Ensure project root in sys.path
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)


def launch_hud(orchestrator=None):
    """Launches the futuristic Jarvis 3.0 Desktop Floating HUD."""
    try:
        import tkinter as tk
    except ImportError:
        print("[Jarvis HUD] Tkinter is not available in this Python environment.")
        return

    from jarvis.agents.orchestrator import OrchestratorAgent

    agent = orchestrator or OrchestratorAgent()

    root = tk.Tk()
    root.title("Jarvis 3.0 Desktop HUD")
    
    # Configure frameless floating window
    width, height = 760, 480
    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()
    x = int((screen_w - width) / 2)
    y = int((screen_h - height) / 3)  # Position slightly above center like Spotlight
    
    root.geometry(f"{width}x{height}+{x}+{y}")
    root.configure(bg="#0B0F19")
    root.attributes("-topmost", True)

    # Styling colors
    BG_DARK = "#0B0F19"
    CARD_BG = "#131B2E"
    ACCENT_CYAN = "#00F0FF"
    TEXT_WHITE = "#F0F6FC"
    TEXT_MUTED = "#8B949E"
    BORDER_COLOR = "#1F2E4D"

    # Outer border container
    container = tk.Frame(root, bg=BG_DARK, highlightbackground=ACCENT_CYAN, highlightthickness=1)
    container.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)

    # Top Header Bar
    header = tk.Frame(container, bg=BG_DARK, height=45)
    header.pack(fill=tk.X, padx=16, pady=(12, 6))

    title_label = tk.Label(
        header,
        text="JARVIS 3.0 // AI OPERATING SYSTEM",
        font=("Helvetica", 12, "bold"),
        fg=ACCENT_CYAN,
        bg=BG_DARK
    )
    title_label.pack(side=tk.LEFT)

    status_var = tk.StringVar(value="● ONLINE • STANDBY")
    status_label = tk.Label(
        header,
        textvariable=status_var,
        font=("Helvetica", 10),
        fg="#00E676",
        bg=BG_DARK
    )
    status_label.pack(side=tk.LEFT, padx=12)

    close_btn = tk.Label(
        header,
        text="✕",
        font=("Helvetica", 12, "bold"),
        fg=TEXT_MUTED,
        bg=BG_DARK,
        cursor="hand2"
    )
    close_btn.pack(side=tk.RIGHT)
    close_btn.bind("<Button-1>", lambda e: root.destroy())

    # Response Display Viewport
    response_frame = tk.Frame(container, bg=CARD_BG, highlightbackground=BORDER_COLOR, highlightthickness=1)
    response_frame.pack(fill=tk.BOTH, expand=True, padx=16, pady=8)

    response_text = tk.Text(
        response_frame,
        wrap=tk.WORD,
        bg=CARD_BG,
        fg=TEXT_WHITE,
        insertbackground=ACCENT_CYAN,
        font=("Menlo" if sys.platform == "darwin" else "Courier", 11),
        relief=tk.FLAT,
        padx=12,
        pady=10
    )
    response_text.pack(fill=tk.BOTH, expand=True)
    response_text.insert(tk.END, "Jarvis 3.0 initialized. Ready for voice or text directives.\nPress [Return] to submit, [Esc] to exit.")

    # Action / Controls Toolbar
    toolbar = tk.Frame(container, bg=BG_DARK)
    toolbar.pack(fill=tk.X, padx=16, pady=(0, 6))

    # Bottom Prompt Input Bar
    input_frame = tk.Frame(container, bg=CARD_BG, highlightbackground=ACCENT_CYAN, highlightthickness=1)
    input_frame.pack(fill=tk.X, padx=16, pady=(0, 16))

    prompt_entry = tk.Entry(
        input_frame,
        font=("Helvetica", 13),
        bg=CARD_BG,
        fg=TEXT_WHITE,
        insertbackground=ACCENT_CYAN,
        relief=tk.FLAT
    )
    prompt_entry.pack(fill=tk.X, expand=True, side=tk.LEFT, padx=12, pady=10)
    prompt_entry.focus_set()

    # Event handlers
    def set_status(msg: str, color: str = ACCENT_CYAN):
        status_var.set(msg)
        status_label.config(fg=color)

    def on_submit(event=None):
        query = prompt_entry.get().strip()
        if not query:
            return

        prompt_entry.delete(0, tk.END)
        response_text.delete(1.0, tk.END)
        response_text.insert(tk.END, f"User: {query}\n\nJarvis is thinking...\n")
        set_status("⚙ EXECUTING...", color="#FFD600")

        def _worker():
            try:
                res = agent.handle_input(query, speak_response=True)
                root.after(0, lambda q=query, r=res: _display_result(q, r))
            except Exception as exc:
                err_msg = str(exc)
                root.after(0, lambda em=err_msg: _display_error(em))

        threading.Thread(target=_worker, daemon=True).start()

    def _display_result(query: str, res: str):
        response_text.delete(1.0, tk.END)
        response_text.insert(tk.END, f"User: {query}\n\nJarvis:\n{res}")
        set_status("● ONLINE • STANDBY", color="#00E676")

    def _display_error(err: str):
        response_text.insert(tk.END, f"\nError: {err}\n")
        set_status("⚠ ERROR", color="#FF5252")

    def on_voice_click():
        set_status("🎙 LISTENING...", color="#00F0FF")
        response_text.delete(1.0, tk.END)
        response_text.insert(tk.END, "Listening for voice command...\n")

        def _voice_worker():
            try:
                text = agent.voice.listen_and_transcribe(duration=5)
                if text:
                    root.after(0, lambda t=text: prompt_entry.insert(0, t))
                    root.after(0, on_submit)
                else:
                    root.after(0, lambda: set_status("● ONLINE • STANDBY", color="#00E676"))
            except Exception as exc:
                err_msg = str(exc)
                root.after(0, lambda em=err_msg: _display_error(em))

        threading.Thread(target=_voice_worker, daemon=True).start()

    def on_vision_click():
        set_status("👁 ANALYZING SCREEN...", color="#00F0FF")
        response_text.delete(1.0, tk.END)
        response_text.insert(tk.END, "Capturing screen and analyzing active window...\n")

        def _vision_worker():
            try:
                analysis = agent.vision.analyze_screen("Describe what is currently visible on screen.")
                root.after(0, lambda a=analysis: _display_result("Analyze Screen", a))
            except Exception as exc:
                err_msg = str(exc)
                root.after(0, lambda em=err_msg: _display_error(em))

        threading.Thread(target=_vision_worker, daemon=True).start()

    # Toolbar Quick Buttons
    voice_btn = tk.Button(
        toolbar,
        text="🎙 Voice Command",
        bg=CARD_BG,
        fg=ACCENT_CYAN,
        relief=tk.FLAT,
        font=("Helvetica", 10, "bold"),
        padx=10,
        pady=3,
        command=on_voice_click
    )
    voice_btn.pack(side=tk.LEFT, padx=(0, 8))

    vision_btn = tk.Button(
        toolbar,
        text="👁 Screen Vision",
        bg=CARD_BG,
        fg=ACCENT_CYAN,
        relief=tk.FLAT,
        font=("Helvetica", 10, "bold"),
        padx=10,
        pady=3,
        command=on_vision_click
    )
    vision_btn.pack(side=tk.LEFT, padx=(0, 8))

    # Keyboard Bindings
    prompt_entry.bind("<Return>", on_submit)
    root.bind("<Escape>", lambda e: root.destroy())

    # Drag window functionality
    def start_drag(e):
        root._drag_x = e.x
        root._drag_y = e.y

    def on_drag(e):
        new_x = root.winfo_x() + (e.x - root._drag_x)
        new_y = root.winfo_y() + (e.y - root._drag_y)
        root.geometry(f"+{new_x}+{new_y}")

    header.bind("<Button-1>", start_drag)
    header.bind("<B1-Motion>", on_drag)

    root.mainloop()


if __name__ == "__main__":
    launch_hud()
