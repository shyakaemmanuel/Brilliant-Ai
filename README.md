# AI Chatbot with Tools - Flask Web App

This is a web-based chatbot built with Flask that uses OpenAI and MCPClient for tool-calling capabilities.

## Prerequisites

- Python 3.7+
- Ollama running locally (for OpenAI API)
- MCP server running (or use the mock implementation)

## Installation

1. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   venv\Scripts\activate  # On Windows
   ```

2. Install dependencies:
   ```bash
   pip install openai flask
   ```

   Note: `cn_mcp` is expected to be available. If not, the app uses a mock implementation.

## Running the App

1. Ensure Ollama is running on `http://localhost:11434`
2. Run the Flask app:
   ```bash
   python tool_call.py
   ```
3. Open your browser and go to `http://localhost:5000`

## Features

- Interactive web-based chat interface
- Tool calling with MCPClient integration
- Conversation memory across messages
- Error handling for invalid inputs and tool calls
- Responsive Bootstrap UI

## Architecture

- **Backend**: Flask handles routing and serves the chat interface
- **Frontend**: HTML/JS with jQuery for AJAX communication
- **AI**: OpenAI API for chat completions
- **Tools**: MCPClient for external tool execution
- **Memory**: In-memory conversation history

## API Endpoints

- `GET /`: Serves the chat interface
- `POST /chat`: Accepts JSON with `message` field, returns AI response

## Customization

- Modify the system prompt in `SYSTEM` variable
- Adjust memory window in `last4()` function
- Update tool validation in the chat function
- Customize UI in `templates/index.html`