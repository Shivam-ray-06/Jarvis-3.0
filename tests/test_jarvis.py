from jarvis.core.config import settings
from jarvis.core.memory import MemoryManager
from jarvis.core.daemon import SentinelDaemon
from jarvis.agents.coder import CoderAgent
from jarvis.agents.system import SystemActionAgent
from jarvis.agents.vision import VisionAgent
from jarvis.agents.voice import VoiceAgent
from jarvis.agents.orchestrator import OrchestratorAgent


def test_settings_upgrades():
    assert settings.APP_NAME == "Jarvis 3.0"
    assert settings.LLM_PROVIDER == "gemini"
    assert "gemini" in settings.PRIMARY_MODEL
    assert settings.USER_NAME == "Kriss"
    assert settings.DOCKER_SANDBOX_ENABLED is True
    assert settings.VAD_ENABLED is True
    assert settings.PROACTIVE_DAEMON_ENABLED is True
    assert settings.BRIEFING_TIME is not None


def test_memory_store_and_retrieve():
    mem = MemoryManager(persist_directory="./test_memory")
    mem.store("Who is the creator?", "Tony Stark and Kriss built Jarvis.")
    results = mem.retrieve("creator Stark")
    assert len(results) > 0
    assert "Stark" in results[0]
    mem.clear()


def test_coder_docker_and_local_execution(tmp_path):
    coder = CoderAgent()
    
    # Test execution
    code = "print(100 * 5)"
    out = coder.execute_python_code(code)
    assert "500" in out.strip()
    
    # Test file write and read
    test_file = str(tmp_path / "sandbox_test.txt")
    write_res = coder.write_file(test_file, "Docker sandbox integration verified.")
    assert "Successfully wrote" in write_res
    
    read_res = coder.read_file(test_file)
    assert "Docker sandbox integration verified." in read_res


def test_computer_use_system_actions():
    sys_agent = SystemActionAgent()
    info = sys_agent.get_system_info()
    assert "System Info" in info or "Platform" in info
    
    # Dimensions check
    dims = sys_agent.get_screen_dimensions()
    assert "width" in dims and "height" in dims
    assert dims["width"] > 0 and dims["height"] > 0


def test_vision_grounding():
    vision = VisionAgent()
    assert vision.retina_scale >= 1.0


def test_voice_vad_and_barge_in():
    voice = VoiceAgent()
    assert voice.is_speaking() is False
    clean = voice._clean_for_speech("```python\nprint('code')\n``` Hello *Sir*!")
    assert "code block omitted" in clean
    assert "Sir" in clean


def test_sentinel_daemon_briefing():
    daemon = SentinelDaemon()
    assert daemon.briefing_time is not None
    status = daemon.get_status()
    assert "running" in status
    assert "free_disk_gb" in status
    
    # Trigger a dry run of morning briefing
    briefing = daemon.trigger_briefing()
    assert "Jarvis" in briefing
    assert "disk space" in briefing


def test_orchestrator_all_tools_registered():
    orch = OrchestratorAgent()
    tool_names = [t["function"]["name"] for t in orch.tools]
    
    expected_tools = [
        "search_web", "fetch_page_content", "execute_python_code",
        "read_file", "write_file", "list_files", "extract_text_from_pdf",
        "open_application", "click_screen", "type_on_screen", "scroll_screen",
        "locate_and_click_element", "run_applescript", "show_notification",
        "get_system_info", "analyze_screen", "trigger_morning_briefing", "speak_aloud"
    ]
    for expected in expected_tools:
        assert expected in tool_names, f"Missing tool: {expected}"
        
    orch.shutdown()
