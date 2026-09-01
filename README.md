## Overview
AI Chatbot app with integrated chat history and ability to run and generate python code in secure sandbox:  

## Architecture & Multi-Agent Data Flow
The system delegates tasks across specialized components to ensure a clean separation of concerns. The flow adapts dynamically based on the user's input:

### 1. The Components
*   **The Orchestrator (FastAPI):** The main API gateway. It manages database sessions, handles ephemeral file storage, and routes data between the user, the AI, and the execution environment.
*   **The Brain (Local LLM / Ollama):** Analyzes prompts and decides whether to answer directly or generate Python code to solve complex problems or read large files.
*   **The Sandbox Executor:** An ephemeral, isolated Docker container spun up on-demand to execute AI-generated scripts safely.

### 2. Request Handling Scenarios
*   **Scenario A: Standard Text Prompt**
    The user asks a general question. The Orchestrator routes the prompt directly to the LLM. The LLM generates a natural language response, and the Orchestrator returns it to the user. No code execution is triggered.
*   **Scenario B: Complex Logic / Code Execution**
    The user asks a math problem or logic puzzle. The LLM determines it needs computation and generates a Python script. The Orchestrator intercepts this code and spins up the Sandbox Executor. The system features an **auto-correction loop**: if the code fails, the Orchestrator captures the error logs and feeds them back to the LLM. The AI reads these logs and iteratively debugs and rewrites the script (up to a maximum of 3 attempts). Once executed successfully in isolation, the final output is returned to the LLM to formulate an accurate response for the user.
*   **Scenario C: `.txt` File Upload**
    The user uploads a document. The Orchestrator saves the physical file to an ephemeral quarantine folder (destroyed upon system shutdown) and logs its metadata (path, session ID) in MariaDB. 
    *   The LLM is immediately provided with a text preview (e.g., the first 1000 characters) injected into the chat context. 
    *   If the user asks a question requiring the *rest* of the file, the LLM generates a Python script to read and analyze the file. The Orchestrator sends this script to the Sandbox Executor, which accesses the quarantine folder, processes the full document, and returns the extracted insights.
    ## this only works if file contains pure statistical and repetitive data, situation when user prompts a query concerning full contex of the file is not yet resolved 

---
### Known Limitations
*   **Hardware & Model Constraints:** The project relies on locally hosted LLMs (via Ollama). The utilized model have heavily constrained processing power, lower throughput, and strictly capped context windows. The 1000-character preview limit was explicitly engineered to prevent context overflow and memory exhaustion during local inference.
**Target Development Environment:** The project was developed, tested, and fine-tuned on **Windows Subsystem for Linux (WSL 2)** with Docker Desktop integration. Out-of-the-box execution on bare-metal Linux distributions is currently experimental due to host-level permission boundaries regarding the Docker socket (`/var/run/docker.sock`) and differences in host gateway resolution.
*   **Code Execution vs. Semantic Analysis:** The current architecture is a *Code Interpreter*, not a *Semantic Search* engine. The AI excels at statistical, structural, and mathematical analysis of files by generating Python scripts. However, it cannot perform deep semantic analysis (e.g., summarizing a 20-page story). A script attempting to read and print the entire document to standard output would immediately crash the model's limited context window.

## Quickstart & Usage

**Prerequisites:**
* Docker & Docker Compose installed (with WSL 2 integration enabled if on Windows)
* Ollama installed and running directly on the host machine

**Setup & Execution:**

```bash
# 1. Clone the repository
git clone [https://github.com/dawidpielak2/AI-chat-with-code-execution](https://github.com/dawidpielak2/AI-chat-with-code-execution) 
cd AI-chat-with-code-execution

# 2. Start the local LLM server and pull the model (on your host machine)
# Note: Ensure Ollama is running in the background before proceeding.
ollama pull llama3.1

# 3. Configure the environment
# rund the file creating database structure (use only onece)
python3 init_db.py

# 4. Build and spin up the infrastructure (FastAPI backend + MariaDB)
docker-compose up --build -d

# 5. Access the API
cd frontend/
python3 -m http.server 3000 
# The backend is now running. You can test endpoints and upload files via user intergace
# Open your browser and go to: http://localhost:3000