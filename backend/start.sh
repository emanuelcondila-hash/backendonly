#!/bin/bash

# Start script for MTC Backend
echo "🚀 Starting MTC Backend Server..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "📦 Installing dependencies..."
pip install -r requirements.txt

# Start server
echo "✅ Starting FastAPI server on port 8001..."
uvicorn server:app --host 0.0.0.0 --port 8001 --reload

deactivate
