"""
Utility functions for Text2SQL Analytics System.
"""

import logging
import sys
from typing import Any, Dict, List, Optional
from pathlib import Path
from datetime import datetime
import json

from colorama import init, Fore, Style
from tabulate import tabulate

# Initialize colorama for cross-platform colored output
init(autoreset=True)


def setup_logging(
    log_file: Optional[str] = None,
    log_level: str = "INFO",
    log_to_console: bool = True
) -> logging.Logger:
    """
    Setup logging configuration.
    
    Args:
        log_file: Path to log file (optional)
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_to_console: Whether to log to console
        
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger("text2sql")
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Clear existing handlers
    logger.handlers.clear()
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Console handler
    if log_to_console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    # File handler
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def print_success(message: str) -> None:
    """Print success message in green."""
    print(f"{Fore.GREEN}✓ {message}{Style.RESET_ALL}")


def print_error(message: str) -> None:
    """Print error message in red."""
    print(f"{Fore.RED}✗ {message}{Style.RESET_ALL}")


def print_warning(message: str) -> None:
    """Print warning message in yellow."""
    print(f"{Fore.YELLOW}⚠ {message}{Style.RESET_ALL}")


def print_info(message: str) -> None:
    """Print info message in blue."""
    print(f"{Fore.BLUE}ℹ {message}{Style.RESET_ALL}")


def print_table(data: List[Dict[str, Any]], headers: Optional[List[str]] = None) -> None:
    """
    Print data as a formatted table.
    
    Args:
        data: List of dictionaries to display
        headers: Optional list of headers (uses dict keys if not provided)
    """
    if not data:
        print_warning("No data to display")
        return
    
    if headers is None:
        headers = list(data[0].keys())
    
    table_data = [[row.get(h, "") for h in headers] for row in data]
    print(tabulate(table_data, headers=headers, tablefmt="grid"))


def format_query_result(
    result: List[Dict[str, Any]],
    execution_time: float,
    limit: Optional[int] = None
) -> str:
    """
    Format query result for display.
    
    Args:
        result: Query result data
        execution_time: Query execution time in seconds
        limit: Maximum number of rows to display
        
    Returns:
        Formatted string with query results
    """
    output = []
    
    # Result summary
    total_rows = len(result)
    output.append(f"\n{Fore.CYAN}Query Results{Style.RESET_ALL}")
    output.append(f"Total rows: {total_rows}")
    output.append(f"Execution time: {execution_time:.3f}s")
    
    if total_rows == 0:
        output.append(print_warning("No results found"))
        return "\n".join(output)
    
    # Display results
    display_data = result[:limit] if limit else result
    
    if limit and total_rows > limit:
        output.append(f"Displaying first {limit} of {total_rows} rows")
    
    output.append("\n" + tabulate(display_data, headers="keys", tablefmt="grid"))
    
    return "\n".join(output)


def sanitize_table_name(table_name: str) -> str:
    """
    Sanitize table name to prevent SQL injection.
    
    Args:
        table_name: Raw table name
        
    Returns:
        Sanitized table name
        
    Raises:
        ValueError: If table name contains invalid characters
    """
    # Only allow alphanumeric characters and underscores
    if not table_name.replace("_", "").isalnum():
        raise ValueError(f"Invalid table name: {table_name}")
    
    return table_name.lower()


def save_json(data: Any, filepath: Path) -> None:
    """
    Save data to JSON file.
    
    Args:
        data: Data to save
        filepath: Path to save file
    """
    filepath.parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, default=str)
    print_success(f"Saved to {filepath}")


def load_json(filepath: Path) -> Any:
    """
    Load data from JSON file.
    
    Args:
        filepath: Path to JSON file
        
    Returns:
        Loaded data
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def calculate_execution_metrics(
    execution_times: List[float]
) -> Dict[str, float]:
    """
    Calculate execution time metrics.
    
    Args:
        execution_times: List of execution times in seconds
        
    Returns:
        Dictionary with min, max, mean, and median execution times
    """
    if not execution_times:
        return {
            "min": 0.0,
            "max": 0.0,
            "mean": 0.0,
            "median": 0.0
        }
    
    sorted_times = sorted(execution_times)
    n = len(sorted_times)
    
    return {
        "min": min(sorted_times),
        "max": max(sorted_times),
        "mean": sum(sorted_times) / n,
        "median": sorted_times[n // 2] if n % 2 else (sorted_times[n // 2 - 1] + sorted_times[n // 2]) / 2
    }


class Timer:
    """Context manager for timing code execution."""
    
    def __init__(self):
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
        self.elapsed: float = 0.0
    
    def __enter__(self):
        self.start_time = datetime.now().timestamp()
        return self
    
    def __exit__(self, *args):
        self.end_time = datetime.now().timestamp()
        self.elapsed = self.end_time - self.start_time
    
    def get_elapsed(self) -> float:
        """Get elapsed time in seconds."""
        return self.elapsed

