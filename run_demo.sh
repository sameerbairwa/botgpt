#!/bin/bash

# Kill running processes on exit
trap "kill 0" EXIT

echo "Starting Backend API (Port 8000)..."
uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!

sleep 5

echo "Starting Frontend Streamlit (Port 8501)..."
streamlit run frontend/app.py --server.port 8501 &
FRONTEND_PID=$!

echo "BotGPT is running!"
echo "Backend: http://localhost:8000/docs"
echo "Frontend: http://localhost:8501"

wait
