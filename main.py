import asyncio
from contextlib import asynccontextmanager
from datetime import datetime
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from simulator import engine_telemetry_data_generator
from pydantic import BaseModel, Field
from typing import List

class TelemetryPayload(BaseModel):
    timestamp: datetime
    rpm: int = Field(..., ge=0, le=10000, description="Engine RPM must be between 800 and 7000")
    speed: float = Field(..., ge=0, le=200, description="Vehicle speed in MPH")
    temp_c: float = Field(..., ge=-50.0, le=150.0, description="Engine temperature in Celsius")

current_vehicle_state = {
    "timestamp": datetime.now().isoformat(),
    "rpm": 0,
    "speed": 0,
    "temp_c": 0.0
}

# -- Websocket Manager --
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
    
    async def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
    
    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            await connection.send_json(message)

manager = ConnectionManager()


# Background Task
async def run_engine_sim():
    async for packet in engine_telemetry_data_generator():
        try:
            valid_data = TelemetryPayload(**packet)
            safe_data = valid_data.model_dump(mode="json")
            current_vehicle_state.update(safe_data)
            await manager.broadcast(safe_data)
        except ValueError as e:
            print(f"CRITICAL: Dropped invalid telemetry packet: {e}")

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Starting background engine simulation task...")
    engine_task = asyncio.create_task(run_engine_sim())
    yield

    engine_task.cancel()
    print("Background engine simulation task stopped.")

app = FastAPI(title="Vehicle Telemetry API", lifespan=lifespan)

# Endpoints
@app.get("/telemetry/current", response_model=TelemetryPayload)
async def get_current_telemetry():
    return current_vehicle_state

@app.websocket("/ws/telemetry")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print("Websocket client disconnected.")
