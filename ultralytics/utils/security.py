# Ultralytics YOLO 🚀, AGPL-3.0 license
"""
Enterprise-grade security utilities for safe code execution.
Replaces unsafe eval(), exec(), and shell=True patterns.
"""

import ast
import subprocess
from typing import Any, Dict, List, Union
from pathlib import Path


class SecurityError(Exception):
    """Raised when security validation fails."""
    pass


def safe_eval(expression: str, allowed_types: tuple = (int, float, str, list, dict, bool, type(None))) -> Any:
    """
    Safely evaluate a Python expression using ast.literal_eval.

    Args:
        expression: String expression to evaluate
        allowed_types: Tuple of allowed return types

    Returns:
        Evaluated result

    Raises:
        SecurityError: If expression is invalid or result type not allowed

    Example:
        >>> safe_eval("[1, 2, 3]")
        [1, 2, 3]
        >>> safe_eval("__import__('os').system('ls')")  # Raises SecurityError
    """
    try:
        result = ast.literal_eval(expression)
        if not isinstance(result, allowed_types):
            raise SecurityError(
                f"Result type {type(result)} not in allowed types {allowed_types}"
            )
        return result
    except (ValueError, SyntaxError) as e:
        raise SecurityError(f"Invalid expression: {expression}. Error: {e}") from e


def safe_subprocess(
    cmd: Union[str, List[str]],
    timeout: int = 30,
    capture_output: bool = True,
    check: bool = True,
    cwd: Union[str, Path, None] = None,
    env: Union[Dict[str, str], None] = None,
) -> subprocess.CompletedProcess:
    """
    Safely execute subprocess without shell=True to prevent command injection.

    Args:
        cmd: Command as string (will be split) or list of arguments
        timeout: Maximum execution time in seconds
        capture_output: Whether to capture stdout/stderr
        check: Whether to raise CalledProcessError on non-zero exit
        cwd: Working directory
        env: Environment variables

    Returns:
        CompletedProcess instance

    Raises:
        SecurityError: If command contains potentially dangerous patterns
        subprocess.TimeoutExpired: If command exceeds timeout
        subprocess.CalledProcessError: If check=True and command fails

    Example:
        >>> result = safe_subprocess("ls -la")
        >>> result = safe_subprocess(["python", "-c", "print('safe')"])
    """
    # Convert string command to list
    if isinstance(cmd, str):
        cmd = cmd.split()

    # Security check: block dangerous commands
    dangerous_patterns = ['rm -rf /', 'mkfs', ':(){:|:&};:', 'dd if=/dev/zero']
    cmd_str = ' '.join(cmd)
    for pattern in dangerous_patterns:
        if pattern in cmd_str:
            raise SecurityError(f"Potentially dangerous command pattern detected: {pattern}")

    try:
        result = subprocess.run(
            cmd,
            shell=False,  # NEVER use shell=True
            timeout=timeout,
            capture_output=capture_output,
            check=check,
            cwd=cwd,
            env=env,
            text=True
        )
        return result
    except subprocess.TimeoutExpired as e:
        raise SecurityError(f"Command timed out after {timeout}s: {cmd}") from e


def validate_file_path(file_path: Union[str, Path], allowed_extensions: List[str] = None) -> Path:
    """
    Validate file path to prevent path traversal attacks.

    Args:
        file_path: Path to validate
        allowed_extensions: List of allowed file extensions (e.g., ['.pt', '.yaml'])

    Returns:
        Validated Path object

    Raises:
        SecurityError: If path contains dangerous patterns

    Example:
        >>> validate_file_path("model.pt", ['.pt', '.onnx'])
        PosixPath('model.pt')
        >>> validate_file_path("../../../etc/passwd")  # Raises SecurityError
    """
    path = Path(file_path).resolve()

    # Check for path traversal
    if '..' in str(file_path):
        raise SecurityError(f"Path traversal detected: {file_path}")

    # Check extension if specified
    if allowed_extensions and path.suffix not in allowed_extensions:
        raise SecurityError(
            f"File extension {path.suffix} not in allowed extensions {allowed_extensions}"
        )

    return path


def sanitize_input(user_input: str, max_length: int = 1000) -> str:
    """
    Sanitize user input to prevent injection attacks.

    Args:
        user_input: Raw user input
        max_length: Maximum allowed length

    Returns:
        Sanitized string

    Raises:
        SecurityError: If input is too long or contains dangerous patterns
    """
    if len(user_input) > max_length:
        raise SecurityError(f"Input exceeds maximum length of {max_length}")

    # Remove null bytes
    sanitized = user_input.replace('\x00', '')

    # Check for SQL injection patterns
    sql_patterns = ['--', ';--', '/*', '*/', 'xp_', 'sp_', 'DROP ', 'DELETE ', 'INSERT ']
    for pattern in sql_patterns:
        if pattern.lower() in sanitized.lower():
            raise SecurityError(f"Potentially dangerous SQL pattern detected: {pattern}")

    return sanitized


# Secure YAML loading without arbitrary code execution
def safe_yaml_load(yaml_str: str) -> Dict:
    """
    Safely load YAML without allowing arbitrary code execution.

    Args:
        yaml_str: YAML string to parse

    Returns:
        Parsed dictionary

    Example:
        >>> safe_yaml_load("key: value\nlist: [1, 2, 3]")
        {'key': 'value', 'list': [1, 2, 3]}
    """
    import yaml
    try:
        # Use safe_load instead of load to prevent code execution
        return yaml.safe_load(yaml_str)
    except yaml.YAMLError as e:
        raise SecurityError(f"Invalid YAML: {e}") from e
