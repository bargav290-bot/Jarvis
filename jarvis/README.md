# AI Jarvis Assistant

A comprehensive AI-powered voice assistant with modular architecture, supporting voice-first interaction, smart home control, and extensive automation capabilities.

## Features

- **Voice-First Interface**: Wake word detection ("Hey Jarvis") with real-time speech recognition
- **Hybrid AI**: OpenAI GPT-4/5 (primary) with local LLM fallback (Llama 3/Mixtral)
- **Smart Home Integration**: Home Assistant and MQTT support
- **Modular Skills**: Web search, system control, calendar, weather, email, and more
- **Memory System**: Persistent user preferences and conversation context

## Installation

1. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up configuration:
- Create a `.env` file in the jarvis directory with your API keys:
  ```
  OPENAI_API_KEY=your_openai_api_key_here
  OPENAI_MODEL=gpt-4-turbo-preview
  
  # Optional: Local LLM (Ollama)
  OLLAMA_BASE_URL=http://localhost:11434
  OLLAMA_MODEL=llama3
  
  # Optional: ElevenLabs TTS
  ELEVENLABS_API_KEY=your_elevenlabs_key
  ELEVENLABS_VOICE_ID=your_voice_id
  
  # Optional: Smart Home
  HOME_ASSISTANT_URL=http://localhost:8123
  HOME_ASSISTANT_TOKEN=your_token
  
  # Optional: Weather
  OPENWEATHERMAP_API_KEY=your_key
  ```
- Edit `config/config.yaml` with your settings (audio devices, model preferences, etc.)

4. Run Jarvis:
```bash
# Voice mode (from jarvis directory)
python run.py

# Or
python -m src.main

# Web interface with API
python run_web.py

# Or if installed as package
jarvis
```

## Web Interface

Jarvis includes a web interface with REST API:

- **Web UI**: Open `http://localhost:8000` in your browser
- **API Docs**: `http://localhost:8000/docs` (Swagger UI)
- **ReDoc**: `http://localhost:8000/redoc`

### API Endpoints

- `GET /api/status` - Get Jarvis status
- `POST /api/chat` - Send a message to Jarvis
- `GET /api/memory/context` - Get conversation context
- `DELETE /api/memory/context` - Clear conversation context
- `GET /api/skills` - List available skills

## Configuration

- **API Keys**: Set in `.env` file (OpenAI, ElevenLabs, etc.)
- **Model Selection**: Configure in `config/config.yaml`
- **Smart Home**: Add Home Assistant URL and MQTT broker details
- **Skills**: Enable/disable skills in `config/skills_config.yaml`

## Architecture

See the plan file for detailed architecture documentation.

## License

MIT

