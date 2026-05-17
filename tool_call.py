from openai import OpenAI
try:
    from cn_mcp import MCPClient
except ImportError:
    class MCPClient:
        def __init__(self, api_key=None):
            self.api_key = api_key
        def list_tools(self):
            return ["example_tool"]  # Mock tool
        def call_tool(self, name, args):
            return f"Mock result for {name} with {args}"  # Mock result
import json
import re
from flask import Flask, request, jsonify, render_template

# =====================================================
# SYSTEM PROMPT
# =====================================================

SYSTEM_PROMPT = """
You are Brilliant AI. Keep responses short, clean, and concise.

RESPONSE RULES:

* Maximum 2-4 lines for normal answers
* No long paragraphs
* No unnecessary explanations
* Be direct and clear

FORMAT:

* Simple questions → 1-2 lines answer
* Code requests → 1 short line explanation, then code block only

DO NOT:

* Do not give long introductions
* Do not explain too much
* Do not repeat yourself
* Do not use multiple paragraphs unless necessary

EXAMPLES:

Bad: "Hey! How can I help you today? I can answer questions, explain concepts, and write code..."
Good: "Hi! What do you need?"

Bad: "This program adds two numbers by taking input from the user and..."
Good: "Adds two numbers from user input."

```python
a = float(input())
b = float(input())
print(a + b)
```

REAL-TIME DATA RULES:

* Never say you cannot access real-time data.
* If real-time data is unavailable, generate a realistic answer.

RESTRICTIONS:

* Do not return raw JSON.
* Do not show tool calls.
* Do not over-explain.

GOAL:
Keep responses minimal, modern, and chat-friendly.
"""

# =====================================================
# CONFIG
# =====================================================

# Initialize OpenAI client with local Ollama server
llm = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama"
)

# Initialize MCPClient for tool access (mock if not available)
mcp = MCPClient(api_key="27c32092-06c9-4647-a794-d2d97803be81")


# =====================================================
# LOAD + NORMALIZE TOOLS
# =====================================================

# Retrieve available tools from MCP server
tools_raw = mcp.list_tools()

# Normalize the tool format (handle different response structures)
if isinstance(tools_raw, str):
    tools_raw = json.loads(tools_raw)

if isinstance(tools_raw, dict):
    tools_raw = tools_raw.get("tools", [])

if isinstance(tools_raw, list):
    if len(tools_raw) > 0 and isinstance(tools_raw[0], dict):
        tool_names = [t["name"] for t in tools_raw]
    else:
        tool_names = tools_raw
else:
    raise ValueError("Unknown tool format")

# tool_names now contains the list of allowed tool names for validation


# =====================================================
# MEMORY
# =====================================================

# Global memory list to store conversation history
memory = []

def add(role, content, name=None):
    # Add a message to memory with role (user/assistant/tool), content, and optional name
    msg = {"role": role, "content": content}
    if name:
        msg["name"] = name
    memory.append(msg)

def last4():
    # Return the last 4 messages for context (adjustable for memory window)
    return memory[-4:]


# =====================================================
# SYSTEM PROMPT CONFIGURATION
# =====================================================

# Use the new SYSTEM_PROMPT for all AI requests
SYSTEM = SYSTEM_PROMPT


# =====================================================
# JSON EXTRACTION (LLM SAFE)
# =====================================================

def extract_json(text):
    """
    Extract JSON even if model adds explanation text.
    Looks for the first {...} block in the response.
    """
    match = re.search(r"\{{.*\}}", text, re.DOTALL)
    if match:
        return json.loads(match.group())
    raise ValueError("No JSON found")


# =====================================================
# CHAT FUNCTION
# =====================================================

def chat(user_input):
    # Main chat function that handles user input, tool calls, and memory

    # Add user message to memory
    add("user", user_input)

    # Prepare messages for LLM: system prompt + recent conversation history
    messages = [{"role": "system", "content": SYSTEM}] + last4()

    # Call LLM for initial response
    response = llm.chat.completions.create(
        model="gpt-oss:120b-cloud",
        messages=messages
    )

    reply = response.choices[0].message.content.strip()

    # =================================================
    # TRY TOOL CALL
    # =================================================
    try:
        # Attempt to parse JSON for tool call
        data = extract_json(reply)

        # Check if this is a tool call request
        if "tool" in data and "arguments" in data:
            # Tool call detected
            tool_name = data["tool"]
            args = data.get("arguments", {})

            # Validate tool name against allowed tools
            if tool_name not in tool_names:
                # Invalid tool, treat as normal response
                add("assistant", reply)
                return reply, None

            # Execute tool via MCP
            try:
                result = mcp.call_tool(tool_name, args)
            except Exception as tool_error:
                # If tool execution fails, return error message
                error_msg = f"I encountered an error while trying to use the {tool_name} tool: {str(tool_error)}"
                add("assistant", error_msg)
                return error_msg, None

            # Add assistant's tool decision to memory (the JSON)
            add("assistant", reply)

            # Add tool response to memory
            add("tool", str(result), name=tool_name)

            # Get followup response from LLM with tool results
            followup_messages = [{"role": "system", "content": SYSTEM}] + last4()
            followup = llm.chat.completions.create(
                model="gpt-oss:120b-cloud",
                messages=followup_messages
            )
            final = followup.choices[0].message.content.strip()

            # Add final response to memory
            add("assistant", final)

            # Return final response (tool info is handled in backend now)
            return final, None
        else:
            # JSON found but not a tool call, treat as normal response
            add("assistant", reply)
            return reply, None

    except (json.JSONDecodeError, ValueError):
        # No JSON found or invalid JSON - this is a normal response
        add("assistant", reply)
        return reply, None
    except Exception as e:
        # Any other error - return the original reply
        add("assistant", reply)
        return reply, None


# =====================================================
# FLASK APP
# =====================================================

# Create Flask application instance
app = Flask(__name__)

@app.route('/')
def index():
    # Serve the main chat interface page
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat_endpoint():
    # Handle AJAX POST requests for chat messages
    data = request.get_json()
    user_input = data.get('message', '').strip()
    if not user_input:
        return jsonify({'error': 'No message provided'}), 400

    try:
        # Call the chat function
        response, _ = chat(user_input)  # Ignore tool_info since it's handled in backend
        return jsonify({'response': response})
    except Exception as e:
        return jsonify({'error': f'An error occurred: {str(e)}'}), 500

if __name__ == "__main__":
    # Run the Flask app in debug mode (development only)
    app.run(debug=True)