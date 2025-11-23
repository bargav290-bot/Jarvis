"""Logging configuration for Jarvis"""

import logging
import sys
from pathlib import Path

try:
    from ..core.config import get_config
except ImportError:
    from .config import get_config


def setup_logger(name: str = "jarvis", config=None) -> logging.Logger:
    """Set up logger with file and console handlers
    
    Args:
        name: Logger name
        config: Configuration object (default: get_config())
    
    Returns:
        Configured logger
    """
    if config is None:
        config = get_config()
    
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, config.get("logging.level", "INFO")))
    
    # Remove existing handlers
    logger.handlers.clear()
    
    # Console handler
    if config.get("logging.console", True):
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
    
    # File handler
    log_file = config.root_path / config.get("logging.file", "jarvis.log")
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
    )
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)
    
    return logger

