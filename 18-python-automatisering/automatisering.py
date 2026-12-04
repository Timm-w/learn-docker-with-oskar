"""Övning 18: Automatisering med Python.

Skriv din kod i funktionerna. Ta bort  raise NotImplementedError  när du börjar.
Prova med:  python prova.py

Läs guiden först: guider/python-automatisering.md
"""
import json
import time
import urllib.error
import urllib.parse
import urllib.request


# ---------------------------------------------------------------- Uppgift 1–4: hälsokontroll

def las_tjanster(fil):
    """Läs en JSON-fil med tjänster och returnera listan.

    tjanster.json:  [{"namn": "webb", "url": "http://localhost:8080/"}, ...]
    """
    raise NotImplementedError


def kontrollera(url, timeout=3):
    """Hämta adressen och returnera ett resultat:

    {"url": url, "ok": True, "status": 200, "ms": 12}       svarade (ok om statuskoden är 200–399)
    {"url": url, "ok": False, "status": 500, "ms": 8}        svarade med ett fel
    {"url": url, "ok": False, "status": None, "ms": None}    svarade inte alls
    """
    raise NotImplementedError


def kontrollera_alla(tjanster):
    """Kontrollera varje tjänst. Varje resultat ska också ha tjänstens namn:

    [{"namn": "webb", "url": ..., "ok": True, "status": 200, "ms": 12}, ...]
    """
    raise NotImplementedError


def rapport(resultat):
    """En rad per tjänst, som text:

    ✅ webb (200, 12 ms)
    ❌ api (svarar inte)
    """
    raise NotImplementedError


# ---------------------------------------------------------------- Uppgift 5–6: Docker

def tolka_docker_ps(text):
    """Tolka utskriften från  docker ps -a --format "{{json .}}"  (en JSON-rad per container).

    Returnera [{"namn": ..., "image": ..., "status": ...}, ...]  (fälten Names, Image och Status)
    """
    raise NotImplementedError


def stoppade(containrar):
    """Namnen på containrarna vars status börjar med "Exited"."""
    raise NotImplementedError


# ---------------------------------------------------------------- Uppgift 7: Prometheus

def fraga_prometheus(bas, uttryck):
    """Ställ en PromQL-fråga till Prometheus API och returnera [(etiketter, värde), ...].

    fraga_prometheus("http://localhost:9090", "up")
      -> [({"__name__": "up", "job": "nginx", ...}, 1.0), ...]

    Adressen är  bas + "/api/v1/query?query=" + uttrycket (URL-kodat).
    """
    raise NotImplementedError
