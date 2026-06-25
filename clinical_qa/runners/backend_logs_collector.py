"""Backend Logs Collector - Captures and analyzes backend errors during test execution."""

import subprocess
import time
import re
from pathlib import Path
from typing import Dict, Optional, List, Tuple
from datetime import datetime


class BackendLogsCollector:
    """Collects and analyzes backend logs for autonomous debugging."""

    def __init__(self, logs_dir: str = "clinical_qa/logs"):
        """Initialize collector.

        Args:
            logs_dir: Directory to save captured logs
        """
        self.logs_dir = Path(logs_dir)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.current_process = None
        self.backend_started_at = None

    def start_backend_capture(self, case_id: str, attempt: int):
        """Start capturing backend logs.

        Args:
            case_id: Test case ID
            attempt: Attempt number
        """
        self.current_case_id = case_id
        self.current_attempt = attempt
        self.capture_file = self.logs_dir / f"{case_id}_attempt_{attempt}_backend.log"
        self.backend_started_at = time.time()

    def capture_traceback(self) -> Optional[str]:
        """Capture latest traceback from backend logs.

        Returns:
            Captured traceback text, or None if not found
        """
        try:
            # Try to read from uvicorn stderr
            result = subprocess.run(
                "ps aux | grep uvicorn | grep -v grep",
                shell=True,
                capture_output=True,
                text=True,
                timeout=5
            )

            if not result.stdout:
                return None

            # Get last few lines of backend logs
            result = subprocess.run(
                "tail -100 /tmp/uvicorn_stderr.log 2>/dev/null || echo 'No log file'",
                shell=True,
                capture_output=True,
                text=True,
                timeout=5
            )

            if "No log file" in result.stdout:
                # Try to capture from running process
                return self._capture_from_process()

            return result.stdout
        except Exception as e:
            return f"Error capturing logs: {e}"

    def _capture_from_process(self) -> Optional[str]:
        """Capture output from running uvicorn process."""
        try:
            result = subprocess.run(
                "ps aux | grep 'uvicorn src.api.main' | grep -v grep | awk '{print $2}'",
                shell=True,
                capture_output=True,
                text=True,
                timeout=5
            )

            if result.stdout.strip():
                pid = result.stdout.strip().split('\n')[0]
                # Try to read from /proc/[pid]/fd/2 (stderr)
                try:
                    with open(f"/proc/{pid}/fd/2", "r") as f:
                        return f.read()
                except:
                    return None

            return None
        except Exception:
            return None

    def save_traceback(self, traceback_text: str) -> Path:
        """Save captured traceback to file.

        Args:
            traceback_text: Traceback text to save

        Returns:
            Path to saved traceback file
        """
        output_file = self.logs_dir / f"{self.current_case_id}_attempt_{self.current_attempt}_traceback.txt"
        output_file.write_text(traceback_text, encoding='utf-8')
        return output_file


