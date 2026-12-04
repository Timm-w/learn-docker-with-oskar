"""Övning 19: chattboten.

Boten är en egen tjänst i chatt/compose.yaml. Den ansluter till chattservern
med WebSocket, precis som webbsidan, och svarar på kommandon.
Vad den svarar bestämmer du i kommandon.py.

Prova utan Docker (när chatten kör, med  pip install websockets):
    set CHATT_URL=ws://localhost:8081/ws        (PowerShell: $env:CHATT_URL="ws://localhost:8081/ws")
    python bot.py
"""
import asyncio
import json
import os
import time

import websockets

from kommandon import svara, valkomna

URL = os.environ.get("CHATT_URL", "ws://chattserver:3000")
NAMN = os.environ.get("BOT_NAMN", "Bot")


async def skicka(ws, text):
    await ws.send(json.dumps({"typ": "meddelande", "namn": NAMN, "text": text}))


async def kor():
    start = time.time() * 1000      # svara inte på gamla meddelanden i historiken
    async with websockets.connect(URL) as ws:
        print("Ansluten till", URL)
        await ws.send(json.dumps({"typ": "hej", "namn": NAMN}))
        async for data in ws:
            try:
                m = json.loads(data)
            except json.JSONDecodeError:
                continue

            # Uppgift 8: när någon ansluter ({"typ": "anslot", "namn": ...}) ska boten hälsa med valkomna(...)
            # TODO

            if m.get("typ") == "meddelande" and m.get("namn") != NAMN and m.get("tid", start) >= start:
                svar = svara(str(m.get("text", "")))
                if svar:
                    await skicka(ws, svar)


async def main():
    # Försök igen om anslutningen bryts (t.ex. när chattservern startar om)
    while True:
        try:
            await kor()
        except (OSError, websockets.ConnectionClosed) as fel:
            print("Tappade anslutningen:", fel)
        await asyncio.sleep(2)


asyncio.run(main())
