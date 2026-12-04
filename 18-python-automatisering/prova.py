"""Provkör automatisering.py. Kör:  python prova.py

Starta gärna några tjänster först (t.ex. chatten), så att det finns något att kontrollera.
"""
import subprocess

import automatisering as a


def prova(text, funktion):
    try:
        print(text, "->", funktion())
    except NotImplementedError:
        print(text, "-> (inte gjord än)")
    except Exception as fel:  # visa felet i stället för att krascha
        print(text, "->", f"{type(fel).__name__}: {fel}")


prova('las_tjanster("tjanster.json")', lambda: a.las_tjanster("tjanster.json"))
prova('kontrollera("http://localhost:8081/")', lambda: a.kontrollera("http://localhost:8081/"))
try:
    print(a.rapport(a.kontrollera_alla(a.las_tjanster("tjanster.json"))))
except NotImplementedError:
    print("rapport är inte gjord än")

ut = subprocess.run(["docker", "ps", "-a", "--format", "{{json .}}"], capture_output=True, text=True).stdout
prova("tolka_docker_ps(...)", lambda: a.tolka_docker_ps(ut))
prova("stoppade(...)", lambda: a.stoppade(a.tolka_docker_ps(ut)))
prova('fraga_prometheus("http://localhost:9090", "up")', lambda: a.fraga_prometheus("http://localhost:9090", "up"))
