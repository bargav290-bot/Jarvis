"""FastAPI web server for Jarvis"""

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import uvicorn
from pathlib import Path

from ..core.config import get_config
from ..core.brain import Brain
from ..core.memory import Memory
from ..core.command_router import CommandRouter
from ..utils.logger import setup_logger

logger = setup_logger(__name__)

# Initialize Jarvis components
config = get_config()
brain = Brain(config=config)
memory = Memory(config=config)
router = CommandRouter(brain, memory, config)

# Create FastAPI app
app = FastAPI(
    title="Jarvis AI Assistant API",
    description="REST API for interacting with Jarvis AI Assistant",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
static_path = Path(__file__).parent.parent.parent / "static"
static_path.mkdir(exist_ok=True)
if static_path.exists():
    app.mount("/static", StaticFiles(directory=str(static_path)), name="static")


# Request/Response models
class ChatRequest(BaseModel):
    message: str
    context: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    response: str
    intent: Optional[str] = None
    entities: Optional[Dict[str, Any]] = None


class StatusResponse(BaseModel):
    status: str
    version: str
    skills_enabled: List[str]
    memory_enabled: bool


# API Routes
@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the web interface"""
    html_path = Path(__file__).parent.parent.parent / "static" / "index.html"
    if html_path.exists():
        with open(html_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse(content="<h1>Jarvis API</h1><p>Web interface not found. Use <a href='/docs'>/docs</a> for API documentation or <a href='/api/chat'>/api/chat</a> endpoint.</p>")


@app.get("/api/status", response_model=StatusResponse)
async def get_status():
    """Get Jarvis status"""
    enabled_skills = config.get("skills.enabled", [])
    memory_enabled = config.get("memory.enabled", True)
    
    return StatusResponse(
        status="running",
        version="1.0.0",
        skills_enabled=enabled_skills,
        memory_enabled=memory_enabled
    )


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Process a chat message"""
    try:
        # Route the message through Jarvis
        response_text = router.route(request.message)
        
        # Detect intent for response
        intent, entities = router.detect_intent(request.message)
        
        return ChatResponse(
            response=response_text,
            intent=intent,
            entities=entities
        )
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/memory/context")
async def get_context():
    """Get conversation context"""
    try:
        context = memory.get_context()
        return {"context": context}
    except Exception as e:
        logger.error(f"Memory error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/memory/context")
async def clear_context():
    """Clear conversation context"""
    try:
        memory.clear_context()
        return {"message": "Context cleared"}
    except Exception as e:
        logger.error(f"Memory error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/memory/preferences")
async def get_preferences():
    """Get user preferences"""
    try:
        return {"preferences": memory.preferences}
    except Exception as e:
        logger.error(f"Memory error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/memory/preferences")
async def set_preference(key: str, value: str):
    """Set a user preference"""
    try:
        memory.set_preference(key, value)
        return {"message": f"Preference '{key}' set to '{value}'"}
    except Exception as e:
        logger.error(f"Memory error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/skills")
async def get_skills():
    """Get list of available skills"""
    try:
        skills_info = []
        for skill in router.skills:
            skills_info.append({
                "name": skill.name,
                "description": skill.description,
                "enabled": skill.enabled,
                "keywords": skill.get_keywords(),
                "intents": skill.get_intents()
            })
        return {"skills": skills_info}
    except Exception as e:
        logger.error(f"Skills error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/docs")
async def api_docs():
    """Redirect to API documentation"""
    return {"docs_url": "/docs", "redoc_url": "/redoc"}


def run_server(host: str = "0.0.0.0", port: int = 8000):
    """Run the web server"""
    logger.info(f"Starting Jarvis web server on http://{host}:{port}")
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    run_server()

