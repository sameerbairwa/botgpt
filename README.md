# BOT GPT 🤖

A production-grade conversational AI backend with Open Chat and Grounded RAG capabilities, featuring a Streamlit frontend.

## 🚀 Features
- **Open Chat Mode**: Conversational AI with context management (Sliding Window & Summarization).
- **RAG Mode**: Document-based Q&A using ChromaDB.
- **Frontend**: User-friendly chat interface built with Streamlit.
- **Backend**: Fast, async API built with FastAPI.
- **Tech Stack**: LangChain, OpenAI GPT-4o, SQLite, ChromaDB.

## 🛠️ Setup

1.  **Clone & Install**
    ```bash
    git clone <repo>
    cd botgpt
    pip install -r requirements.txt
    pip install streamlit pypdf
    ```

2.  **Environment Variables**
    Create a `.env` file:
    ```bash
    OPENAI_API_KEY=sk-...
    DATABASE_URL=sqlite:///./botgpt.db
    LOG_LEVEL=INFO
    ```

## ▶️ Running the App

### Option 1: Quick Start Script
```bash
chmod +x run_demo.sh
./run_demo.sh
```

### Option 2: Manual Start
**Backend**:
```bash
uvicorn app.main:app --reload
```
**Frontend**:
```bash
streamlit run frontend/app.py
```

## 🧪 Testing

Run endpoints tests:
```bash
python3 -m pytest tests/
```

Run RAG verification script:
```bash
python3 scripts/verify_rag_case_study.py
```

## 🐳 Docker
Build and run the backend container:
```bash
docker build -t botgpt .
docker run -p 8000:8000 --env-file .env botgpt
```
