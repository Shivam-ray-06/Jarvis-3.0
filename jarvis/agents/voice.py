import os
import sys
import tempfile
import subprocess
import threading
import time
from typing import Optional, Callable
try:
    from jarvis.core.config import settings
except (ImportError, ValueError):
    from ..core.config import settings


class VoiceAgent:
    """Two-way voice assistant providing real-time VAD, hands-free listening, barge-in, and TTS."""
    
    def __init__(self, whisper_model: Optional[str] = None):
        self.whisper_model_name = whisper_model or settings.WHISPER_MODEL
        self._whisper_model = None
        self._current_speech_proc = None
        self.tts_enabled = settings.TTS_ENABLED
        self.tts_voice = settings.TTS_VOICE
        self.tts_rate = settings.TTS_RATE
        self.wake_word = settings.WAKE_WORD.lower()
        self.vad_threshold = settings.VAD_ENERGY_THRESHOLD
        
        self._is_listening_continuously = False
        self._listener_thread = None

    # ------------------ TEXT TO SPEECH (TTS) & BARGE-IN ------------------ #

    def is_speaking(self) -> bool:
        """Returns True if Jarvis is currently outputting voice."""
        return self._current_speech_proc is not None and self._current_speech_proc.poll() is None

    def speak(self, text: str, async_mode: bool = True):
        """Speaks text using the configured TTS engine."""
        if not self.tts_enabled or not text or not text.strip():
            return

        clean_text = self._clean_for_speech(text)
        if not clean_text:
            return

        if sys.platform == "darwin" and settings.TTS_ENGINE == "macos_say":
            if async_mode:
                threading.Thread(target=self._speak_macos, args=(clean_text,), daemon=True).start()
            else:
                self._speak_macos(clean_text)
        elif settings.TTS_ENGINE == "openai" and settings.OPENAI_API_KEY:
            if async_mode:
                threading.Thread(target=self._speak_openai, args=(clean_text,), daemon=True).start()
            else:
                self._speak_openai(clean_text)

    def _speak_macos(self, text: str):
        """Uses native macOS speech synthesizer."""
        self.stop_speaking()
        try:
            self._current_speech_proc = subprocess.Popen(
                ["say", "-v", self.tts_voice, "-r", str(self.tts_rate), text]
            )
            self._current_speech_proc.wait()
        except Exception:
            pass
        finally:
            self._current_speech_proc = None

    def _speak_openai(self, text: str):
        """Uses OpenAI TTS API."""
        try:
            import importlib
            openai_module = importlib.import_module("openai")
            OpenAI = openai_module.OpenAI
            client = OpenAI(api_key=settings.OPENAI_API_KEY, base_url=settings.OPENAI_BASE_URL)
            response = client.audio.speech.create(
                model="tts-1",
                voice="alloy",
                input=text[:4096]
            )
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                temp_path = f.name
                response.stream_to_file(temp_path)
            
            subprocess.run(["afplay", temp_path], check=False)
            if os.path.exists(temp_path):
                os.remove(temp_path)
        except Exception:
            pass

    def stop_speaking(self):
        """Interrupts and stops ongoing speech immediately (Barge-in)."""
        if self._current_speech_proc and self._current_speech_proc.poll() is None:
            try:
                self._current_speech_proc.terminate()
            except Exception:
                pass
            self._current_speech_proc = None

    def _clean_for_speech(self, text: str) -> str:
        """Removes code blocks, urls, and markdown symbols from speech."""
        import re
        text = re.sub(r'```[\s\S]*?```', 'code block omitted', text)
        text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
        text = text.replace('*', '').replace('#', '').replace('`', '')
        return ' '.join(text.split())

    # ------------------ SPEECH TO TEXT (STT) & VAD ------------------ #

    def _load_whisper_if_needed(self):
        if self._whisper_model is None:
            try:
                import importlib
                whisper = importlib.import_module("whisper")
                self._whisper_model = whisper.load_model(self.whisper_model_name)
            except (ImportError, ModuleNotFoundError):
                raise RuntimeError("Whisper is not installed. Install via `pip install openai-whisper`.")
            except Exception as e:
                raise RuntimeError(f"Error loading Whisper model: {e}")

    def record_audio_vad(self, max_duration: int = 15, silence_limit: float = 1.2, samplerate: int = 16000) -> Optional[str]:
        """Records from microphone using Voice Activity Detection (VAD). Stops automatically on silence."""
        try:
            import importlib
            sd = importlib.import_module("sounddevice")
            scipy_io = importlib.import_module("scipy.io.wavfile")
            wavfile = scipy_io
            np = importlib.import_module("numpy")
        except (ImportError, ModuleNotFoundError):
            return None

        chunk_duration = 0.2  # 200ms chunks
        chunk_samples = int(chunk_duration * samplerate)
        recorded_chunks = []
        
        has_spoken = False
        silence_start_time = None
        start_time = time.time()

        try:
            with sd.InputStream(samplerate=samplerate, channels=1, dtype='int16') as stream:
                while time.time() - start_time < max_duration:
                    chunk, _ = stream.read(chunk_samples)
                    recorded_chunks.append(chunk)

                    # Calculate RMS energy of chunk
                    energy = np.sqrt(np.mean(chunk.astype(float)**2)) / 32768.0

                    # Barge-in: if user speaks while Jarvis is talking, stop Jarvis immediately
                    if energy > self.vad_threshold and self.is_speaking():
                        self.stop_speaking()

                    if energy > self.vad_threshold:
                        has_spoken = True
                        silence_start_time = None
                    elif has_spoken:
                        if silence_start_time is None:
                            silence_start_time = time.time()
                        elif time.time() - silence_start_time > silence_limit:
                            # User finished speaking
                            break

            if not has_spoken or not recorded_chunks:
                return None

            full_audio = np.concatenate(recorded_chunks, axis=0)
            temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            temp_file.close()
            wavfile.write(temp_file.name, samplerate, full_audio)
            return temp_file.name

        except Exception:
            return None

    def record_audio(self, duration: int = 5, samplerate: int = 16000) -> str:
        """Fixed duration audio recording fallback."""
        try:
            import importlib
            sd = importlib.import_module("sounddevice")
            scipy_io = importlib.import_module("scipy.io.wavfile")
            wavfile = scipy_io
            audio = sd.rec(int(duration * samplerate), samplerate=samplerate, channels=1, dtype='int16')
            sd.wait()
            temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            temp_file.close()
            wavfile.write(temp_file.name, samplerate, audio)
            return temp_file.name
        except Exception as e:
            raise RuntimeError(f"Audio recording failed: {e}")

    def transcribe(self, file_path: str) -> str:
        """Transcribes the audio file using Whisper."""
        self._load_whisper_if_needed()
        try:
            result = self._whisper_model.transcribe(file_path)
            return result.get("text", "").strip()
        finally:
            if os.path.exists(file_path):
                os.remove(file_path)

    def listen_and_transcribe(self, duration: Optional[int] = None) -> str:
        """Records speech and transcribes (VAD preferred, duration fallback)."""
        try:
            if settings.VAD_ENABLED and duration is None:
                audio_path = self.record_audio_vad()
            else:
                audio_path = self.record_audio(duration or 5)

            if not audio_path:
                return ""
            return self.transcribe(audio_path)
        except Exception as e:
            return f"Error during voice listening: {e}"

    # ------------------ HANDS-FREE CONTINUOUS LISTENER ------------------ #

    def start_hands_free_loop(self, on_command: Callable[[str], None]):
        """Starts an asynchronous hands-free loop that constantly monitors for speech or wake words."""
        if self._is_listening_continuously:
            return

        self._is_listening_continuously = True

        def _loop():
            while self._is_listening_continuously:
                try:
                    # Listen via VAD
                    audio_path = self.record_audio_vad(max_duration=10, silence_limit=1.0)
                    if audio_path and self._is_listening_continuously:
                        text = self.transcribe(audio_path)
                        if text:
                            # If wake word configured, check if wake word mentioned
                            clean_t = text.lower()
                            if self.wake_word in clean_t or not self.wake_word:
                                on_command(text)
                    time.sleep(0.3)
                except Exception:
                    time.sleep(1.0)

        self._listener_thread = threading.Thread(target=_loop, daemon=True)
        self._listener_thread.start()

    def stop_hands_free_loop(self):
        """Stops the continuous hands-free background listener."""
        self._is_listening_continuously = False
        if self._listener_thread:
            self._listener_thread.join(timeout=1.0)
            self._listener_thread = None
