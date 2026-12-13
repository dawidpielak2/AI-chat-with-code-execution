# AI Chat with Code Execution

## Overview
An AI chat application that uses a stateless Ollama model for natural-language responses and Python code generation. The application manages conversation history and sends relevant context with each model request; generated code runs in an isolated Docker sandbox.

## Project Highlights
*   **Intent-based routing:** Every prompt first goes to a router, which chooses between a direct natural-language response and a code-execution workflow.
*   **Isolated code execution:** For computation tasks, a code agent generates Python and executes it inside a temporary Docker sandbox container—not directly on the host—with network access disabled and resource limits. On failure, it can revise and retry the code up to three times.
*   **Clear final responses:** A reporter turns either the direct model response or sandbox output into the answer returned to the user.
*   **Full-stack chat experience:** A browser client connects to a FastAPI backend, with conversations and messages persisted in MariaDB and `.txt` upload support.
*   **Tech stack:** Python, FastAPI, Docker, SQLAlchemy, MariaDB, Ollama.

## Architecture & Multi-Agent Data Flow
The system delegates tasks across specialized components to ensure a clean separation of concerns. The flow adapts dynamically based on the user's input:

### 1. The Components
*   **The Browser Client (`frontend/index.html`, `frontend/script.js`, `frontend/styles.css`):** Provides the chat interface, conversation list, and file-upload controls.
*   **The API (`main.py`):** Defines the FastAPI endpoints for chats, messages, and file uploads. It loads conversation history and passes requests to the router.
*   **The Request Router (`router.py`):** Uses Ollama to decide whether a request should receive a direct text response or go through code execution.
*   **The Code Agent (`code_agent.py`):** Generates Python code for execution requests and retries after execution errors.
*   **The Sandbox Broker (`broker.py`):** Starts a temporary Docker container for each code-execution attempt, applies execution limits, and collects its output. The container environment is defined in `Dockerfile.sandbox`.
*   **The Reporter (`reporter.py`):** Uses Ollama to turn a direct response or sandbox output into the final answer.
*   **File Handling (`file_manager.py`):** Validates and stages uploaded `.txt` files, then returns file metadata and a text preview to the API.
*   **Persistence (`database.py`, `models.py`, `init_db.py`):** Configures the MariaDB connection, defines conversation/message/upload records, and creates the database tables.
*   **The Language Model (Ollama):** Runs locally and is called by `router.py`, `code_agent.py`, and `reporter.py`. The model name is set in `config.env`.

### 2. Request Handling Scenarios
*   **Scenario A: Standard Text Prompt**
    The user sends a message through the browser client. `main.py` stores it and passes the conversation to `router.py`. For a text request, `reporter.py` calls Ollama to generate the response, which `main.py` stores and returns to the client. No code execution is triggered.
*   **Scenario B: Complex Logic / Code Execution**
    The user asks a question that requires computation. `router.py` selects the code path, and `code_agent.py` asks Ollama to generate a Python script. `broker.py` runs it in a temporary container based on `Dockerfile.sandbox`. If execution fails, `code_agent.py` sends the error back to Ollama and retries, up to three attempts. `reporter.py` then formats the execution output as the final response.
*   **Scenario C: `.txt` File Upload**
    The user uploads a document through the browser client. `main.py` passes it to `file_manager.py` for validation and staging, then stores its metadata and a system message using the database models. `reporter.py` can read small uploaded files directly. If the request is routed for code execution, `code_agent.py` generates a script and `broker.py` runs it in the sandbox with the file directory mounted.

---
### Known Limitations
*   **Hardware & Model Constraints:** The project relies on locally hosted LLMs (via Ollama). The utilized model have heavily constrained processing power, lower throughput, and strictly capped context windows. The 1000-character preview (by default) limit was explicitly engineered to prevent context overflow and memory exhaustion during local inference.
**Target Development Environment:** The project was developed, tested, and fine-tuned on **Windows Subsystem for Linux (WSL 2)** with Docker Desktop integration. Out-of-the-box execution on bare-metal Linux distributions is currently experimental due to host-level permission boundaries regarding the Docker socket (`/var/run/docker.sock`) and differences in host gateway resolution.
*   **Code Execution vs. Semantic Analysis:** The current architecture is a *Code Interpreter*, not a *Semantic Search* engine. The AI excels at statistical, structural, and mathematical analysis of files by generating Python scripts. However, it cannot perform deep semantic analysis (e.g., summarizing a 20-page story). A script attempting to read and print the entire document to standard output would immediately crash the model's limited context window.

## Quickstart & Usage

**Prerequisites:**
* Docker & Docker Compose installed (with WSL 2 integration enabled if on Windows)
* Ollama installed and running directly on the host machine

**Setup & Execution (on WSL):**

```bash
# 1. Clone the repository
git clone https://github.com/dawidpielak2/AI-chat-with-code-execution.git
cd AI-chat-with-code-execution

# 2. Create your local database environment file
cp .env.example .env
# Replace both placeholder passwords; for example, generate values with: openssl rand -hex 32
# Keep .env local; never commit it

# 3. Start Ollama on your host machine (skip if it is already running)
# Run this in a separate terminal and leave it running
ollama serve

# 4. Pull the model (in another terminal)
ollama pull llama3.1

# 5. Build and start the application (FastAPI backend + MariaDB + frontend)
# Docker Compose builds the backend image as part of this command
docker compose up --build -d

# 6. Create the database tables
docker compose exec -T backend python init_db.py

# 7. Build the reusable sandbox image if you plan to use code execution
# This is a one-time setup; each code execution runs in a temporary container
docker build -t ai-sandbox-image -f Dockerfile.sandbox .

# 8. Open the chat interface
# Visit http://localhost:3000 in your browser

# 9. Access the API documentation
# Visit http://localhost:8000/docs in your browser
```

On a new database volume, Compose creates the application database user from `.env`; the backend connects with that user instead of MariaDB root. If you already have a MariaDB volume, changing the values in `.env` does not change accounts in that existing database. Use the existing MariaDB root credentials to create the configured application user and grant it access to `DB_NAME` before restarting the backend. Do not delete the database volume unless you intentionally want to remove its data.

The committed `.env.example` contains placeholders only. Keep real passwords in your local `.env`, which is ignored by Git. Do not reuse the example values or commit `.env`.
