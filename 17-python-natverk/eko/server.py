"""Övning 17, uppgift 10–11: en ekoserver.

Servern lyssnar på TCP-port 7000. Varje rad som en klient skickar ska skickas tillbaka med STORA bokstäver:
    klienten skickar  hej\n   ->  servern svarar  HEJ\n

Kör den i en container (se README.md), eller direkt:  python server.py
"""
import socket

# 1. Skapa en TCP-socket, och låt porten återanvändas direkt efter omstart
server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

# 2. Lyssna på alla adresser, port 7000
# TODO: server.bind(...) och server.listen()

print("Ekoservern lyssnar på port 7000")

# 3. Vänta på klienter, en i taget (uppgift 11: flera samtidigt med trådar)
while True:
    # TODO: anslutning, adress = server.accept()
    # TODO: läs rader och skicka tillbaka dem med .upper()
    break
