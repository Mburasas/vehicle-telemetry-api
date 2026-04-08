import asyncio
import random
from datetime import datetime, timezone

async def engine_telemetry_data_generator():
    rpm = 800
    speed = 0
    temp_c = 90

    target_rpm = 800


    while True:
        # Simulate driver input to change target RPM
        if random.random() < 0.05: # 5% chance to change target
            target_rpm = random.randint(800, 7000)

        # Simulate RPM changes towards target RPM
        if rpm < target_rpm:
            rpm += random.randint(50, 150)
        elif rpm > target_rpm:
            rpm -= random.randint(50, 150)
        rpm = max(800, min(7000, rpm)) # RPM limits

        # Rough calc on how fast the car should be going based on RPM
        target_speed = ((rpm -800) / 6200) * 120

        if speed < target_speed:
            speed += random.uniform(0.1, 0.5)
        elif speed > target_speed:
            speed -= random.uniform(0.1, 1.0)
        speed = max(0, min(120, speed)) # Speed limits

        # Simulate engine temperature changes
        # Engine cools toward 85C and heats up when RPM over 4000
        if rpm > 4000:
            temp_c += 0.05
        else:
            temp_c -= 0.05

        # Package telemetry data
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "rpm": rpm,
            "speed": speed,
            "temp_c": round(temp_c, 1)
        }
        yield payload
        await asyncio.sleep(0.1) # Simulate a 10Hz refresh rate (10 times per second)


async def main():
    print("Starting engine telemetry data generator...")
    try:
        async for telemetry_packet in engine_telemetry_data_generator():
            print(telemetry_packet)
    except KeyboardInterrupt:
        print("Engine shut down.")

if __name__ == "__main__":
    asyncio.run(main())