class ErrorClassifier:
    """Classifies backend errors from tracebacks."""

    # Error patterns
    PATTERNS = {
        'ATTRIBUTE_ERROR': (r"AttributeError: '([^']+)' object has no attribute '([^']+)'", 'attribute_access'),
        'TYPE_ERROR': (r"TypeError: ([^\n]+)", 'type_mismatch'),
        'KEY_ERROR': (r"KeyError: ([^\n]+)", 'dict_access'),
        'INDEX_ERROR': (r"IndexError: ([^\n]+)", 'list_access'),
        'PYDANTIC_VALIDATION': (r"PydanticValidationError: ([^\n]+)", 'validation'),
        'IMPORT_ERROR': (r"ImportError: ([^\n]+)", 'import'),
        'MODULE_NOT_FOUND': (r"ModuleNotFoundError: ([^\n]+)", 'import'),
        'FILE_NOT_FOUND': (r"FileNotFoundError: ([^\n]+)", 'file_io'),
        'ATTRIBUTE_ERROR_DICT': (r"'LocationContextModel' object has no attribute 'get'", 'pydantic_dict_access'),
        'HTTP_500': (r"500 Internal Server Error", 'http_error'),
    }

    def classify(self, traceback_text: str) -> Dict:
        """Classify error type and extract details.

        Args:
            traceback_text: Backend traceback text

        Returns:
            Classification dict with error details
        """
        result = {
            'error_type': 'UNKNOWN',
            'error_category': 'unknown',
            'exception_message': 'Unknown error',
            'file': None,
            'line': None,
            'function': None,
            'probable_cause': None,
            'confidence': 0.5,
            'full_traceback': traceback_text,
        }

        # Try to extract file and line
        file_pattern = r'File "([^"]+)", line (\d+), in (.+)'
        file_matches = re.findall(file_pattern, traceback_text)
        if file_matches:
            result['file'] = file_matches[-1][0]  # Last match (closest to error)
            result['line'] = int(file_matches[-1][1])
            result['function'] = file_matches[-1][2]

        # Classify error type
        for error_type, (pattern, category) in self.PATTERNS.items():
            if re.search(pattern, traceback_text):
                result['error_type'] = error_type
                result['error_category'] = category
                result['confidence'] = 0.9

                # Extract message
                match = re.search(pattern, traceback_text)
                if match:
                    result['exception_message'] = match.group(0)

                # Determine probable cause
                result['probable_cause'] = self._get_probable_cause(error_type, traceback_text)
                break

        return result

    def _get_probable_cause(self, error_type: str, traceback_text: str) -> str:
        """Determine probable cause from error type.

        Args:
            error_type: Classified error type
            traceback_text: Full traceback

        Returns:
            Probable cause description
        """
        causes = {
            'ATTRIBUTE_ERROR': 'Object attribute not found - likely Pydantic model accessed as dict',
            'TYPE_ERROR': 'Type mismatch in function call or operation',
            'KEY_ERROR': 'Dictionary key not found',
            'INDEX_ERROR': 'List index out of bounds',
            'PYDANTIC_VALIDATION': 'Data validation failed for Pydantic model',
            'IMPORT_ERROR': 'Import statement failed',
            'MODULE_NOT_FOUND': 'Required module not installed',
            'FILE_NOT_FOUND': 'File not found or incorrect path',
            'ATTRIBUTE_ERROR_DICT': 'LocationContextModel accessed with .get() instead of getattr()',
            'HTTP_500': 'Backend unhandled exception',
        }
        return causes.get(error_type, 'Unknown cause')


class BackendHealthChecker:
    """Checks if backend is running and healthy."""

    def __init__(self, api_url: str = "http://localhost:8000"):
        """Initialize health checker.

        Args:
            api_url: Backend API URL
        """
        self.api_url = api_url

    def is_healthy(self, timeout: int = 5) -> bool:
        """Check if backend is running and responding.

        Args:
            timeout: Health check timeout in seconds

        Returns:
            True if backend is healthy
        """
        try:
            import requests
            response = requests.get(f"{self.api_url}/health", timeout=timeout)
            return response.status_code == 200
        except Exception:
            return False

    def wait_until_healthy(self, max_wait: int = 30) -> bool:
        """Wait for backend to become healthy.

        Args:
            max_wait: Maximum wait time in seconds

        Returns:
            True if backend became healthy, False if timeout
        """
        start_time = time.time()
        while time.time() - start_time < max_wait:
            if self.is_healthy(timeout=2):
                return True
            time.sleep(1)
        return False


class BackendRestarter:
    """Automatically restarts backend server."""

    def __init__(self, max_retries: int = 3):
        """Initialize restarter.

        Args:
            max_retries: Maximum restart attempts
        """
        self.max_retries = max_retries
        self.health_checker = BackendHealthChecker()

    def restart(self, verbose: bool = True) -> bool:
        """Restart backend server.

        Args:
            verbose: Print restart status

        Returns:
            True if restart successful
        """
        if verbose:
            print("\n🔄 Restarting backend...")

        # Kill existing uvicorn processes
        subprocess.run(
            "pkill -f 'uvicorn src.api.main' || true",
            shell=True,
            capture_output=True
        )

        time.sleep(2)

        # Start new backend
        try:
            subprocess.Popen(
                [
                    "python", "-m", "uvicorn",
                    "src.api.main:app",
                    "--host", "localhost",
                    "--port", "8000",
                    "--reload"
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            # Wait for backend to be healthy
            if self.health_checker.wait_until_healthy(max_wait=30):
                if verbose:
                    print("✅ Backend restarted successfully")
                return True
            else:
                if verbose:
                    print("❌ Backend did not start in time")
                return False

        except Exception as e:
            if verbose:
                print(f"❌ Failed to restart backend: {e}")
            return False
