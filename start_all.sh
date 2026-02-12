#!/bin/bash

# Start Backend
echo "Starting Backend..."
uvicorn dashboard.backend.main:app --host 0.0.0.0 --port 8000 &

# Start Frontend
echo "Starting Frontend..."
streamlit run dashboard/frontend/app.py --server.port 8501 &

# Start Bot (Simulate Mode for Demo)
echo "Starting Crypto Bot (Simulate Mode)..."
python crypto_bot/src/main.py --mode simulate &

echo "All services started."
echo "Dashboard: http://localhost:8501"
echo "API: http://localhost:8000"

wait
