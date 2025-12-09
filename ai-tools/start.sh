#!/bin/bash

# Function to handle script exit
cleanup() {
    echo -e "\n🛑 Stopping services..."
    # Kill all child processes in the current process group
    kill $(jobs -p) 2>/dev/null
    exit
}

# Trap Ctrl+C (SIGINT) and SIGTERM
trap cleanup SIGINT SIGTERM

echo "🚀 Starting AI Video Generator..."

# 1. Start Backend
echo "📦 Starting Backend (FastAPI)..."
if [ -d "venv" ]; then
    source venv/bin/activate
else
    echo "⚠️  Virtual environment not found. Please run 'python3 -m venv venv && source venv/bin/activate && pip install -r backend/requirements.txt' first."
    exit 1
fi

# Run uvicorn in background
uvicorn backend.main:app --reload --port 8080 &
BACKEND_PID=$!
echo "✅ Backend running on http://localhost:8080"

# 2. Start Frontend
echo "🎨 Starting Frontend (Next.js)..."
cd frontend
nvm use 22 && npm run dev &
FRONTEND_PID=$!
echo "✅ Frontend running on http://localhost:3000"

# Wait for processes to keep script running
wait $BACKEND_PID $FRONTEND_PID
