import asyncio
import sys
from bleak import BleakScanner, BleakClient

# ESP32 BLE Device Configuration
DEVICE_NAME = "XIAO-NFC-Bridge"

# Configured UUIDs matching your ESP32 C++ firmware
SERVICE_UUID = "4fafc201-1fb5-459e-8fcc-c5c9c331914b"
READ_CHAR_UUID = "beb5483e-36e1-4688-b7f5-ea07361b26a8"   # Tag Reads / Notifications
WRITE_CHAR_UUID = "82910d19-21cb-40c2-901b-c743e498308d"  # Queued NFC Payload Write


def notification_handler(sender: int, data: bytearray):
    """Callback triggered whenever the ESP32 notifies us of a tag read or status update."""
    try:
        text = data.decode("utf-8", errors="replace")
        print(f"\n[ESP32 Notification] Raw ({len(data)} bytes): {data.hex()}")
        print(f"[ESP32 Notification] Text: {text}\n> ", end="")
    except Exception as e:
        print(f"\n[ESP32 Notification Error]: {e}\n> ", end="")


async def main():
    print(f"Scanning for BLE device: '{DEVICE_NAME}'...")
    
    device = await BleakScanner.find_device_by_name(DEVICE_NAME, timeout=10.0)
    
    if not device:
        print(f"Error: Could not find BLE device named '{DEVICE_NAME}'.")
        print("Ensure the ESP32 is powered on and actively advertising.")
        sys.exit(1)

    print(f"Found {device.name} [{device.address}]. Connecting...")

    async with BleakClient(device) as client:
        print(f"Connected to {device.name}!")

        # Subscribe to notifications from the ESP32 read characteristic
        try:
            await client.start_notify(READ_CHAR_UUID, notification_handler)
            print(f"Subscribed to notifications on {READ_CHAR_UUID}")
        except Exception as e:
            print(f"Note: Could not subscribe to notifications ({e}). Continuing...")

        print("\n--- XIAO NFC BLE Interactive Terminal ---")
        print("Type a payload to queue for NFC writing (e.g., 'https://github.com' or 'Hello World').")
        print("Type 'exit' or 'quit' to disconnect.\n")

        loop = asyncio.get_running_loop()

        while True:
            # Non-blocking console input inside the asyncio loop
            user_input = await loop.run_in_executor(None, input, "> ")
            cmd = user_input.strip()

            if cmd.lower() in ["exit", "quit"]:
                print("Disconnecting...")
                break

            if not cmd:
                continue

            # Convert text input into byte payload to send over BLE
            payload = cmd.encode("utf-8")
            
            try:
                # Send the payload to the ESP32 write characteristic
                await client.write_gatt_char(WRITE_CHAR_UUID, payload, response=True)
                print(f"[Sent {len(payload)} bytes to ESP32]: '{cmd}'")
            except Exception as e:
                print(f"[Error writing payload]: {e}")

        # Clean up subscription on exit
        try:
            await client.stop_notify(READ_CHAR_UUID)
        except Exception:
            pass

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nProgram terminated by user.")
