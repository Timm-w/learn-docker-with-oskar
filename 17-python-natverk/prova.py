"""Provkör dina funktioner i natverk.py. Kör:  python prova.py

Raden visar ditt svar och vad det ska bli. Ändra gärna och prova egna värden längst ner.
"""
import natverk

TESTER = [
    ("binart(192)", lambda: natverk.binart(192), "11000000"),
    ("binart(5)", lambda: natverk.binart(5), "00000101"),
    ("natmask(26)", lambda: natverk.natmask(26), "255.255.255.192"),
    ('natverksadress("192.168.10.77/26")', lambda: natverk.natverksadress("192.168.10.77/26"), "192.168.10.64"),
    ('broadcast("192.168.10.77/26")', lambda: natverk.broadcast("192.168.10.77/26"), "192.168.10.127"),
    ("antal_vardar(26)", lambda: natverk.antal_vardar(26), 62),
    ('samma_subnat("192.168.10.77", "192.168.10.130", 26)', lambda: natverk.samma_subnat("192.168.10.77", "192.168.10.130", 26), False),
    ('sla_upp("localhost")', lambda: natverk.sla_upp("localhost"), "127.0.0.1"),
    ('port_oppen("localhost", 1)', lambda: natverk.port_oppen("localhost", 1), False),
]

for text, funktion, ska in TESTER:
    try:
        svar = funktion()
        resultat = "RÄTT" if svar == ska else "FEL"
    except NotImplementedError:
        svar, resultat = "–", "(inte gjord än)"
    except Exception as fel:  # visa felet i stället för att krascha
        svar, resultat = f"{type(fel).__name__}: {fel}", "FEL"
    print(f"{text:55} ditt svar: {svar!s:20} ska bli: {ska!s:18} {resultat}")

print()
print("Prova själv:")
try:
    print('http_get("example.com", 80, "/") ->', natverk.http_get("example.com", 80, "/")[0])
except NotImplementedError:
    print("http_get är inte gjord än")
except OSError as fel:
    print("Nätverksfel:", fel)
