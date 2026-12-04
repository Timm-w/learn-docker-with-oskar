"""Övning 19: chattbotens kommandon.

Här bestämmer du vad boten svarar. Funktionerna behöver ingen anslutning,
så du kan prova dem direkt:  python -c "from kommandon import *; print(svara('!hjalp'))"

Läs guiden först: guider/python-automatisering.md (avsnittet om chattboten)
"""
import random
from datetime import datetime

# Emojis som boten kan skicka (använd gärna dina egna från övning 12)
EMOJIS = [":katt:", ":hjarta:", ":val:"]


def rakna(uttryck):
    """Räkna ut ett uttryck med + - * / och parenteser, UTAN eval.

    rakna("2+3*4")   -> 14
    rakna("(1+2)*3") -> 9
    rakna("10-4-3")  -> 3
    rakna("7/2")     -> 3.5
    rakna("2+")      -> kastar ValueError

    Returnera ett heltal (int) när svaret är ett heltal.
    """
    raise NotImplementedError


def svara(text):
    """Botens svar på ett meddelande, eller None om boten inte ska svara.

    "!hjalp"        -> en text som listar kommandona (!tid, !rakna, !emoji, !hjalp)
    "!tid"          -> t.ex. "Klockan är 14:05"
    "!rakna 2+3*4"  -> en text med svaret, t.ex. "= 14"
    "!emoji"        -> en text med en emoji ur EMOJIS
    "hej"           -> None (boten svarar bara på kommandon)
    """
    raise NotImplementedError


def valkomna(namn):
    """Hälsningen när någon ansluter till chatten. Den ska innehålla namnet.

    valkomna("Anna") -> "Välkommen Anna! Skriv !hjalp för att se vad jag kan."
    """
    raise NotImplementedError
