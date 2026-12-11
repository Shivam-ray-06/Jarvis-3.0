import subprocess
import tempfile
import os
import shutil
from typing import Optional
from jarvis.core.config import settings


class CoderAgent:
    """Agent responsible for writing, analyzing, and securely executing code."""

    def __init__(self):
        self.docker_enabled = settings.DOCKER_SANDBOX_ENABLED
        self.docker_image = settings.DOCKER_IMAGE
        self.docker_available = self._check_docker()

    def _check_docker(self) -> bool:
        """Checks if Docker daemon is accessible."""
        if not shutil.which("docker"):
            return False
        try:
            res = subprocess.run(
                ["docker", "info"],
                capture_output=True,
                timeout=3
            )
            return res.returncode == 0
        except Exception:
            return False

    def execute_python_code(self, code: str, timeout: Optional[int] = None, force_local: bool = False) -> str:
        """Executes python code inside a secure Docker container, or falls back to an isolated subprocess."""
        timeout_val = timeout or settings.DOCKER_TIMEOUT

        # Attempt Docker sandboxed execution first if available and enabled
        if self.docker_enabled and self.docker_available and not force_local:
            docker_res = self._execute_in_docker(code, timeout=timeout_val)
            if docker_res is not None:
                return docker_res

        # Fallback to local isolated subprocess
        return self._execute_local(code, timeout=timeout_val)

    def _execute_in_docker(self, code: str, timeout: int = 30) -> Optional[str]:
        """Executes code inside a restricted Docker container with memory/CPU limits."""
        temp_dir = tempfile.mkdtemp(prefix="jarvis_docker_")
        script_path = os.path.join(temp_dir, "script.py")
        
        try:
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(code)

            cmd = [
                "docker", "run", "--rm",
                "--network", "none",
                "--memory", settings.DOCKER_MEMORY_LIMIT,
                "--cpus", "1.0",
                "-v", f"{temp_dir}:/workspace:ro",
                "-w", "/workspace",
                self.docker_image,
                "python", "script.py"
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout
            )

            out = ""
            if result.stdout:
                out += result.stdout
            if result.stderr:
                out += f"\n[Stderr]:\n{result.stderr}"

            status_prefix = "[Docker Sandbox 📦]\n"
            return status_prefix + (out.strip() if out else "Execution succeeded with no output.")
        except subprocess.TimeoutExpired:
            return f"[Docker Sandbox 📦] Error: Execution timed out after {timeout} seconds."
        except Exception:
            # If Docker daemon call failed, return None so local executor takes over
            return None
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

    def _execute_local(self, code: str, timeout: int = 30) -> str:
        """Executes python code in an isolated local subprocess."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            temp_file_path = f.name
            
        try:
            result = subprocess.run(
                ["python3", temp_file_path],
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            output = ""
            if result.stdout:
                output += result.stdout
            if result.stderr:
                output += f"\nError:\n{result.stderr}"
                
            return output if output else "Execution completed successfully with no output."
        except subprocess.TimeoutExpired:
            return f"Error: Code execution timed out after {timeout} seconds."
        except Exception as e:
            return f"Error executing code: {e}"
        finally:
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)

    def read_file(self, file_path: str, max_chars: int = 8000) -> str:
        """Reads contents from a local file."""
        try:
            path = os.path.expanduser(file_path)
            if not os.path.exists(path):
                return f"Error: File does not exist: {path}"
            if os.path.isdir(path):
                return f"Error: '{path}' is a directory, not a file."
            
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read(max_chars + 1)
                
            if len(content) > max_chars:
                return content[:max_chars] + f"\n\n[Truncated after {max_chars} characters...]"
            return content
        except Exception as e:
            return f"Error reading file '{file_path}': {e}"

    def write_file(self, file_path: str, content: str) -> str:
        """Writes content to a local file, creating parent directories if needed."""
        try:
            path = os.path.expanduser(file_path)
            parent_dir = os.path.dirname(path)
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            return f"Successfully wrote {len(content)} characters to '{path}'."
        except Exception as e:
            return f"Error writing file '{file_path}': {e}"

    def list_files(self, directory: str = ".") -> str:
        """Lists files and directories at the specified path."""
        try:
            path = os.path.expanduser(directory)
            if not os.path.exists(path):
                return f"Error: Path does not exist: {path}"
            
            items = os.listdir(path)
            summary = []
            for item in sorted(items)[:50]:
                full_path = os.path.join(path, item)
                indicator = "/" if os.path.isdir(full_path) else ""
                summary.append(f"{item}{indicator}")
            
            return f"Files in {path}:\n" + "\n".join(summary)
        except Exception as e:
            return f"Error listing directory '{directory}': {e}"
