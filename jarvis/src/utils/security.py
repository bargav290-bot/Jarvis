"""Security and permission system for Jarvis"""

from typing import List, Set
from pathlib import Path

try:
    from ..core.config import get_config
except ImportError:
    from .config import get_config


class SecurityManager:
    """Manages security and permissions for system commands"""
    
    def __init__(self, config=None):
        """Initialize security manager
        
        Args:
            config: Configuration object (default: get_config())
        """
        if config is None:
            config = get_config()
        
        self.config = config
        self.allow_system_commands = config.get("security.allow_system_commands", True)
        self.require_confirmation = config.get("security.require_confirmation", False)
        
        # Load whitelist and blacklist
        self.command_whitelist: Set[str] = set(config.get("security.command_whitelist", []))
        self.command_blacklist: Set[str] = set(config.get("security.command_blacklist", []))
        
        # Load from file if specified
        whitelist_path = config.get("security.command_whitelist_path")
        if whitelist_path:
            self._load_whitelist(Path(whitelist_path))
    
    def _load_whitelist(self, file_path: Path):
        """Load command whitelist from file
        
        Args:
            file_path: Path to whitelist file
        """
        if file_path.exists():
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#'):
                            self.command_whitelist.add(line)
            except Exception as e:
                print(f"Warning: Could not load whitelist: {e}")
    
    def is_command_allowed(self, command: str) -> bool:
        """Check if a command is allowed
        
        Args:
            command: Command to check
        
        Returns:
            True if command is allowed
        """
        if not self.allow_system_commands:
            return False
        
        # Check blacklist first
        for blacklisted in self.command_blacklist:
            if blacklisted.lower() in command.lower():
                return False
        
        # If whitelist exists and is not empty, check it
        if self.command_whitelist:
            # Check if any whitelisted command matches
            for whitelisted in self.command_whitelist:
                if whitelisted.lower() in command.lower():
                    return True
            return False
        
        # No whitelist means all commands are allowed (except blacklisted)
        return True
    
    def requires_confirmation(self, command: str) -> bool:
        """Check if a command requires confirmation
        
        Args:
            command: Command to check
        
        Returns:
            True if confirmation is required
        """
        if not self.require_confirmation:
            return False
        
        # Dangerous commands always require confirmation
        dangerous_keywords = ["rm", "delete", "format", "shutdown", "restart", 
                             "uninstall", "drop", "truncate"]
        
        command_lower = command.lower()
        for keyword in dangerous_keywords:
            if keyword in command_lower:
                return True
        
        return False
    
    def validate_command(self, command: str) -> tuple[bool, str]:
        """Validate a command for execution
        
        Args:
            command: Command to validate
        
        Returns:
            Tuple of (is_allowed, reason)
        """
        if not self.is_command_allowed(command):
            return False, "Command is not allowed by security policy"
        
        if self.requires_confirmation(command):
            return True, "Command requires confirmation"
        
        return True, "Command is allowed"

