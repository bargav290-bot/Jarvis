"""Web search skill"""

from typing import Dict, Any, Optional, List
import requests

try:
    from duckduckgo_search import DDGS
    DUCKDUCKGO_AVAILABLE = True
except ImportError:
    DUCKDUCKGO_AVAILABLE = False

try:
    from googlesearch import search
    GOOGLESEARCH_AVAILABLE = True
except ImportError:
    GOOGLESEARCH_AVAILABLE = False

from .base_skill import BaseSkill
from ..core.brain import Brain
from ..utils.logger import setup_logger

logger = setup_logger(__name__)


class WebSearchSkill(BaseSkill):
    """Handles web searches"""
    
    @property
    def name(self) -> str:
        return "web_search"
    
    @property
    def description(self) -> str:
        return "Web search and information lookup"
    
    def _initialize(self):
        """Initialize web search skill"""
        self.brain = Brain(config=self.config)
        self.provider = self.skill_config.get("provider", "duckduckgo")
        self.max_results = self.skill_config.get("max_results", 5)
        self.summarize_results = self.skill_config.get("summarize_results", True)
    
    def can_handle(self, intent: str, entities: Dict[str, Any]) -> bool:
        """Handle web search intents"""
        return intent == "web_search" or "search" in entities.get("text", "").lower()
    
    def execute(self, intent: str, entities: Dict[str, Any], 
                context: Optional[Dict[str, Any]] = None) -> str:
        """Execute web search"""
        text = entities.get("text", "")
        
        # Extract search query
        query = self._extract_query(text)
        if not query:
            return "What would you like me to search for?"
        
        try:
            # Perform search
            results = self._search(query)
            
            if not results:
                return f"I couldn't find any results for '{query}'."
            
            # Summarize results if enabled
            if self.summarize_results and len(results) > 0:
                summary = self._summarize_results(query, results)
                return summary
            else:
                # Return top result
                top_result = results[0]
                return f"I found this about '{query}': {top_result.get('title', '')} - {top_result.get('snippet', '')}"
        
        except Exception as e:
            logger.error(f"Web search error: {e}")
            return f"I encountered an error while searching: {str(e)}"
    
    def _extract_query(self, text: str) -> str:
        """Extract search query from text"""
        # Remove common search phrases
        phrases_to_remove = [
            "search for", "look up", "find", "search", "google", 
            "what is", "who is", "where is", "tell me about"
        ]
        
        query = text.lower()
        for phrase in phrases_to_remove:
            query = query.replace(phrase, "").strip()
        
        return query if query else text
    
    def _search(self, query: str) -> List[Dict[str, str]]:
        """Perform web search"""
        results = []
        
        if self.provider == "duckduckgo" and DUCKDUCKGO_AVAILABLE:
            try:
                with DDGS() as ddgs:
                    search_results = ddgs.text(query, max_results=self.max_results)
                    for result in search_results:
                        results.append({
                            "title": result.get("title", ""),
                            "url": result.get("href", ""),
                            "snippet": result.get("body", "")
                        })
            except Exception as e:
                logger.warning(f"DuckDuckGo search failed: {e}")
                if GOOGLESEARCH_AVAILABLE:
                    return self._google_search(query)
        
        elif self.provider == "google" and GOOGLESEARCH_AVAILABLE:
            return self._google_search(query)
        
        return results
    
    def _google_search(self, query: str) -> List[Dict[str, str]]:
        """Perform Google search"""
        results = []
        try:
            search_results = list(search(query, num_results=self.max_results))
            for url in search_results:
                results.append({
                    "title": url,
                    "url": url,
                    "snippet": ""
                })
        except Exception as e:
            logger.error(f"Google search error: {e}")
        
        return results
    
    def _summarize_results(self, query: str, results: List[Dict[str, str]]) -> str:
        """Summarize search results using AI"""
        # Build context from results
        context = f"Search query: {query}\n\nResults:\n"
        for i, result in enumerate(results[:3], 1):
            context += f"{i}. {result.get('title', '')}\n{result.get('snippet', '')}\n\n"
        
        prompt = f"""Based on these search results, provide a concise summary answering: {query}

{context}

Provide a clear, informative summary in 2-3 sentences."""
        
        try:
            summary = self.brain.think(prompt, max_tokens=200)
            return summary
        except Exception as e:
            logger.error(f"Summarization error: {e}")
            # Fallback to first result
            if results:
                return f"I found: {results[0].get('title', '')} - {results[0].get('snippet', '')[:200]}"
            return "I found some results but couldn't summarize them."
    
    def get_keywords(self) -> List[str]:
        return ["search", "look up", "find", "google", "what is", "who is"]
    
    def get_intents(self) -> List[str]:
        return ["web_search"]

