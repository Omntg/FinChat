#!/usr/bin/env python
"""
Run script to start the FinChat FastAPI server.
Launches Uvicorn with the configured settings.
"""
import sys
from pathlib import Path

# Add the backend directory to Python path
backend_dir = Path(__file__).resolve().parent
sys.path.insert(0, str(backend_dir))

import uvicorn


def main():
    """Run the FinChat API server."""
    print("🚀 Starting FinChat API Server...")
    print(f"📁 Backend directory: {backend_dir}")
    print("📖 API Documentation: http://127.0.0.1:8000/docs")
    print("=" * 50)
    
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info"
    )


if __name__ == "__main__":
    main()
