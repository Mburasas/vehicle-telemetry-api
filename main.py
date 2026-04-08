import asyncio
from contextlib import asynccontextmanager
from datetime import datetime
from fastapi import FastAPI
from simulator import engine_telemetry_data_generator
from pydantic import BaseModel, Field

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

# Background Task
async def run_engine_sim():
    async for packet in engine_telemetry_data_generator():
        try:
            valid_data = TelemetryPayload(**packet)
            current_vehicle_state.update(valid_data.model_dump(mode="json"))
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
@app.get("/")
async def health_check():
    return {"status:": "online", "service": "Vehicle Telemetry API"}

@app.get("/telemetry/current")
async def get_current_telemetry():
    return current_vehicle_state