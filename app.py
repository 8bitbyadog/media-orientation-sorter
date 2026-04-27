import asyncio
import json
import os
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
from sorter import sort_media_files

app = FastAPI(title="Media Sorter API")

# Enable CORS for the React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class SortRequest(BaseModel):
    source_dir: str
    output_dir: Optional[str] = None
    move: bool = False
    tolerance: float = 0.05
    dry_run: bool = False
    threads: int = 8

@app.get("/api/health")
async def health():
    return {"status": "ok"}

@app.websocket("/ws/sort")
async def websocket_sort(websocket: WebSocket):
    await websocket.accept()
    try:
        data = await websocket.receive_text()
        params = SortRequest.parse_raw(data)
        
        # Validate path
        path = Path(params.source_dir).expanduser().resolve()
        if not path.exists() or not path.is_dir():
            await websocket.send_json({"type": "error", "message": f"Invalid directory: {params.source_dir}"})
            await websocket.close()
            return

        async def log_sender(msg: str):
            # Send log line to websocket
            await websocket.send_json({"type": "log", "message": msg})

        # Run sorter in a thread to keep websocket alive
        def run_sorter():
            return sort_media_files(
                source_dir=str(path),
                output_dir=params.output_dir,
                copy_files=not params.move,
                tolerance=params.tolerance,
                dry_run=params.dry_run,
                max_workers=params.threads,
                log_callback=lambda m: asyncio.run_coroutine_threadsafe(log_sender(m), loop)
            )

        loop = asyncio.get_event_loop()
        stats = await loop.run_in_executor(None, run_sorter)
        
        await websocket.send_json({"type": "done", "stats": stats})
        
    except WebSocketDisconnect:
        print("Client disconnected")
    except Exception as e:
        await websocket.send_json({"type": "error", "message": str(e)})
    finally:
        await websocket.close()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
