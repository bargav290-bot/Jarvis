"""File management skill"""

import os
from pathlib import Path
from typing import Dict, Any, Optional, List
import fnmatch

from .base_skill import BaseSkill
from ..utils.logger import setup_logger

logger = setup_logger(__name__)


class FileManagerSkill(BaseSkill):
    """Handles file operations and searching"""
    
    @property
    def name(self) -> str:
        return "file_manager"
    
    @property
    def description(self) -> str:
        return "File operations and searching"
    
    def _initialize(self):
        """Initialize file manager skill"""
        self.search_paths = self.skill_config.get("search_paths", ["~/Documents", "~/Downloads"])
        self.max_search_results = self.skill_config.get("max_search_results", 20)
        
        # Expand user paths
        self.search_paths = [os.path.expanduser(path) for path in self.search_paths]
    
    def can_handle(self, intent: str, entities: Dict[str, Any]) -> bool:
        """Handle file manager intents"""
        if intent == "file_manager":
            return True
        
        text = entities.get("text", "").lower()
        file_keywords = ["file", "find", "search", "document", "folder", "directory"]
        return any(keyword in text for keyword in file_keywords)
    
    def execute(self, intent: str, entities: Dict[str, Any], 
                context: Optional[Dict[str, Any]] = None) -> str:
        """Execute file operation"""
        text = entities.get("text", "")
        text_lower = text.lower()
        
        try:
            if "find" in text_lower or "search" in text_lower:
                # Extract filename pattern
                pattern = self._extract_filename(text)
                if pattern:
                    return self._search_files(pattern)
                else:
                    return "What file would you like me to search for?"
            else:
                return "I can help you find files. Try saying 'find filename' or 'search for document'."
        
        except Exception as e:
            logger.error(f"File manager error: {e}")
            return f"I encountered an error: {str(e)}"
    
    def _extract_filename(self, text: str) -> Optional[str]:
        """Extract filename pattern from text"""
        # Remove common phrases
        phrases_to_remove = ["find", "search", "for", "file", "document", "the", "a", "an"]
        words = [w for w in text.lower().split() if w not in phrases_to_remove]
        
        if words:
            return " ".join(words)
        
        return None
    
    def _search_files(self, pattern: str) -> str:
        """Search for files matching pattern"""
        found_files = []
        
        for search_path in self.search_paths:
            if not os.path.exists(search_path):
                continue
            
            try:
                for root, dirs, files in os.walk(search_path):
                    for file in files:
                        if fnmatch.fnmatch(file.lower(), f"*{pattern.lower()}*"):
                            full_path = os.path.join(root, file)
                            found_files.append(full_path)
                            
                            if len(found_files) >= self.max_search_results:
                                break
                    
                    if len(found_files) >= self.max_search_results:
                        break
            except Exception as e:
                logger.warning(f"Error searching in {search_path}: {e}")
        
        if not found_files:
            return f"I couldn't find any files matching '{pattern}'."
        
        response = f"I found {len(found_files)} file(s) matching '{pattern}':\n\n"
        for i, file_path in enumerate(found_files[:10], 1):  # Show first 10
            filename = os.path.basename(file_path)
            response += f"{i}. {filename}\n   {file_path}\n"
        
        if len(found_files) > 10:
            response += f"\n... and {len(found_files) - 10} more."
        
        return response
    
    def get_keywords(self) -> List[str]:
        return ["file", "find", "search", "document", "folder"]
    
    def get_intents(self) -> List[str]:
        return ["file_manager"]

