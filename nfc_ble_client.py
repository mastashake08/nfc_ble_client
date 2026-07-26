#!/usr/bin/env python3
"""
Extended NFC BLE Client matching iOS NFC Tools feature set.
"""

import asyncio
import sys
from bleak import BleakClient, BleakScanner

SERVICE_UUID = "4fafc201-1fb5-459e-8fcc-c5c9c331914b"
READ_CHAR_UUID = "beb5483e-36e1-4688-b7f5-ea07361b26a8"
WRITE_CHAR_UUID = "82910d19-21cb-40c2-901b-c743e498308d"

DEVICE_NAME = "XIAO-NFC-Bridge"

def notification_handler(sender, data: bytearray):
    try:
        decoded_msg = data.decode("utf-8")
    except UnicodeDecodeError:
        decoded_msg = data.hex()
    print(f"\n[NFC READ NOTIFICATION] >>> {decoded_msg}\n> ", end="", flush=True)

async def send_payload(client: BleakClient, payload: str):
    try:
        payload_bytes = payload.encode("utf-8")
        await client.write_gatt_char(WRITE_CHAR_UUID, payload_bytes, response=True)
        print(f"[SUCCESS] Payload queued on device: {payload}")
    except Exception as e:
        print(f"[ERROR] Failed to send payload: {e}")

def display_menu():
    print("\n--- NFC Tools (iOS Feature Suite) ---")
    print(" 1. Text / Standard Note")
    print(" 2. Web URL / Link")
    print(" 3. iOS Shortcut")
    print(" 4. Location (GEO Coordinates / Maps)")
    print(" 5. Wi-Fi Network Setup")
    print(" 6. Contact (vCard)")
    print(" 7. Phone Call / SMS / FaceTime")
    print(" 8. Social Profile / Payment Link (PayPal, Venmo, CashApp)")
    print(" 9. Crypto Wallet Address")
    print("10. Android App Record (AAR)")
    print("11. Custom Scheme / Raw Payload")
    print("12. Exit")

async def interactive_cli(client: BleakClient):
    loop = asyncio.get_event_loop()

    while True:
        display_menu()
        choice = await loop.run_in_executor(None, input, "Select option (1-12): ")
        choice = choice.strip()

        if choice == "1":
            text = await loop.run_in_executor(None, input, "Enter Text: ")
            if text: await send_payload(client, text)

        elif choice == "2":
            url = await loop.run_in_executor(None, input, "Enter URL: ")
            url = url.strip()
            if not url.startswith(("http://", "https://")): url = "https://" + url
            await send_payload(client, url)

        elif choice == "3":
            shortcut = await loop.run_in_executor(None, input, "Enter iOS Shortcut Name (Exact): ")
            if shortcut:
                formatted = f"shortcuts://run-shortcut?name={shortcut.strip()}"
                await send_payload(client, formatted)

        elif choice == "4":
            lat = await loop.run_in_executor(None, input, "Latitude: ")
            lon = await loop.run_in_executor(None, input, "Longitude: ")
            geo = f"geo:{lat.strip()},{lon.strip()}"
            await send_payload(client, geo)

        elif choice == "5":
            ssid = await loop.run_in_executor(None, input, "SSID (Network Name): ")
            auth = await loop.run_in_executor(None, input, "Auth (WPA/WEP/nopass) [default: WPA]: ") or "WPA"
            pwd = await loop.run_in_executor(None, input, "Password: ")
            wifi_str = f"WIFI:S:{ssid.strip()};T:{auth.strip()};P:{pwd.strip()};;"
            await send_payload(client, wifi_str)

        elif choice == "6":
            name = await loop.run_in_executor(None, input, "Full Name: ")
            phone = await loop.run_in_executor(None, input, "Phone: ")
            email = await loop.run_in_executor(None, input, "Email: ")
            vcard = f"BEGIN:VCARD\nVERSION:3.0\nN:{name}\nTEL:{phone}\nEMAIL:{email}\nEND:VCARD"
            await send_payload(client, vcard)

        elif choice == "7":
            print("a. Phone Call\nb. SMS\nc. FaceTime")
            sub = await loop.run_in_executor(None, input, "Type (a/b/c): ")
            num = await loop.run_in_executor(None, input, "Target Phone/Email: ")
            num = num.strip()
            if sub == "a": await send_payload(client, f"tel:{num}")
            elif sub == "b": await send_payload(client, f"sms:{num}")
            elif sub == "c": await send_payload(client, f"facetime:{num}")

        elif choice == "8":
            print("a. PayPal\nb. Venmo\nc. CashApp / Social Handle")
            sub = await loop.run_in_executor(None, input, "Select (a/b/c): ")
            handle = await loop.run_in_executor(None, input, "Username / Handle: ")
            handle = handle.strip().lstrip("@")
            if sub == "a": await send_payload(client, f"https://paypal.me/{handle}")
            elif sub == "b": await send_payload(client, f"https://venmo.com/{handle}")
            elif sub == "c": await send_payload(client, f"https://cash.app/${handle}")

        elif choice == "9":
            coin = await loop.run_in_executor(None, input, "Coin (bitcoin/ethereum): ")
            addr = await loop.run_in_executor(None, input, "Wallet Address: ")
            await send_payload(client, f"{coin.strip().lower()}:{addr.strip()}")

        elif choice == "10":
            pkg = await loop.run_in_executor(None, input, "Android Package Name: ")
            if pkg: await send_payload(client, f"aar:{pkg.strip()}")

        elif choice == "11":
            raw = await loop.run_in_executor(None, input, "Raw Payload: ")
            if raw: await send_payload(client, raw)

        elif choice == "12":
            print("Disconnecting...")
            break

async def main():
    print(f"Scanning for BLE device '{DEVICE_NAME}'...")
    device = await BleakScanner.find_device_by_filter(
        lambda d, ad: d.name and DEVICE_NAME in d.name, timeout=10.0
    )

    if not device:
        print(f"Device '{DEVICE_NAME}' not found.")
        sys.exit(1)

    async with BleakClient(device) as client:
        print(f"Connected to {device.address}")
        await client.start_notify(READ_CHAR_UUID, notification_handler)
        await interactive_cli(client)
        await client.stop_notify(READ_CHAR_UUID)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nExiting.")
