"""En liten WebSocket-klient (bara Pythons standardbibliotek).

Används av kontrollerna för chatten: ansluter som en webbläsare skulle göra,
skickar textmeddelanden och läser det som servern skickar tillbaka.
"""
import base64
import os
import socket
import struct
import time


class WsFel(Exception):
    pass


class WsKlient:
    def __init__(self, vard, port=80, sokvag="/ws", timeout=5.0):
        self.sock = socket.create_connection((vard, port), timeout=timeout)
        self.sock.settimeout(timeout)
        nyckel = base64.b64encode(os.urandom(16)).decode()
        fraga = (
            f"GET {sokvag} HTTP/1.1\r\n"
            f"Host: {vard}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {nyckel}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(fraga.encode())
        svar = b""
        while b"\r\n\r\n" not in svar:
            bit = self.sock.recv(4096)
            if not bit:
                raise WsFel("Servern stängde anslutningen direkt.")
            svar += bit
        huvud, _, self.buffert = svar.partition(b"\r\n\r\n")
        forsta = huvud.split(b"\r\n")[0].decode(errors="replace")
        if " 101 " not in forsta + " ":
            raise WsFel(f"Ingen WebSocket: servern svarade {forsta.strip()}")

    def skicka(self, text):
        data = text.encode()
        mask = os.urandom(4)
        langd = len(data)
        if langd < 126:
            huvud = struct.pack("!BB", 0x81, 0x80 | langd)
        elif langd < 65536:
            huvud = struct.pack("!BBH", 0x81, 0x80 | 126, langd)
        else:
            huvud = struct.pack("!BBQ", 0x81, 0x80 | 127, langd)
        maskad = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
        self.sock.sendall(huvud + mask + maskad)

    def _las(self, antal):
        while len(self.buffert) < antal:
            bit = self.sock.recv(65536)
            if not bit:
                raise WsFel("Anslutningen stängdes.")
            self.buffert += bit
        ut, self.buffert = self.buffert[:antal], self.buffert[antal:]
        return ut

    def ta_emot(self, timeout=3.0):
        """Nästa textmeddelande, eller None om inget kom inom tiden."""
        slut = time.time() + timeout
        while True:
            kvar = slut - time.time()
            if kvar <= 0:
                return None
            self.sock.settimeout(kvar)
            try:
                b1, b2 = self._las(2)
            except (socket.timeout, TimeoutError):
                return None
            opkod = b1 & 0x0F
            langd = b2 & 0x7F
            if langd == 126:
                langd = struct.unpack("!H", self._las(2))[0]
            elif langd == 127:
                langd = struct.unpack("!Q", self._las(8))[0]
            if b2 & 0x80:
                mask = self._las(4)
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(self._las(langd)))
            else:
                data = self._las(langd)
            if opkod == 0x1:
                return data.decode(errors="replace")
            if opkod == 0x8:
                raise WsFel("Servern stängde anslutningen.")
            if opkod == 0x9:  # ping: svara pong
                self.sock.sendall(struct.pack("!BB", 0x8A, 0x80 | len(data)) + b"\0\0\0\0" + data)

    def alla(self, timeout=1.5):
        """Alla meddelanden som kommer inom tiden."""
        lista = []
        while True:
            m = self.ta_emot(timeout)
            if m is None:
                return lista
            lista.append(m)

    def stang(self):
        try:
            self.sock.sendall(struct.pack("!BB", 0x88, 0x80) + b"\0\0\0\0")
        except OSError:
            pass
        self.sock.close()
