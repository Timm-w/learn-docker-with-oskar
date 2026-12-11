#!/usr/bin/env python3
"""Kontrollerar Docker-övningarna (autorättningen).

Samma kontroller körs på två ställen:
  - i Kursappen, varje gång eleven sparar en fil
  - i GitHub Actions, varje gång eleven pushar

Användning:
  python3 kontroll.py                 kontrollera alla övningar, skriv resultatet på skärmen
  python3 kontroll.py 03 06           bara övning 05 och 06
  python3 kontroll.py --json fil      spara resultatet som JSON
  python3 kontroll.py --progression fil.json     skriv progressionsraden (för läraren)
  python3 kontroll.py --sammanfattning fil.json  skriv en tabell (för GitHub Actions)
  python3 kontroll.py --detaljer fil.json        skriv varje uppgift med meddelande (för lärarpanelen)

Testernas namn börjar alltid med övningens nummer, t.ex. "03 · Uppgift 2 · Ny sida om.html".
"""
import argparse
import contextlib
import http.server
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verktyg import (Fel, InfraFel, Miljo, ar_cidr, ar_ipv4, ar_nginx, fingeravtryck, compose_config, docker, hamta, hitta_tjanst,  # noqa: E402
                     json_eller_none, kraver_docker, las_fil, las_svar, metric, miljovariabler, normalisera,
                     port_par, publicerade, sista_rad, tolka_metrics, tolka_run, vanta)
from wsklient import WsFel, WsKlient  # noqa: E402

ROT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

OVNINGAR = {
    "01": ("01-hej-docker", "Hej Docker"),
    "02": ("02-nginx-container", "Din första nginx-container"),
    "03": ("03-ip-och-subnat", "IP-adresser och subnät"),
    "04": ("04-portar-och-protokoll", "Portar och protokoll"),
    "05": ("05-egen-hemsida-volym", "Egen hemsida med volym"),
    "06": ("06-dockerfile", "Bygg en egen image"),
    "07": ("07-inuti-containern", "Titta in i containern"),
    "08": ("08-nginx-config", "nginx-konfiguration"),
    "09": ("09-docker-natverk", "Docker-nätverk"),
    "10": ("10-docker-compose", "Docker Compose"),
    "11": ("11-chatten", "Chatten"),
    "12": ("12-egna-emojis", "Egna emojis i chatten"),
    "13": ("13-anpassa-chatten", "Anpassa chatten"),
    "14": ("14-prometheus", "Prometheus"),
    "15": ("15-grafana", "Grafana"),
    "16": ("16-overvaka-chatten", "Övervaka chatten"),
    "17": ("17-python-natverk", "Python och nätverk"),
    "18": ("18-python-automatisering", "Automatisering med Python"),
    "19": ("19-chattbot", "Chattbot i Python"),
}


class Ovning:
    """Håller ordning på uppgifterna i en övning. Alla uppgifter finns alltid med i resultatet."""

    def __init__(self, nr, uppgifter, ordning=None):
        """uppgifter: titlarna. En titel som börjar med "Fråga 3 · " eller "Uppgift 2 · " visas så,
        annars får den "Uppgift <nummer> · ". ordning: i vilken ordning de visas (samma som i README)."""
        self.nr = nr
        self.ordning = ordning
        Ovning.senaste = self
        self.mapp = os.path.join(ROT, OVNINGAR[nr][0])
        self.titlar = uppgifter
        self.resultat = {i: (False, "Inte gjord än.") for i in range(1, len(uppgifter) + 1)}
        self.satta = set()
        self.avbruten = None

    def satt(self, i, ok, meddelande=""):
        self.resultat[i] = (bool(ok), "" if ok else (meddelande or "Inte rätt än."))
        self.satta.add(i)

    def fel(self, uppgifter, meddelande):
        """Sätter flera uppgifter som inte godkända med samma förklaring (om de inte redan är satta)."""
        for i in uppgifter:
            if i not in self.satta:
                self.satt(i, False, meddelande)

    def resten(self, meddelande):
        self.fel(range(1, len(self.titlar) + 1), meddelande)

    def etikett(self, i):
        t = self.titlar[i - 1]
        return t if re.match(r"(Fråga|Uppgift) \d+ · ", t) else f"Uppgift {i} · {t}"

    def tester(self):
        ordning = self.ordning or range(1, len(self.titlar) + 1)
        return [{"namn": f"{self.nr} · {self.etikett(i)}", "nr": self.nr, "ok": self.resultat[i][0],
                 "meddelande": self.resultat[i][1]} for i in ordning]


def fraga(o, uppgift, svarsnr, svar, test, ledtrad):
    text = normalisera(svar.get(svarsnr, ""))
    if not text:
        o.satt(uppgift, False, f"Fråga {svarsnr} i {os.path.basename(o.mapp)}/svar.txt är inte besvarad.")
    else:
        o.satt(uppgift, test(text), ledtrad)


BILDTYPER = (".png", ".jpg", ".jpeg", ".gif", ".webp")
MAX_BILD_MB = 5


def ar_bild(sokvag):
    try:
        with open(sokvag, "rb") as f:
            borjan = f.read(12)
    except OSError:
        return False
    return (borjan.startswith(b"\x89PNG") or borjan.startswith(b"\xff\xd8") or borjan.startswith(b"GIF8")
            or (borjan.startswith(b"RIFF") and borjan[8:12] == b"WEBP"))


def bildfel(mapp, namn):
    """Finns <mapp>/bilder/<namn>.png (eller .jpg ...) och är det en riktig bild? Ger None, eller vad som är fel."""
    bildmapp = os.path.join(mapp, "bilder")
    relativ = os.path.relpath(os.path.join(bildmapp, namn), ROT).replace(os.sep, "/")
    traffar = [os.path.join(bildmapp, namn + typ) for typ in BILDTYPER if os.path.isfile(os.path.join(bildmapp, namn + typ))]
    if not traffar:
        liknande = sorted(f for f in (os.listdir(bildmapp) if os.path.isdir(bildmapp) else []) if not f.lower().endswith(".md"))
        tips = f" I mappen finns: {', '.join(liknande[:5])}. Stämmer namnet exakt?" if liknande else ""
        return f"Spara bilden som {relativ}.png (eller .jpg).{tips}"
    fil = traffar[0]
    if not ar_bild(fil):
        return f"{os.path.basename(fil)} är ingen bild. Spara den som .png eller .jpg från Klippverktyget."
    if os.path.getsize(fil) > MAX_BILD_MB * 1024 * 1024:
        return f"{os.path.basename(fil)} är större än {MAX_BILD_MB} MB. Spara den som .jpg, eller ta ett mindre skärmklipp."
    return None


def bild(o, uppgift, mapp, namn):
    fel = bildfel(mapp, namn)
    o.satt(uppgift, fel is None, fel or "")
    return fel is None


def innehaller(*ord):
    return lambda t: all(o in t for o in ord)


def nagot_av(*ord):
    return lambda t: any(o in t for o in ord)


def ar_kommando(text, *delar):
    t = " " + re.sub(r"\s+", " ", text) + " "
    return all(re.search(d, t) for d in delar)


# =========================================================================== 01

def kontroll_01():
    o = Ovning("01", [
        "Fråga 1 · Första raden från hello-world",
        "Fråga 2 · Kommandot som listar alla containrar",
        "Fråga 3 · Varifrån imagen hämtades",
        "Fråga 4 · Flaggan som tar bort containern när den avslutas",
        "Fråga 5 · Operativsystemet i alpine-containern",
    ])
    s = las_svar(o.mapp)
    fraga(o, 1, 1, s, nagot_av("hello from docker"), "Kopiera första raden som hello-world skriver ut.")
    fraga(o, 2, 2, s, lambda t: ar_kommando(t, r" docker (container )?(ps|ls) ", r" (-a|--all) "),
          "Kommandot ska lista även stoppade containrar. Vilken flagga behövs till docker ps?")
    fraga(o, 3, 3, s, nagot_av("docker hub", "dockerhub", "hub.docker", "registry", "register"),
          "Vad heter tjänsten på internet där Docker hämtar images?")
    fraga(o, 4, 4, s, lambda t: "--rm" in t, "Titta i tabellen med flaggor i uppgift 4.")
    fraga(o, 5, 5, s, nagot_av("alpine"), "Läs raden ID= i /etc/os-release inne i containern.")
    return o


# =========================================================================== 02

def kontroll_02():
    o = Ovning("02", [
        "Fråga 1 · Startkommandot för nginx",
        "Fråga 1 · Startkommandot startar en fungerande nginx",
        "Fråga 2 · Kolumnen PORTS",
        "Fråga 4 · Felet när porten är upptagen",
        "Fråga 5 · Ta bort två containrar med ett kommando",
        "Fråga 3 · Visa loggarna för webb",
    ], ordning=[1, 2, 3, 6, 4, 5])
    s = las_svar(o.mapp)
    run = tolka_run(s.get(1, ""))
    if not s.get(1):
        o.fel([1, 2], "Fråga 1 i svar.txt är inte besvarad.")
    elif not run:
        o.fel([1, 2], "Fråga 1 ska vara ett helt kommando som börjar med docker run.")
    else:
        problem = []
        if not run["detach"]:
            problem.append("-d saknas")
        if run["namn"] != "webb":
            problem.append("containern ska heta webb (--name webb)")
        if ("8080", 80) not in [port_par(p) for p in run["portar"]]:
            problem.append("port 8080 på datorn ska gå till port 80 i containern (-p 8080:80)")
        if not ar_nginx(run["image"]):
            problem.append("imagen ska vara nginx:alpine")
        o.satt(1, not problem, "; ".join(problem).capitalize() + ".")
        if ar_nginx(run["image"]):
            try:
                kraver_docker()
                with Miljo("02") as m:
                    namn = m.kor(run["image"], alias="webb")
                    vard = m.adress(namn, "webb")
                    svar = vanta(lambda: (lambda r: r if r.status == 200 else None)(hamta(f"http://{vard}/")), 20)
                    o.satt(2, svar and "nginx" in svar.text.lower(), "nginx svarade inte med sin startsida.")
            except Fel as fel:
                o.satt(2, False, str(fel))
        else:
            o.satt(2, False, "Kommandot startar inte nginx.")
    fraga(o, 3, 2, s, lambda t: "8080->80" in t.replace(" ", ""), "Kopiera det som står i kolumnen PORTS, t.ex. 0.0.0.0:8080->80/tcp.")
    fraga(o, 4, 4, s, nagot_av("already allocated", "already in use", "redan"), "Kopiera den viktigaste delen av felmeddelandet.")
    fraga(o, 5, 5, s, lambda t: ar_kommando(t, r" docker (container )?rm ", r" (-f|--force) ", r" webb1 ", r" webb2 "),
          "Ett kommando som tar bort både webb1 och webb2, även om de kör.")
    fraga(o, 6, 3, s, lambda t: ar_kommando(t, r" docker (container )?logs ", r" webb "), "Vilket kommando visar vad en container har skrivit ut?")
    return o


# =========================================================================== 03 IP-adresser

def facit(*avtryck):
    """Test för räknefrågor: svaret jämförs med fingeravtryck (facit står inte i klartext)."""
    return lambda t: fingeravtryck(t) in avtryck


SKRIV_BARA = " Skriv bara svaret, utan förklaring."


def kontroll_03():
    o = Ovning("03", [f"Fråga {i} · {t}" for i, t in enumerate([
        "192 binärt", "10101100 decimalt", "Antal bitar i en IPv4-adress",
        "Är 10.4.17.200 privat?", "Är 8.8.8.8 privat?", "Namnet på 127.0.0.1",
        "Nätmasken för /26", "Nätverksadressen", "Broadcastadressen", "Antal användbara adresser",
        "Första användbara adressen", "Sista användbara adressen", "Samma subnät?",
        "Prefix för fyra subnät", "Det tredje subnätets nätverksadress",
        "Din dators adress med prefix", "Dockers nät bridge",
    ], 1)])
    s = las_svar(o.mapp)
    fraga(o, 1, 1, s, facit("bb10f5c8d8f94043"), "Åtta bitar: 128 64 32 16 8 4 2 1." + SKRIV_BARA)
    fraga(o, 2, 2, s, facit("4b2e9eff44d6b793"), "Lägg ihop värdena för bitarna som är 1." + SKRIV_BARA)
    fraga(o, 3, 3, s, facit("38042fcf5f006095"), "Fyra oktetter med 8 bitar var." + SKRIV_BARA)
    fraga(o, 4, 4, s, lambda t: t.startswith("privat"), "Jämför med tabellen i del B.")
    fraga(o, 5, 5, s, lambda t: t.startswith("publik"), "Jämför med tabellen i del B.")
    fraga(o, 6, 6, s, nagot_av("localhost", "loopback"), "Vad skriver du i webbläsaren för att nå din egen dator?")
    fraga(o, 7, 7, s, facit("5ac11fabd1691b67"), "26 ettor följda av 6 nollor, skrivet som fyra tal." + SKRIV_BARA)
    fraga(o, 8, 8, s, facit("18668e1922a16887"), "Vilket block om 64 ligger 77 i?" + SKRIV_BARA)
    fraga(o, 9, 9, s, facit("da463b47bc93b7fe"), "Den sista adressen i samma block." + SKRIV_BARA)
    fraga(o, 10, 10, s, facit("66ec207b2ced3795"), "2⁶ adresser, minus nätverks- och broadcastadressen." + SKRIV_BARA)
    fraga(o, 11, 11, s, facit("935d6440a9df3135"), "Adressen efter nätverksadressen." + SKRIV_BARA)
    fraga(o, 12, 12, s, facit("7b03724c28a92bbf"), "Adressen före broadcastadressen." + SKRIV_BARA)
    fraga(o, 13, 13, s, lambda t: t.startswith("nej"), "Vilket block om 64 ligger 130 i?")
    fraga(o, 14, 14, s, facit("67805034ee6e3973", fingeravtryck("26")), "Fyra subnät kräver två bitar till." + SKRIV_BARA)
    fraga(o, 15, 15, s, facit("fbe280015d1d678d"), "Subnäten börjar på .0, .64, ..." + SKRIV_BARA)
    fraga(o, 16, 16, s, lambda t: ar_cidr(t), "Skriv adressen och prefixet, t.ex. 192.168.1.23/24.")
    fraga(o, 17, 17, s, lambda t: ar_cidr(t, maste_vara_natverk=True), "Kopiera värdet på raden Subnet, t.ex. 172.17.0.0/16.")
    return o


# =========================================================================== 04 portar och protokoll

def kontroll_04():
    o = Ovning("04", [f"Fråga {i} · {t}" for i, t in enumerate([
        "HTTP använder", "DNS använder", "Porten för HTTP", "Porten för HTTPS", "Porten för SSH",
        "Högsta portnumret", "En adress från nslookup", "Metoden curl använde",
        "Statuskoden för en sida som inte finns", "Headern med serverns namn", "Första raden i HTTP-svaret",
        "Tillståndet för port 8080", "Statuskoden för WebSocket",
    ], 1)])
    s = las_svar(o.mapp)
    fraga(o, 1, 1, s, facit("7f8a075e1afb95cc"), "Svara TCP eller UDP.")
    fraga(o, 2, 2, s, facit("b9326c55d195642e"), "Svara TCP eller UDP.")
    fraga(o, 3, 3, s, facit("02facb486ecf4266"), "Läs tabellen med välkända portar i guiden." + SKRIV_BARA)
    fraga(o, 4, 4, s, facit("7c48df297905988f"), "Läs tabellen med välkända portar i guiden." + SKRIV_BARA)
    fraga(o, 5, 5, s, facit("40ef656d8e7ce6b3"), "Läs tabellen med välkända portar i guiden." + SKRIV_BARA)
    fraga(o, 6, 6, s, facit("65a20425304b9cc4"), "Ett portnummer är ett 16-bitars tal." + SKRIV_BARA)
    fraga(o, 7, 7, s, ar_ipv4, "Skriv en IPv4-adress, fyra tal med punkter emellan.")
    fraga(o, 8, 8, s, facit("649b4be00e07bfc4"), "Första ordet på raden som börjar med >." + SKRIV_BARA)
    fraga(o, 9, 9, s, facit("02a1542e41789773"), "Prova curl.exe -I mot en adress som inte finns." + SKRIV_BARA)
    fraga(o, 10, 10, s, nagot_av("server"), "Leta bland raderna som curl.exe -I skriver ut.")
    fraga(o, 11, 11, s, facit("893e57e3a877d018"), "Kopiera hela första raden som nc skriver ut.")
    fraga(o, 12, 12, s, nagot_av("listen"), "Kopiera värdet i kolumnen State.")
    fraga(o, 13, 13, s, facit("57252f70a7d75a7e"), "Läs avsnittet om WebSocket i guiden." + SKRIV_BARA)
    return o


# =========================================================================== 05

def kontroll_05():
    o = Ovning("05", [
        "Uppgift 2 · Egen rubrik i index.html",
        "Uppgift 3 · Ny sida om.html",
        "Fråga 1 · Kommandot med volym",
        "Fråga 1 · Volymen är skrivskyddad (:ro)",
        "Uppgift 3 · nginx visar din sida",
        "Fråga 2 · Filerna finns kvar när containern är borta",
    ], ordning=[3, 4, 1, 2, 5, 6])
    html = os.path.join(o.mapp, "html")
    index = las_fil(html, "index.html") or ""
    rubrik = re.search(r"<h1[^>]*>(.*?)</h1>", index, re.S | re.I)
    rubrik = re.sub(r"<[^>]+>", "", rubrik.group(1)).strip() if rubrik else ""
    if not index:
        o.satt(1, False, "html/index.html saknas.")
    else:
        o.satt(1, rubrik and "Hej från min container" not in rubrik, "Byt texten i <h1> mot en egen rubrik.")
    om = las_fil(html, "om.html")
    o.satt(2, om and re.search(r"<h1", om, re.I), "Skapa html/om.html med en rubrik (<h1>).")

    s = las_svar(o.mapp)
    run = tolka_run(s.get(1, ""))
    if not s.get(1):
        o.fel([3, 4], "Fråga 1 i svar.txt är inte besvarad.")
    elif not run:
        o.fel([3, 4], "Fråga 1 ska vara ett helt docker run-kommando.")
    else:
        vol = [v for v in run["volymer"] if ":/usr/share/nginx/html" in v.replace("\\", "/")]
        ratt_kalla = [v for v in vol if re.search(r"html/?:/usr/share/nginx/html", v.replace("\\", "/"))]
        o.satt(3, ratt_kalla and ("8080", 80) in [port_par(p) for p in run["portar"]] and ar_nginx(run["image"]),
               "Kommandot ska ha -p 8080:80, montera mappen html till /usr/share/nginx/html och använda nginx:alpine.")
        o.satt(4, any(v.rstrip().endswith(":ro") for v in vol), "Lägg till :ro sist i -v så att containern bara får läsa.")
    fraga(o, 6, 2, s, lambda t: t.startswith("ja"), "Svara ja eller nej, och förklara varför.")

    if index and om:
        try:
            kraver_docker()
            with Miljo("05") as m:
                namn = m.kor("nginx:alpine", alias="webb", filer=[(html, "/usr/share/nginx/html")])
                vard = m.adress(namn, "webb")
                start = vanta(lambda: (lambda r: r if r.status == 200 else None)(hamta(f"http://{vard}/")), 20)
                sida = hamta(f"http://{vard}/om.html")
                o.satt(5, start and rubrik in start.text and sida.status == 200,
                       "nginx visade inte din index.html och om.html.")
        except Fel as fel:
            o.satt(5, False, str(fel))
    else:
        o.satt(5, False, "Gör uppgift 1 och 2 först.")
    return o


# =========================================================================== 06

def kontroll_06():
    o = Ovning("06", [
        "Uppgift 1 · Dockerfile utgår från nginx:alpine",
        "Uppgift 2 · Imagen går att bygga",
        "Uppgift 1 · Etiketten maintainer",
        "Uppgift 1 · Imagen dokumenterar port 80",
        "Uppgift 3 · Sidan visar Version 2.0",
        "Uppgift 5 · .dockerignore utesluter README.md",
        "Fråga 1 · Vad punkten i docker build betyder",
    ], ordning=[1, 3, 4, 2, 7, 5, 6])
    df = las_fil(o.mapp, "Dockerfile")
    if not df:
        o.satt(1, False, "Dockerfile saknas.")
    else:
        rader = [r.strip() for r in df.splitlines() if r.strip() and not r.strip().startswith("#")]
        o.satt(1, rader and re.match(r"FROM\s+nginx:alpine\b", rader[0], re.I), "Första raden ska vara FROM nginx:alpine.")
    ign = las_fil(o.mapp, ".dockerignore") or ""
    o.satt(6, any(r.strip() in ("README.md", "/README.md") for r in ign.splitlines()), "Skapa .dockerignore med raden README.md.")
    s = las_svar(o.mapp)
    fraga(o, 7, 1, s, nagot_av("kontext", "context", "mapp", "katalog"), "Punkten betyder den här mappen. Vad kallas den när man bygger?")
    if not df:
        o.fel([2, 3, 4, 5], "Dockerfile saknas.")
        return o
    try:
        kraver_docker()
        with Miljo("06") as m:
            tagg = m.bygg(o.mapp)
            o.satt(2, True)
            _, ut = docker("inspect", tagg)
            info = (json_eller_none(ut) or [{}])[0].get("Config", {})
            etiketter = info.get("Labels") or {}
            o.satt(3, etiketter.get("maintainer", "").strip(), "Lägg till LABEL maintainer=\"Ditt Namn\".")
            o.satt(4, "80/tcp" in (info.get("ExposedPorts") or {}), "Lägg till EXPOSE 80.")
            namn = m.kor(tagg, alias="webb")
            vard = m.adress(namn, "webb")
            svar = vanta(lambda: (lambda r: r if r.status == 200 else None)(hamta(f"http://{vard}/")), 20)
            o.satt(5, svar and "Version 2.0" in svar.text, "Ändra till Version 2.0 i html/index.html. Bygger Dockerfile in mappen html?")
    except Fel as fel:
        o.fel([2, 3, 4, 5], str(fel))
    return o


# =========================================================================== 07

def kontroll_07():
    o = Ovning("07", [
        "Uppgift 6 · default.conf kopierad ut ur containern",
        "Fråga 1 · Öppna ett skal i containern webb",
        "Fråga 2 · Följ loggarna i realtid",
        "Fråga 4 · Kopiera en fil ut ur en container",
        "Fråga 3 · Vad hände med ändringen",
    ], ordning=[2, 3, 5, 4, 1])
    conf = las_fil(o.mapp, "default.conf") or ""
    o.satt(1, "listen" in conf and "/usr/share/nginx/html" in conf,
           "Kopiera /etc/nginx/conf.d/default.conf från containern webb till den här mappen (uppgift 6).")
    s = las_svar(o.mapp)
    fraga(o, 2, 1, s, lambda t: ar_kommando(t, r" docker (container )?exec ", r" -it | -i -t | -ti ", r" webb ", r" (sh|bash|/bin/sh) "),
          "Ett kommando som öppnar sh interaktivt i containern webb.")
    fraga(o, 3, 2, s, lambda t: ar_kommando(t, r" docker (container )?logs ", r" (-f|--follow) ", r" webb "), "Vilken flagga gör att loggen följs?")
    fraga(o, 4, 4, s, lambda t: ar_kommando(t, r" docker (container )?cp ", r" webb:/"), "Skriv kommandot du använde i uppgift 6.")
    fraga(o, 5, 3, s, nagot_av("försv", "borta", "förlor", "tappa", "raderad", "togs bort", "finns inte", "nollst", "ny container"),
          "Förklara vad som hände med ändringen och varför.")
    return o


# =========================================================================== 08

def kontroll_08():
    o = Ovning("08", [
        "Konfigurationen är giltig (nginx -t)",
        "/health svarar OK",
        "/info svarar Docker-kursen v1",
        "/gammal skickar vidare till startsidan",
        "Egen 404-sida",
        "Headern X-Kurs: docker",
    ])
    try:
        kraver_docker()
        with Miljo("08") as m:
            tagg = m.bygg(o.mapp)
            kod, ut = docker("run", "--rm", "--label", "kursappen.kontroll=1", tagg, "nginx", "-t", timeout=60)
            if kod != 0:
                o.satt(1, False, "nginx -t hittade fel: " + sista_rad(ut))
                o.resten("Rätta felet i default.conf först (uppgift 1).")
                return o
            # Mallen är redan giltig: uppgift 1 räknas först när något av det nya fungerar.
            o.satt(1, False, "Konfigurationen är giltig, men inget av det nya fungerar än. Börja med /health.")
            namn = m.kor(tagg, alias="webb")
            vard = f"http://{m.adress(namn, 'webb')}"
            vanta(lambda: hamta(vard + "/").status, 20)
            r = hamta(vard + "/health")
            o.satt(2, r.status == 200 and r.text.strip() == "OK", f"/health svarade {r.status} med {r.text.strip()[:40]!r}.")
            r = hamta(vard + "/info")
            o.satt(3, r.status == 200 and "Docker-kursen v1" in r.text, f"/info svarade {r.status} med {r.text.strip()[:40]!r}.")
            r = hamta(vard + "/gammal")
            plats = r.huvud.get("location", "")
            o.satt(4, r.status in (301, 302, 307, 308) and plats.rstrip().endswith("/") and "gammal" not in plats,
                   f"/gammal svarade {r.status}. Det ska vara 301 till /.")
            egen = las_fil(o.mapp, "html", "404.html") or ""
            titel = re.search(r"<title>(.*?)</title>", egen, re.S | re.I)
            r = hamta(vard + "/finns-inte-" + str(int(time.time())))
            o.satt(5, r.status == 404 and titel and titel.group(1).strip() in r.text,
                   f"Svaret var {r.status}, men inte din html/404.html. Behövs error_page?")
            r = hamta(vard + "/")
            o.satt(6, r.huvud.get("x-kurs", "").strip() == "docker", "Svaret saknar headern X-Kurs: docker.")
            if any(o.resultat[i][0] for i in range(2, 7)):
                o.satt(1, True)
    except Fel as fel:
        o.resten(str(fel))
    return o


# =========================================================================== 09 docker-nätverk

def natverk_subnat(config, namn):
    n = (config.get("networks") or {}).get(namn) or {}
    return [c.get("subnet") for c in ((n.get("ipam") or {}).get("config") or []) if isinstance(c, dict)]


def tjanst_natverk(config, tjanst):
    return (config.get("services", {}).get(tjanst) or {}).get("networks") or {}


def kontroll_09():
    o = Ovning("09", [
        "Nätverket framsida har subnätet 10.10.1.0/24",
        "Nätverket baksida har subnätet 10.10.2.0/24",
        "webb ligger i båda nätverken, med 10.10.1.10 i framsida",
        "api ligger bara i baksida, med 10.10.2.20",
        "klient ligger bara i framsida",
        "klient når webb via namnet",
        "klient når inte api",
        "webb når api",
        "Fråga 2 · Användbara adresser i ett /24",
        "Fråga 3 · Gatewayen i framsida",
        "Fråga 1 · Varför klient inte når api",
        "Fråga 4 · DNS-servern i containrarna",
    ], ordning=[1, 2, 3, 4, 5, 6, 7, 8, 11, 9, 10, 12])
    s = las_svar(o.mapp)
    fraga(o, 9, 2, s, facit("2ac6240c6f6ce624"), "2⁸ adresser, minus nätverks- och broadcastadressen." + SKRIV_BARA)
    fraga(o, 10, 3, s, facit("fa673cd33375c3c7"), "Läs Gateway i docker network inspect." + SKRIV_BARA)
    fraga(o, 11, 1, s, nagot_av("nätverk", "natverk", "network", "subnät", "subnat"), "Tänk på vilka nätverk de två containrarna ligger i.")
    fraga(o, 12, 4, s, facit("76378a786af49369"), "Läs /etc/resolv.conf inne i en container." + SKRIV_BARA)
    try:
        kraver_docker()
        config = compose_config(o.mapp)
        o.satt(1, "10.10.1.0/24" in natverk_subnat(config, "framsida"), "Nätverket framsida ska ha ipam med subnet: 10.10.1.0/24.")
        o.satt(2, "10.10.2.0/24" in natverk_subnat(config, "baksida"), "Nätverket baksida ska ha ipam med subnet: 10.10.2.0/24.")
        webb, api, klient = (tjanst_natverk(config, n) for n in ("webb", "api", "klient"))
        o.satt(3, set(webb) == {"framsida", "baksida"} and (webb.get("framsida") or {}).get("ipv4_address") == "10.10.1.10",
               "webb ska ligga i framsida (ipv4_address: 10.10.1.10) och i baksida.")
        o.satt(4, set(api) == {"baksida"} and (api.get("baksida") or {}).get("ipv4_address") == "10.10.2.20",
               "api ska bara ligga i baksida, med ipv4_address: 10.10.2.20.")
        o.satt(5, set(klient) == {"framsida"}, "klient ska bara ligga i framsida.")
        with Miljo("09") as m:
            m.starta_compose(config)
            vanta(lambda: m.tjanst_lever("klient") and m.tjanst_lever("webb"), 20)

            def fran(tjanst, url):
                return m.compose("exec", "-T", tjanst, "wget", "-qO-", "-T", "3", url, timeout=30)

            kod, ut = vanta(lambda: (lambda r: r if r[0] == 0 else None)(fran("klient", "http://webb/")), 20, 2) or fran("klient", "http://webb/")
            o.satt(6, kod == 0, "klient kunde inte hämta http://webb/: " + sista_rad(ut))
            kod, ut = fran("klient", "http://api/")
            o.satt(7, kod != 0, "klient nådde api. De ska inte ligga i samma nätverk.")
            kod, ut = vanta(lambda: (lambda r: r if r[0] == 0 else None)(fran("webb", "http://api/")), 20, 2) or fran("webb", "http://api/")
            o.satt(8, kod == 0 and "Hostname" in ut, "webb kunde inte hämta http://api/: " + sista_rad(ut))
    except Fel as fel:
        o.fel(range(1, 9), str(fel))
    return o


# =========================================================================== 10

def kontroll_10():
    o = Ovning("10", [
        "Tjänsten api med traefik/whoami",
        "web publicerar port 9000",
        "web startar efter api",
        "/api/ går via nginx till api",
        "web har en healthcheck som blir healthy",
    ])
    try:
        kraver_docker()
        config = compose_config(o.mapp)
        tj = config.get("services", {})
        api = tj.get("api", {})
        web = tj.get("web", {})
        o.satt(1, "traefik/whoami" in str(api.get("image", "")), "Lägg till tjänsten api med image: traefik/whoami.")
        o.satt(2, ("9000", 80) in publicerade(web), "web ska publicera port 9000 på datorn till port 80.")
        o.satt(3, "api" in (web.get("depends_on") or {}), "Lägg till depends_on: med api under web.")
        if not web.get("healthcheck"):
            o.satt(5, False, "web saknar healthcheck.")
        with Miljo("10") as m:
            m.starta_compose(config)
            cid, vard = m.tjanst("web")
            r = vanta(lambda: (lambda r: r if r.status == 200 and "Hostname" in r.text else None)(hamta(f"http://{vard}/api/")), 25)
            o.satt(4, r, "http://web/api/ gav inte svaret från whoami. Kontrollera location /api/ i nginx/default.conf.")
            if web.get("healthcheck"):
                halsa = vanta(lambda: docker("inspect", "-f", "{{if .State.Health}}{{.State.Health.Status}}{{end}}", cid)[1].strip() == "healthy", 60, 2)
                o.satt(5, halsa, "Healthcheck blev inte healthy inom en minut. Finns /health i nginx/default.conf?")
    except Fel as fel:
        o.resten(str(fel))
    return o


# =========================================================================== 11 chatten

CHATT = os.path.join(ROT, "chatt")


def chatt_meddelande(text):
    """Ett meddelande som fungerar både med textprotokollet och JSON-protokollet (övning 12)."""
    return json.dumps({"typ": "meddelande", "namn": "Kontroll", "text": text})


def kontroll_11():
    o = Ovning("11", [
        "Chattövning 6: egen rubrik",
        "Chattövning 8: klient3 på port 8083",
        "Chattövning 11: nätverket chatt-nat",
        "Chattövning 15: gränser för minne och CPU",
        "Chattövning 16: tidsstämpel",
        "Chattövning 17: automatisk återanslutning",
        "Chatten fungerar genom nginx",
        "Chattövning 18: servern loggar anslutningar",
        "Chattövning 19: historik",
        "Fråga 1 i 11-chatten/svar.txt · Vem översätter namnet chattserver (chattövning 4)",
        "Fråga 2 i 11-chatten/svar.txt · Containern utanför nätverket (chattövning 12)",
        "Fråga 3 i 11-chatten/svar.txt · Statuskoden direkt mot servern (chattövning 13)",
        "Fråga 4 i 11-chatten/svar.txt · Statuskoden när proxy_pass har fel port (sabotage 3)",
        "Bild: WebSocket-anslutningen (chattövning 2)",
        "Bild: meddelandets väg (chattövning 2)",
    ])
    index = las_fil(CHATT, "klient", "index.html") or ""
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", index, re.S | re.I)
    o.satt(1, h1 and h1.group(1).strip() not in ("", "Chattrum"), "Ändra texten i <h1> i chatt/klient/index.html.")
    o.satt(5, re.search(r"toLocaleTimeString|getHours\(|toLocaleString", index), "Visa klockslaget före varje meddelande.")
    o.satt(6, re.search(r"onclose", index) and re.search(r"setTimeout\s*\(", index),
           "Sidan ska ansluta på nytt (onclose + setTimeout).")
    s = las_svar(os.path.join(ROT, OVNINGAR["11"][0]))
    fraga(o, 10, 1, s, nagot_av("dns", "docker"), "Vilken tjänst i Docker-nätverket gör om namn till IP-adresser?")
    fraga(o, 11, 2, s, nagot_av("nätverk", "natverk", "network"), "Tänk på vilket nätverk containrarna ligger i.")
    fraga(o, 12, 3, s, nagot_av("426"), "Skriv statuskoden (tre siffror).")
    fraga(o, 13, 4, s, nagot_av("502"), "Skriv statuskoden (tre siffror).")
    bild(o, 14, os.path.join(ROT, OVNINGAR["11"][0]), "chattovning-02-websocket")
    bild(o, 15, os.path.join(ROT, OVNINGAR["11"][0]), "chattovning-02-meddelandets-vag")
    try:
        kraver_docker()
        config = compose_config(CHATT)
        tj = config.get("services", {})
        k3 = tj.get("klient3")
        o.satt(2, k3 and ("8083", 80) in publicerade(k3), "Lägg till klient3 med port 8083 i chatt/compose.yaml.")
        nat = (config.get("networks") or {}).get("chatt-nat") or {}
        alla_i = all("chatt-nat" in (t.get("networks") or {}) for t in tj.values())
        o.satt(3, nat.get("name") == "chatt-nat" and alla_i, "Alla tjänster ska ligga i nätverket chatt-nat med name: chatt-nat.")
        server = tj.get("chattserver", {})
        minne = int(server.get("mem_limit") or 0)
        o.satt(4, minne == 64 * 1024 * 1024 and float(server.get("cpus") or 0) == 0.5,
               "chattserver ska ha mem_limit: 64m och cpus: \"0.5\".")
        with Miljo("11") as m:
            m.starta_compose(config, utan=("bot", "belastning"))
            _, v1 = m.tjanst("klient1")
            _, v2 = m.tjanst("klient2")
            vanta(lambda: hamta(f"http://{v1}/").status == 200, 30)
            try:
                a = vanta(lambda: _anslut(v1), 20)
                b = _anslut(v2)
                if not a or not b:
                    raise WsFel("Kunde inte ansluta till /ws.")
                markor = f"kontroll-{int(time.time())}"
                a.skicka(chatt_meddelande(markor))
                fick = [x for x in b.alla(2) if markor in x]
                o.satt(7, fick, "Ett meddelande från klient1 kom inte fram till klient2.")
                time.sleep(0.5)
                logg = m.tjanst_loggar("chattserver")
                o.satt(8, re.search(r"Ansluten\.?\s+Antal", logg), "Loggen ska innehålla rader som Ansluten. Antal: 2.")
                c = _anslut(v1)
                historik = [x for x in c.alla(2) if markor in x]
                o.satt(9, historik, "En ny klient fick inte de tidigare meddelandena.")
                for k in (a, b, c):
                    k.stang()
            except (WsFel, OSError) as fel:
                o.fel([7, 8, 9], f"Chatten svarar inte på /ws: {fel}")
    except Fel as fel:
        o.fel(range(1, 10), str(fel))
    return o


def _anslut(vard):
    try:
        return WsKlient(vard, 80, "/ws", timeout=5)
    except (WsFel, OSError):
        return None


# =========================================================================== 12 emojis

PNG = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAAHElEQVR4nGP8z8Dwn4ECwESJ5lED"
       "RmCBYCMwAgEAVbkDHb9nKxYAAAAASUVORK5CYII=")


def kontroll_12():
    o = Ovning("12", [
        "Minst tre egna emojis i chatt/klient/emojis",
        "nginx serverar emojierna",
        "Meddelanden skickas som JSON",
        "En ritad emoji når andra klienter",
        "Nya klienter får emojierna direkt",
        "Servern avvisar felaktiga koder",
        "Servern avvisar för stora bilder",
        "Emojierna finns kvar efter omstart (volym)",
        "nginx serverar ritade emojis från den delade volymen",
        "Uppgift 10 · Varför inte innerHTML (fråga 1)",
    ])
    mapp = os.path.join(CHATT, "klient", "emojis")
    lista = json_eller_none(las_fil(mapp, "emojis.json") or "")
    if not isinstance(lista, list):
        o.fel([1, 2], "chatt/klient/emojis/emojis.json saknas eller är inte giltig JSON.")
        lista = []
    else:
        giltiga = [e for e in lista if isinstance(e, dict) and re.fullmatch(r":[a-z0-9_]{2,20}:", str(e.get("kod", "")))
                   and os.path.isfile(os.path.join(mapp, str(e.get("fil", ""))))]
        o.satt(1, len(giltiga) >= 3, f"emojis.json ska lista minst tre emojis med kod (t.ex. :katt:) och en fil som finns. Hittade {len(giltiga)}.")
        lista = giltiga
    s = las_svar(os.path.join(ROT, OVNINGAR["12"][0]))
    fraga(o, 10, 1, s, nagot_av("script", "skript", "xss", "kod", "html", "javascript"),
          "Vad skulle kunna hända om någon skickar HTML eller JavaScript i ett meddelande?")
    try:
        kraver_docker()
        config = compose_config(CHATT)
        with Miljo("12") as m:
            m.starta_compose(config, utan=("bot", "belastning"))
            _, v1 = m.tjanst("klient1")
            _, v2 = m.tjanst("klient2")
            vanta(lambda: hamta(f"http://{v1}/").status == 200, 30)
            if lista:
                r1 = hamta(f"http://{v1}/emojis/emojis.json")
                r2 = hamta(f"http://{v1}/emojis/{lista[0]['fil']}")
                o.satt(2, r1.status == 200 and r2.status == 200,
                       f"/emojis/emojis.json gav {r1.status} och /emojis/{lista[0]['fil']} gav {r2.status}. Kopierar klient/Dockerfile in mappen emojis?")
            a = vanta(lambda: _anslut(v1), 20)
            b = _anslut(v2)
            if not a or not b:
                raise Fel("Kunde inte ansluta till chatten på /ws.")
            a.alla(1)
            b.alla(1)
            markor = f"hej :katt: {int(time.time())}"
            a.skicka(json.dumps({"typ": "meddelande", "namn": "Kontroll", "text": markor}))
            fick = [json_eller_none(x) for x in b.alla(2)]
            o.satt(3, any(isinstance(x, dict) and x.get("typ") == "meddelande" and x.get("text") == markor and x.get("namn") == "Kontroll" for x in fick),
                   "klient2 ska få {\"typ\":\"meddelande\",\"namn\":...,\"text\":...} som JSON.")

            kod = f":k{int(time.time()) % 100000}:"
            a.skicka(json.dumps({"typ": "emoji", "kod": kod, "bild": PNG}))
            fick = [json_eller_none(x) for x in b.alla(2)]
            o.satt(4, any(isinstance(x, dict) and x.get("typ") == "emoji" and x.get("kod") == kod for x in fick),
                   "klient2 ska få {\"typ\":\"emoji\",\"kod\":...} när klient1 skickar en emoji.")
            c = _anslut(v2)
            vid_start = [json_eller_none(x) for x in (c.alla(2) if c else [])]
            o.satt(5, any(isinstance(x, dict) and x.get("typ") == "emoji" and x.get("kod") == kod for x in vid_start),
                   "En klient som ansluter senare ska få alla emojis direkt.")

            a.alla(1)
            a.skicka(json.dumps({"typ": "emoji", "kod": "INTE GILTIG", "bild": PNG}))
            b_fick = [json_eller_none(x) for x in b.alla(1.5)]
            a_fick = [json_eller_none(x) for x in a.alla(1)]
            o.satt(6, not any(isinstance(x, dict) and x.get("typ") == "emoji" and x.get("kod") == "INTE GILTIG" for x in b_fick)
                   and any(isinstance(x, dict) and x.get("typ") == "fel" for x in a_fick),
                   "En kod som inte ser ut som :namn: ska inte skickas vidare, och avsändaren ska få {\"typ\":\"fel\",...}.")
            stor = ":for_stor:"
            a.skicka(json.dumps({"typ": "emoji", "kod": stor, "bild": "data:image/png;base64," + "A" * 30000}))
            b_fick = [json_eller_none(x) for x in b.alla(1.5)]
            a_fick = [json_eller_none(x) for x in a.alla(1)]
            o.satt(7, not any(isinstance(x, dict) and x.get("kod") == stor for x in b_fick)
                   and any(isinstance(x, dict) and x.get("typ") == "fel" for x in a_fick),
                   "En bild längre än 20 000 tecken ska avvisas med {\"typ\":\"fel\",...}.")
            for k in (a, b, c):
                if k:
                    k.stang()

            m.compose("restart", "chattserver", timeout=120)
            d = vanta(lambda: _anslut(v1), 30)
            efter = [json_eller_none(x) for x in (d.alla(2) if d else [])]
            o.satt(8, any(isinstance(x, dict) and x.get("typ") == "emoji" and x.get("kod") == kod for x in efter),
                   "Efter docker compose restart chattserver var emojin borta. Sparar servern i en volym?")
            if d:
                d.stang()
            r = hamta(f"http://{v1}/egna/{kod.strip(':')}.png")
            o.satt(9, r.status == 200, f"http://klient1/egna/{kod.strip(':')}.png gav {r.status}. Delar server och klienter volymen?")
    except Fel as fel:
        o.resten(str(fel))
    return o


# =========================================================================== 13 anpassa chatten

def skicka_json(k, **data):
    k.skicka(json.dumps(data))


def typer(lista, typ):
    return [x for x in (json_eller_none(m) for m in lista) if isinstance(x, dict) and x.get("typ") == typ]


def kontroll_13():
    o = Ovning("13", [
        "Animation för nya meddelanden",
        "Skriver-indikator i sidan",
        "Servern skickar skriver till de andra",
        "Anslöt-meddelande",
        "Lämnade-meddelande",
        "Lista över vilka som är online",
        "Meddelanden stannar i sitt rum",
        "Länk till ett rum (#rum)",
        "Ladda ner chatten",
        "Historiken sparas per rum i en egen volym",
        "Återuppta: bara det du missat",
        "Sidan kommer ihåg namn och rum",
    ])
    index = las_fil(CHATT, "klient", "index.html") or ""
    o.satt(1, "@keyframes" in index and re.search(r"animation\s*:", index), "Lägg till en @keyframes-animation och använd den med animation:.")
    o.satt(2, re.search(r"skriver", index, re.I) and "@keyframes" in index, "Visa ”... skriver” i sidan.")
    o.satt(8, "location.hash" in index, "Läs rummet från location.hash.")
    o.satt(9, "Blob" in index and ".download" in index, "Skapa en fil med new Blob(...) och en länk med a.download.")
    o.satt(12, "localStorage" in index, "Spara namn och rum med localStorage.")
    try:
        kraver_docker()
        config = compose_config(CHATT)
        server = config.get("services", {}).get("chattserver", {})
        data_vol = [v.get("source") for v in server.get("volumes", []) or [] if isinstance(v, dict) and v.get("type") == "volume" and v.get("target") == "/data"]
        delad = data_vol and any(isinstance(v, dict) and v.get("source") == data_vol[0]
                                 for n, t in config.get("services", {}).items() if n != "chattserver" for v in t.get("volumes", []) or [])
        if not data_vol:
            o.satt(10, False, "chattserver ska ha en namngiven volym monterad på /data.")
        elif delad:
            o.satt(10, False, "Volymen på /data ska bara finnas i chattserver, inte i klienterna.")
        with Miljo("13") as m:
            m.starta_compose(config, utan=("bot", "belastning"))
            _, v1 = m.tjanst("klient1")
            vanta(lambda: hamta(f"http://{v1}/").status == 200, 30)
            b = vanta(lambda: _anslut(v1), 20)
            if not b:
                raise Fel("Kunde inte ansluta till chatten på /ws.")
            skicka_json(b, typ="hej", namn="Bo")
            b.alla(1)
            a = _anslut(v1)
            skicka_json(a, typ="hej", namn="Anna")
            fick = b.alla(1.5)
            o.satt(4, any(x.get("namn") == "Anna" for x in typer(fick, "anslot")), "Bo ska få {\"typ\":\"anslot\",\"namn\":\"Anna\"} när Anna skickar hej.")
            narv = typer(fick, "narvaro")
            o.satt(6, narv and {"Anna", "Bo"} <= set(narv[-1].get("namn") or []), "Alla i rummet ska få {\"typ\":\"narvaro\",\"namn\":[...]} med både Anna och Bo.")
            a.alla(1)
            skicka_json(a, typ="skriver")
            fick_b = typer(b.alla(1.5), "skriver")
            fick_a = typer(a.alla(0.7), "skriver")
            o.satt(3, any(x.get("namn") == "Anna" for x in fick_b) and not fick_a,
                   "Bo ska få {\"typ\":\"skriver\",\"namn\":\"Anna\"}, men inte Anna själv.")
            a.stang()
            o.satt(5, any(x.get("namn") == "Anna" for x in typer(b.alla(1.5), "lamnade")), "Bo ska få {\"typ\":\"lamnade\",\"namn\":\"Anna\"} när Anna stänger.")

            rum_x, rum_y = f"x{int(time.time()) % 10000}", f"y{int(time.time()) % 10000}"
            a, c = _anslut(v1), _anslut(v1)
            skicka_json(a, typ="rum", rum=rum_x)
            skicka_json(c, typ="rum", rum=rum_x)
            skicka_json(b, typ="rum", rum=rum_y)
            for k in (a, b, c):
                k.alla(1)
            markor = f"i rummet {rum_x}"
            skicka_json(a, typ="meddelande", namn="Anna", text=markor)
            till_c = [x for x in typer(c.alla(1.5), "meddelande") if x.get("text") == markor]
            till_b = [x for x in typer(b.alla(1), "meddelande") if x.get("text") == markor]
            o.satt(7, till_c and not till_b, "Ett meddelande i ett rum ska nå de andra i rummet, men inte någon i ett annat rum.")

            rum_z = f"z{int(time.time()) % 10000}"
            skicka_json(a, typ="rum", rum=rum_z)
            a.alla(1)
            skicka_json(a, typ="meddelande", namn="Anna", text="forsta")
            forsta = [x for x in typer(a.alla(1.5), "meddelande") if x.get("text") == "forsta"]
            time.sleep(0.05)
            skicka_json(a, typ="meddelande", namn="Anna", text="andra")
            a.alla(1)
            if not forsta or not isinstance(forsta[0].get("tid"), (int, float)):
                o.satt(11, False, "Meddelandena ska ha fältet tid (Date.now()).")
            else:
                d = _anslut(v1)
                d.alla(1)
                skicka_json(d, typ="rum", rum=rum_z, sedan=forsta[0]["tid"])
                texter = [x.get("text") for x in typer(d.alla(1.5), "meddelande")]
                o.satt(11, "andra" in texter and "forsta" not in texter,
                       f"Med sedan = tiden för första meddelandet ska bara det andra skickas. Fick: {texter}")
                d.stang()
            for k in (a, b, c):
                k.stang()

            if data_vol and not delad:
                m.compose("restart", "chattserver", timeout=120)
                e = vanta(lambda: _anslut(v1), 30)
                if e:
                    e.alla(1)
                    skicka_json(e, typ="rum", rum=rum_x)
                    efter = [x.get("text") for x in typer(e.alla(2), "meddelande")]
                    o.satt(10, markor in efter, "Efter omstart fanns historiken i rummet inte kvar. Sparar servern i /data?")
                    e.stang()
                else:
                    o.satt(10, False, "Chatten svarade inte efter omstart av chattserver.")
    except (WsFel, OSError) as fel:
        o.fel(range(1, 13), f"Chatten svarar inte på /ws: {fel}")
    except Fel as fel:
        o.fel(range(1, 13), str(fel))
    return o


# =========================================================================== 14 prometheus

def prometheus_fraga(vard, uttryck):
    from urllib.parse import quote
    r = hamta(f"http://{vard}:9090/api/v1/query?query={quote(uttryck)}")
    data = json_eller_none(r.text) or {}
    return data


def mal_uppe(vard, kravda_jobb, sekunder=60):
    """Väntar tills alla mål i Prometheus är uppe. Returnerar (ok, beskrivning)."""
    senast = {}

    def kolla():
        data = json_eller_none(hamta(f"http://{vard}:9090/api/v1/targets").text) or {}
        mal = (data.get("data") or {}).get("activeTargets") or []
        senast.clear()
        for t in mal:
            senast[t.get("labels", {}).get("job", "?") + " " + t.get("scrapeUrl", "")] = t.get("health")
        jobb = {t.get("labels", {}).get("job") for t in mal if t.get("health") == "up"}
        return mal and all(t.get("health") == "up" for t in mal) and all(any(k in j for j in jobb if j) for k in kravda_jobb)

    ok = vanta(kolla, sekunder, 3)
    nere = ", ".join(f"{k} ({v})" for k, v in senast.items() if v != "up")
    return ok, nere or "inga mål"


def kontroll_14():
    o = Ovning("14", [
        "nginx visar stub_status",
        "Exportern visar nginx_up 1",
        "Prometheus hämtar från alla mål",
        "Prometheus publicerar port 9090",
        "PromQL: är nginx uppe?",
        "PromQL: anrop per sekund",
        "Gauge eller counter",
    ])
    s = las_svar(o.mapp)
    fraga(o, 7, 3, s, nagot_av("gauge"), "Kan värdet gå både upp och ned? Då är det en ...")
    try:
        kraver_docker()
        config = compose_config(o.mapp)
        pnamn, prom = hitta_tjanst(config, "prom/prometheus")
        enamn, _ = hitta_tjanst(config, "nginx-prometheus-exporter")
        if not prom:
            o.fel([3, 4, 5, 6], "Hittar ingen tjänst med image prom/prometheus.")
        else:
            o.satt(4, ("9090", 9090) in publicerade(prom), "prometheus ska publicera port 9090.")
        if not enamn:
            o.satt(2, False, "Lägg till tjänsten exporter med image nginx/nginx-prometheus-exporter.")
        with Miljo("14") as m:
            m.starta_compose(config)
            _, web = m.tjanst("web")
            r = vanta(lambda: (lambda r: r if r.status == 200 else None)(hamta(f"http://{web}/nginx_status")), 25)
            o.satt(1, r and "Active connections" in r.text, "http://web/nginx_status svarar inte med stub_status.")
            if enamn:
                _, exp = m.tjanst(enamn)
                r = vanta(lambda: (lambda r: r if r.status == 200 and "nginx_up 1" in r.text else None)(hamta(f"http://{exp}:9113/metrics")), 25)
                o.satt(2, r, "Exportern visar inte nginx_up 1. Pekar --nginx.scrape-uri på http://web/nginx_status?")
            if prom:
                _, pv = m.tjanst(pnamn)
                ok, nere = mal_uppe(pv, ["nginx", "prometheus"])
                o.satt(3, ok, f"Prometheus ska hämta från jobben nginx och prometheus, och alla ska vara uppe. Nere: {nere}")
                svar1 = normalisera(s.get(1, ""))
                if not svar1:
                    o.satt(5, False, "Fråga 1 i svar.txt är inte besvarad.")
                else:
                    d = prometheus_fraga(pv, s[1])
                    res = (d.get("data") or {}).get("result") or []
                    o.satt(5, d.get("status") == "success" and "nginx_up" in svar1 and res and float(res[0]["value"][1]) == 1,
                           "Frågan ska använda nginx_up och ge värdet 1. " + str(d.get("error", "")))
                svar2 = normalisera(s.get(2, ""))
                if not svar2:
                    o.satt(6, False, "Fråga 2 i svar.txt är inte besvarad.")
                else:
                    d = prometheus_fraga(pv, s[2])
                    o.satt(6, d.get("status") == "success" and "rate(" in svar2.replace(" ", "") and "nginx_http_requests_total" in svar2,
                           "Använd rate() på nginx_http_requests_total, t.ex. med [1m]. " + str(d.get("error", "")))
    except Fel as fel:
        o.resten(str(fel))
    return o


# =========================================================================== 15 grafana

def grafana_inloggning(tjanst):
    env = miljovariabler(tjanst)
    return env.get("GF_SECURITY_ADMIN_USER") or "admin", env.get("GF_SECURITY_ADMIN_PASSWORD") or "admin"


def grafana_dashboard(vard, anv, titel):
    from urllib.parse import quote
    traffar = json_eller_none(hamta(f"http://{vard}:3000/api/search?query={quote(titel)}", anvandare=anv).text) or []
    for t in traffar:
        if t.get("type") == "dash-db" and t.get("title", "").lower() == titel.lower():
            d = json_eller_none(hamta(f"http://{vard}:3000/api/dashboards/uid/{t['uid']}", anvandare=anv).text) or {}
            return d.get("dashboard")
    return None


def paneler(dashboard):
    ut = []
    for p in dashboard.get("panels", []) or []:
        if p.get("type") == "row":
            ut.extend(p.get("panels", []) or [])
        else:
            ut.append(p)
    return ut


def uttryck(panel):
    return " ".join(str(t.get("expr", "")) for t in panel.get("targets", []) or [])


def grafana_datakalla_ok(vard, anv):
    kallor = json_eller_none(hamta(f"http://{vard}:3000/api/datasources", anvandare=anv).text) or []
    prom = [k for k in kallor if isinstance(k, dict) and k.get("type") == "prometheus"]
    if not prom:
        return False, "Grafana har ingen datakälla av typen prometheus."
    k = prom[0]
    if "prometheus:9090" not in k.get("url", ""):
        return False, f"Datakällan pekar på {k.get('url')}, inte http://prometheus:9090."
    halsa = json_eller_none(hamta(f"http://{vard}:3000/api/datasources/uid/{k.get('uid')}/health", anvandare=anv).text) or {}
    if halsa and halsa.get("status") not in (None, "OK"):
        return False, "Grafana når inte Prometheus: " + str(halsa.get("message", ""))[:120]
    return True, ""


def kontroll_15():
    o = Ovning("15", [
        "Grafana-tjänsten på port 3000",
        "Eget administratörslösenord",
        "Grafana startar",
        "Datakällan Prometheus fungerar",
        "Dashboarden Nginx har minst två paneler",
        "En panel visar anrop per sekund",
        "Bild: dashboarden Nginx",
    ])
    bild(o, 7, o.mapp, "dashboard-nginx")
    try:
        kraver_docker()
        config = compose_config(o.mapp)
        gnamn, graf = hitta_tjanst(config, "grafana/grafana")
        if not graf:
            o.fel(range(1, 7), "Lägg till tjänsten grafana med image grafana/grafana.")
            return o
        o.satt(1, ("3000", 3000) in publicerade(graf), "grafana ska publicera port 3000.")
        anv = grafana_inloggning(graf)
        o.satt(2, anv[1] not in ("", "admin"), "Sätt GF_SECURITY_ADMIN_PASSWORD till ett eget lösenord.")
        if not hitta_tjanst(config, "prom/prometheus")[1]:
            o.resten("Prometheus saknas. Hämtar compose.yaml in ../14-prometheus/compose.yaml med include?")
            return o
        with Miljo("15") as m:
            m.starta_compose(config)
            _, gv = m.tjanst(gnamn)
            uppe = vanta(lambda: (json_eller_none(hamta(f"http://{gv}:3000/api/health").text) or {}).get("database") == "ok", 120, 3)
            o.satt(3, uppe, "Grafana startade inte. Läs docker compose logs grafana.")
            if not uppe:
                o.resten("Grafana startade inte.")
                return o
            ok, varfor = vanta(lambda: (lambda r: r if r[0] else None)(grafana_datakalla_ok(gv, anv)), 30, 3) or grafana_datakalla_ok(gv, anv)
            o.satt(4, ok, varfor or "Kontrollera grafana/provisioning/datasources/prometheus.yml.")
            d = grafana_dashboard(gv, anv, "Nginx")
            if not d:
                o.fel([5, 6], "Hittar ingen dashboard som heter Nginx. Kontrollera grafana/provisioning/dashboards.")
            else:
                p = paneler(d)
                o.satt(5, len(p) >= 2, f"Dashboarden har {len(p)} panel(er). Lägg till en till.")
                o.satt(6, any(re.search(r"rate\s*\(\s*nginx_http_requests_total", uttryck(x)) for x in p),
                       "Ingen panel använder rate(nginx_http_requests_total[...]).")
    except Fel as fel:
        o.fel(range(1, 7), str(fel))
    return o


# =========================================================================== 16 övervaka chatten

SLUTSATS_FRAGOR = 7
MIN_ORD = 25


def kontroll_16():
    o = Ovning("16", [
        "Servern visar /metrics",
        "chatt_anslutna räknar anslutningar",
        "Meddelanden räknas in och ut",
        "Emojis räknas per sort",
        "nginx-exporter för klient1 och klient2",
        "Prometheus hämtar från alla mål",
        "Larmet ChattservernNere finns",
        "Dashboarden Chatten har minst fyra paneler",
        "Slutsatser: alla frågor besvarade",
        f"Slutsatser: minst {MIN_ORD} ord per svar",
        "Bilder: Grafana under scenario A, B och C",
    ])
    _kontrollera_slutsatser(o)
    _scenariobilder(o)
    try:
        kraver_docker()
        config = compose_config(o.mapp)
        pnamn, prom = hitta_tjanst(config, "prom/prometheus")
        gnamn, graf = hitta_tjanst(config, "grafana/grafana")
        exportrar = [n for n, t in config.get("services", {}).items() if "nginx-prometheus-exporter" in str(t.get("image", ""))]
        with Miljo("16") as m:
            m.starta_compose(config, utan=("bot", "belastning"))
            _, sv = m.tjanst("chattserver")
            _, v1 = m.tjanst("klient1")
            port = _serverport()
            r = vanta(lambda: (lambda r: r if r.status == 200 else None)(hamta(f"http://{sv}:{port}/metrics")), 30)
            if not r:
                o.fel([1, 2, 3, 4], f"http://chattserver:{port}/metrics svarar inte.")
            else:
                try:
                    v = tolka_metrics(r.text)
                    saknas = [n for n in ("chatt_anslutna", "chatt_meddelanden_totalt", "chatt_skickade_totalt", "process_resident_memory_bytes")
                              if metric(v, n) is None]
                    o.satt(1, not saknas, "Saknas i /metrics: " + ", ".join(saknas))
                    a = vanta(lambda: _anslut(v1), 20)
                    b = _anslut(v1)
                    time.sleep(0.5)
                    fore = tolka_metrics(hamta(f"http://{sv}:{port}/metrics").text)
                    anslutna = metric(fore, "chatt_anslutna")
                    o.satt(2, anslutna is not None and anslutna >= 2, f"Två klienter är anslutna men chatt_anslutna är {anslutna}.")
                    a.alla(1)
                    b.alla(1)
                    a.skicka(chatt_meddelande("Kontroll :katt:"))
                    time.sleep(1)
                    efter = tolka_metrics(hamta(f"http://{sv}:{port}/metrics").text)
                    dm = (metric(efter, "chatt_meddelanden_totalt") or 0) - (metric(fore, "chatt_meddelanden_totalt") or 0)
                    ds = (metric(efter, "chatt_skickade_totalt") or 0) - (metric(fore, "chatt_skickade_totalt") or 0)
                    o.satt(3, dm == 1 and ds >= 2, f"Ett meddelande till två klienter ska ge +1 in och +2 ut. Det blev +{dm:g} in och +{ds:g} ut.")
                    de = (metric(efter, "chatt_emojis_totalt", {"emoji": ":katt:"}) or 0) - (metric(fore, "chatt_emojis_totalt", {"emoji": ":katt:"}) or 0)
                    o.satt(4, de == 1, 'Meddelandet "Kontroll :katt:" ska öka chatt_emojis_totalt{emoji=":katt:"} med 1.')
                    a.stang()
                    b.stang()
                except Fel as fel:
                    o.fel([1, 2, 3, 4], str(fel))
                except (WsFel, OSError, AttributeError) as fel:
                    o.fel([2, 3, 4], f"Kunde inte chatta via klient1: {fel}")
            if len(exportrar) < 2:
                o.satt(5, False, f"Det ska finnas en nginx-prometheus-exporter per klient (minst två). Hittade {len(exportrar)}.")
            else:
                uppe = []
                for e in exportrar:
                    _, ev = m.tjanst(e)
                    uppe.append(vanta(lambda: "nginx_up 1" in hamta(f"http://{ev}:9113/metrics").text, 25))
                o.satt(5, all(uppe), "Alla exportrar visar inte nginx_up 1. Har klienterna location /nginx_status?")
            if not prom:
                o.fel([6, 7], "Hittar ingen tjänst med image prom/prometheus.")
            else:
                _, pv = m.tjanst(pnamn)
                ok, nere = mal_uppe(pv, ["chatt", "nginx"], 90)
                o.satt(6, ok, f"Alla mål ska vara uppe, med ett jobb för chattservern och ett för nginx. Nere: {nere}")
                regler = json_eller_none(hamta(f"http://{pv}:9090/api/v1/rules").text) or {}
                namn = [r.get("name") for g in (regler.get("data") or {}).get("groups", []) for r in g.get("rules", [])]
                o.satt(7, "ChattservernNere" in namn, "Prometheus har inget larm som heter ChattservernNere. Laddas prometheus/larm.yml (rule_files)?")
            if not graf:
                o.satt(8, False, "Hittar ingen tjänst med image grafana/grafana.")
            else:
                anv = grafana_inloggning(graf)
                _, gv = m.tjanst(gnamn)
                uppe = vanta(lambda: (json_eller_none(hamta(f"http://{gv}:3000/api/health").text) or {}).get("database") == "ok", 120, 3)
                d = grafana_dashboard(gv, anv, "Chatten") if uppe else None
                if not d:
                    o.satt(8, False, "Hittar ingen dashboard som heter Chatten.")
                else:
                    p = paneler(d)
                    med_chatt = [x for x in p if "chatt_" in uttryck(x)]
                    o.satt(8, len(p) >= 4 and len(med_chatt) >= 3,
                           f"Dashboarden har {len(p)} paneler, varav {len(med_chatt)} med chatt_-metrics. Det ska vara minst 4 respektive 3.")
    except Fel as fel:
        o.fel(range(1, 9), str(fel))
    return o


def _scenariobilder(o):
    saknas = [f for f in (bildfel(o.mapp, f"scenario-{s}") for s in ("a", "b", "c")) if f]
    o.satt(11, not saknas, " ".join(saknas))


def _serverport():
    conf = las_fil(CHATT, "klient", "default.conf") or ""
    m = re.search(r"proxy_pass\s+http://chattserver:(\d+)", conf)
    return m.group(1) if m else "3000"


def _kontrollera_slutsatser(o):
    text = las_fil(o.mapp, "slutsatser.md") or ""
    delar = re.split(r"^###\s*Fråga\s+(\d+).*$", text, flags=re.M)
    svar = {}
    for i in range(1, len(delar) - 1, 2):
        stycke = re.sub(r"<!--.*?-->", "", delar[i + 1], flags=re.S)
        stycke = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", stycke)  # bilderna räknas inte som ord
        stycke = "\n".join(r for r in stycke.splitlines() if not r.strip().startswith(">"))
        svar[int(delar[i])] = stycke.strip()
    besvarade = [n for n in range(1, SLUTSATS_FRAGOR + 1) if len(svar.get(n, "").split()) > 0]
    o.satt(9, len(besvarade) == SLUTSATS_FRAGOR, f"{len(besvarade)} av {SLUTSATS_FRAGOR} frågor är besvarade i slutsatser.md.")
    korta = [str(n) for n in range(1, SLUTSATS_FRAGOR + 1) if len(svar.get(n, "").split()) < MIN_ORD]
    o.satt(10, not korta, f"Svaren på fråga {', '.join(korta)} har färre än {MIN_ORD} ord.")


# =========================================================================== Python-hjälp (17–19)

def anropa(mapp, modul, uttryck, timeout=15):
    """Kör elevens funktion i en egen process (så att en oändlig loop inte stoppar kontrollen).
    Returnerar ("ok", värde), ("ej", None) om funktionen inte är gjord, eller ("fel", text)."""
    kod = (f"import json, sys\nsys.path.insert(0, {mapp!r})\nimport {modul}\n"
           f"try:\n    v = {uttryck}\n    print('\\x00' + json.dumps({{'ok': v}}, ensure_ascii=False, default=str))\n"
           f"except NotImplementedError:\n    print('\\x00' + json.dumps({{'ej': True}}))\n"
           f"except Exception as e:\n    print('\\x00' + json.dumps({{'fel': type(e).__name__ + ': ' + str(e)}}, ensure_ascii=False))\n")
    try:
        p = subprocess.run([sys.executable, "-c", kod], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout, cwd=mapp)
    except subprocess.TimeoutExpired:
        return "fel", f"{uttryck} tog mer än {timeout} sekunder. Fastnar koden i en loop?"
    rad = next((r for r in reversed(p.stdout.splitlines()) if r.startswith("\x00")), None)
    if rad is None:
        fel = [r for r in p.stderr.strip().splitlines() if r.strip()]
        return "fel", "Filen gick inte att köra: " + (fel[-1] if fel else "okänt fel")
    d = json.loads(rad[1:])
    if "ej" in d:
        return "ej", None
    if "fel" in d:
        return "fel", f"{uttryck} gav felet {d['fel']}"
    return "ok", d["ok"]


def funktionstest(o, uppgift, mapp, modul, fall):
    """fall = [(uttryck, test, förklaring)] där test är ett värde eller en funktion som tar svaret."""
    for uttryck, test, forklaring in fall:
        lage, svar = anropa(mapp, modul, uttryck)
        if lage == "ej":
            o.satt(uppgift, False, "Inte gjord än (raise NotImplementedError).")
            return
        if lage == "fel":
            o.satt(uppgift, False, svar)
            return
        ok = test(svar) if callable(test) else svar == test
        if not ok:
            o.satt(uppgift, False, f"{uttryck} gav {svar!r}. {forklaring}")
            return
    o.satt(uppgift, True)


class _Testsida(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        if url.path == "/api/v1/query":
            fraga = urllib.parse.parse_qs(url.query).get("query", [""])[0]
            data = {"status": "success", "data": {"resultType": "vector", "result": [
                {"metric": {"job": "nginx", "fraga": fraga}, "value": [1733312345.1, "1"]},
                {"metric": {"job": "chattserver", "fraga": fraga}, "value": [1733312345.1, "0.5"]}]}}
            return self.svar(200, json.dumps(data), "application/json")
        if url.path == "/hej":
            return self.svar(200, "Hej från kontrollen")
        if url.path == "/fel":
            return self.svar(500, "Internt fel")
        self.svar(404, "Finns inte")

    def svar(self, kod, text, typ="text/plain; charset=utf-8"):
        kropp = text.encode()
        self.send_response(kod)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(kropp)))
        self.end_headers()
        self.wfile.write(kropp)


@contextlib.contextmanager
def testserver():
    """En liten webbserver på 127.0.0.1 som elevens kod kan prova mot. Ger porten."""
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Testsida)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield server.server_address[1]
    finally:
        server.shutdown()
        server.server_close()


def stangd_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


# =========================================================================== 17 Python och nätverk

def kontroll_17():
    o = Ovning("17", [
        "binart", "natmask", "natverksadress", "broadcast", "antal_vardar", "samma_subnat",
        "sla_upp", "port_oppen", "http_get med socket",
        "Ekoservern i en container", "Ekoservern klarar flera klienter samtidigt",
    ])
    m_ = o.mapp
    funktionstest(o, 1, m_, "natverk", [("natverk.binart(192)", "11000000", "Åtta tecken, 0 och 1."),
                                         ("natverk.binart(5)", "00000101", "Glöm inte nollorna först: format(tal, '08b')."),
                                         ("natverk.binart(255)", "11111111", "")])
    funktionstest(o, 2, m_, "natverk", [("natverk.natmask(24)", "255.255.255.0", ""), ("natverk.natmask(26)", "255.255.255.192", ""),
                                         ("natverk.natmask(8)", "255.0.0.0", ""), ("natverk.natmask(32)", "255.255.255.255", "")])
    funktionstest(o, 3, m_, "natverk", [('natverk.natverksadress("192.168.10.77/26")', "192.168.10.64", ""),
                                         ('natverk.natverksadress("10.1.2.130/25")', "10.1.2.128", ""),
                                         ('natverk.natverksadress("172.20.5.200/27")', "172.20.5.192", "")])
    funktionstest(o, 4, m_, "natverk", [('natverk.broadcast("192.168.10.77/26")', "192.168.10.127", ""),
                                         ('natverk.broadcast("10.1.2.130/25")', "10.1.2.255", ""),
                                         ('natverk.broadcast("172.20.5.200/27")', "172.20.5.223", "")])
    funktionstest(o, 5, m_, "natverk", [("natverk.antal_vardar(26)", 62, ""), ("natverk.antal_vardar(24)", 254, ""),
                                         ("natverk.antal_vardar(30)", 2, "")])
    funktionstest(o, 6, m_, "natverk", [('natverk.samma_subnat("192.168.10.77", "192.168.10.100", 26)', True, ""),
                                         ('natverk.samma_subnat("192.168.10.77", "192.168.10.130", 26)', False, ""),
                                         ('natverk.samma_subnat("10.0.0.1", "10.0.255.1", 16)', True, "")])
    funktionstest(o, 7, m_, "natverk", [('natverk.sla_upp("localhost")', "127.0.0.1", "Använd socket.gethostbyname.")])
    with testserver() as port:
        stangd = stangd_port()
        funktionstest(o, 8, m_, "natverk", [(f'natverk.port_oppen("127.0.0.1", {port})', True, "Porten är öppen."),
                                             (f'natverk.port_oppen("127.0.0.1", {stangd}, 1)', False, "Porten är stängd.")])
        funktionstest(o, 9, m_, "natverk", [
            (f'natverk.http_get("127.0.0.1", {port}, "/hej")', lambda s: isinstance(s, list) and s[0] == 200 and "Hej från kontrollen" in str(s[1]),
             "Ska vara (200, 'Hej från kontrollen')."),
            (f'natverk.http_get("127.0.0.1", {port}, "/saknas")', lambda s: isinstance(s, list) and s[0] == 404,
             "Statuskoden ska vara ett tal, 404.")])
    if "http_get" in (las_fil(m_, "natverk.py") or "") and re.search(r"\b(urllib|requests|http\.client)\b", las_fil(m_, "natverk.py") or ""):
        if o.resultat[9][0]:
            o.satt(9, False, "http_get ska använda socket, inte urllib, requests eller http.client.")
    server = las_fil(m_, "eko", "server.py") or ""
    if "TODO" in server and "accept()" not in server.replace("# TODO: anslutning, adress = server.accept()", ""):
        o.fel([10, 11], "Skriv klart eko/server.py först.")
        return o
    try:
        kraver_docker()
        with Miljo("17") as m:
            tagg = m.bygg(os.path.join(m_, "eko"))
            namn = m.kor(tagg, alias="eko")
            vard = m.adress(namn, "eko")

            def prata(text, s=None):
                ny = s is None
                s = s or socket.create_connection((vard, 7000), timeout=3)
                s.sendall(text.encode())
                svar = b""
                while not svar.endswith(b"\n"):
                    bit = s.recv(1024)
                    if not bit:
                        break
                    svar += bit
                if ny:
                    s.close()
                return svar.decode("utf-8", "replace")

            svar = vanta(lambda: _forsok(lambda: prata("hej\n")), 15)
            o.satt(10, svar == "HEJ\n", f"Skickade 'hej', fick {svar!r}. Ska vara 'HEJ' och radslut.")
            try:
                a = socket.create_connection((vard, 7000), timeout=3)
                prata("första\n", a)
                b = prata("två\n")
                a.close()
                o.satt(11, b == "TVÅ\n", "En andra klient fick inget svar medan den första var ansluten. Använd trådar.")
            except OSError as fel:
                o.satt(11, False, f"En andra klient fick inget svar medan den första var ansluten ({fel}). Använd trådar.")
    except Fel as fel:
        o.fel([10, 11], str(fel))
    return o


def _forsok(funktion):
    try:
        return funktion()
    except OSError:
        return None


# =========================================================================== 18 automatisering

DOCKER_PS = "\n".join(json.dumps(d) for d in [
    {"Names": "chatt-klient1-1", "Image": "chatt-klient1", "Status": "Up 3 minutes", "ID": "a1"},
    {"Names": "chatt-chattserver-1", "Image": "chatt-chattserver", "Status": "Exited (137) 2 minutes ago", "ID": "b2"},
    {"Names": "webb", "Image": "nginx:alpine", "Status": "Exited (0) 1 hour ago", "ID": "c3"},
])


def kontroll_18():
    o = Ovning("18", [
        "las_tjanster", "kontrollera: en tjänst som svarar", "kontrollera: fel och tjänster som inte svarar",
        "kontrollera_alla", "rapport", "halsokontroll.py som program",
        "tolka_docker_ps", "stoppade", "fraga_prometheus",
    ])
    m_ = o.mapp
    with tempfile.TemporaryDirectory() as tmp, testserver() as port:
        bas = f"http://127.0.0.1:{port}"
        dod = f"http://127.0.0.1:{stangd_port()}/"
        lista = [{"namn": "hej", "url": bas + "/hej"}, {"namn": "nere", "url": dod}]
        fil = os.path.join(tmp, "tjanster.json")
        with open(fil, "w", encoding="utf-8") as f:
            json.dump(lista, f)
        funktionstest(o, 1, m_, "automatisering", [(f"automatisering.las_tjanster({fil!r})", lista, "Använd json.load.")])
        funktionstest(o, 2, m_, "automatisering", [
            (f"automatisering.kontrollera({bas + '/hej'!r})",
             lambda r: isinstance(r, dict) and r.get("ok") is True and r.get("status") == 200 and isinstance(r.get("ms"), (int, float)),
             'Ska vara {"url": ..., "ok": True, "status": 200, "ms": ...}.')])
        funktionstest(o, 3, m_, "automatisering", [
            (f"automatisering.kontrollera({bas + '/fel'!r})", lambda r: isinstance(r, dict) and r.get("ok") is False and r.get("status") == 500,
             "Statuskod 500 ska ge ok False och status 500 (fånga urllib.error.HTTPError)."),
            (f"automatisering.kontrollera({dod!r}, 1)", lambda r: isinstance(r, dict) and r.get("ok") is False and r.get("status") is None,
             "En tjänst som inte svarar ska ge ok False och status None (fånga URLError och OSError).")])
        funktionstest(o, 4, m_, "automatisering", [
            (f"automatisering.kontrollera_alla({lista!r})",
             lambda r: isinstance(r, list) and len(r) == 2 and r[0].get("namn") == "hej" and r[0].get("ok") is True
             and r[1].get("namn") == "nere" and r[1].get("ok") is False,
             "Ett resultat per tjänst, med namn och ok.")])
        exempel = [{"namn": "webb", "url": "u", "ok": True, "status": 200, "ms": 12}, {"namn": "api", "url": "u", "ok": False, "status": None, "ms": None}]

        def bra_rapport(text):
            rader = str(text).splitlines()
            return (any("webb" in r and "✅" in r for r in rader) and any("api" in r and "❌" in r for r in rader)
                    and not any("api" in r and "✅" in r for r in rader))
        funktionstest(o, 5, m_, "automatisering", [(f"automatisering.rapport({exempel!r})", bra_rapport,
                                                    "En rad per tjänst: ✅ och namnet om den är ok, annars ❌ och namnet.")])
        skript = os.path.join(m_, "halsokontroll.py")
        try:
            p = subprocess.run([sys.executable, skript, fil], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, cwd=tmp)
            sparad = json_eller_none(las_fil(tmp, "rapport.json") or "")
            bara_ok = os.path.join(tmp, "ok.json")
            with open(bara_ok, "w", encoding="utf-8") as f:
                json.dump(lista[:1], f)
            p2 = subprocess.run([sys.executable, skript, bara_ok], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, cwd=tmp)
            if p.returncode == 1 and p2.returncode == 0 and isinstance(sparad, list) and len(sparad) == 2 and "hej" in p.stdout:
                o.satt(6, True)
            else:
                fel = (p.stderr.strip().splitlines() or [""])[-1]
                o.satt(6, False, f"Med en tjänst nere ska programmet skriva rapporten, spara rapport.json och avsluta med 1 "
                                 f"(fick {p.returncode}); med alla uppe med 0 (fick {p2.returncode}). {fel}")
        except subprocess.TimeoutExpired:
            o.satt(6, False, "halsokontroll.py tog mer än 30 sekunder.")
        funktionstest(o, 7, m_, "automatisering", [
            (f"automatisering.tolka_docker_ps({DOCKER_PS!r})",
             [{"namn": "chatt-klient1-1", "image": "chatt-klient1", "status": "Up 3 minutes"},
              {"namn": "chatt-chattserver-1", "image": "chatt-chattserver", "status": "Exited (137) 2 minutes ago"},
              {"namn": "webb", "image": "nginx:alpine", "status": "Exited (0) 1 hour ago"}],
             "En dict per rad med namn, image och status (json.loads på varje rad).")])
        funktionstest(o, 8, m_, "automatisering", [
            (f"automatisering.stoppade(automatisering.tolka_docker_ps({DOCKER_PS!r}))", ["chatt-chattserver-1", "webb"], "")])
        uttryck_ = 'sum(rate(chatt_meddelanden_totalt{job="chattserver"}[1m]))'
        funktionstest(o, 9, m_, "automatisering", [
            (f"automatisering.fraga_prometheus({bas!r}, {uttryck_!r})",
             lambda r: isinstance(r, list) and len(r) == 2 and r[0][0].get("fraga") == uttryck_ and r[0][1] == 1.0 and r[1][1] == 0.5,
             "Ska vara [(etiketter, 1.0), (etiketter, 0.5)]. Är frågan URL-kodad (urllib.parse.quote) och värdet ett float?")])
    return o


# =========================================================================== 19 chattbot

def kontroll_19():
    o = Ovning("19", [
        "rakna: + - * /", "rakna: parenteser och felaktiga uttryck", "Ingen eval eller exec",
        "!hjalp", "!tid, och inget svar på vanliga meddelanden", "!emoji och !rakna", "valkomna",
        "Boten är en tjänst i chatt/compose.yaml", "Boten svarar i chatten", "Boten hälsar på nya användare",
    ])
    bot = os.path.join(CHATT, "bot")
    funktionstest(o, 1, bot, "kommandon", [('kommandon.rakna("2+3*4")', 14, "Multiplikation först."),
                                            ('kommandon.rakna("10-4-3")', 3, "Räkna från vänster."),
                                            ('kommandon.rakna("7/2")', 3.5, "")])

    def kastar(uttryck):
        lage, svar = anropa(bot, "kommandon", f"(lambda: (kommandon.rakna({uttryck!r}), 'kastade inget')[1])()")
        return lage == "fel" and "ValueError" in str(svar)
    funktionstest(o, 2, bot, "kommandon", [('kommandon.rakna("(1+2)*3")', 9, ""), ('kommandon.rakna("2*(3+4)/7")', 2, "")])
    if o.resultat[2][0] and not (kastar("2+") and kastar("import os") and kastar("2+(3")):
        o.satt(2, False, 'rakna("2+"), rakna("import os") och rakna("2+(3") ska kasta ValueError.')
    kod = (las_fil(bot, "kommandon.py") or "") + (las_fil(bot, "bot.py") or "")
    if re.search(r"\b(eval|exec)\s*\(", kod):
        o.satt(3, False, "Använd inte eval eller exec: då kan vem som helst i chatten köra kod på servern.")
    else:
        o.satt(3, o.resultat[1][0], "Gör rakna först (uppgift 1).")
    funktionstest(o, 4, bot, "kommandon", [('kommandon.svara("!hjalp")', lambda s: isinstance(s, str) and all(k in s for k in ("!tid", "!rakna", "!emoji")),
                                            "Svaret ska lista !tid, !rakna och !emoji.")])
    funktionstest(o, 5, bot, "kommandon", [('kommandon.svara("!tid")', lambda s: isinstance(s, str) and re.search(r"\b\d{1,2}[:.]\d{2}\b", s), "Svaret ska innehålla klockslaget, t.ex. 14:05."),
                                            ('kommandon.svara("hej")', None, "Boten ska bara svara på kommandon (returnera None).")])
    funktionstest(o, 6, bot, "kommandon", [('kommandon.svara("!emoji")', lambda s: isinstance(s, str) and re.search(r":[a-z0-9_]{2,20}:", s), "Svaret ska innehålla en emojikod."),
                                            ('kommandon.svara("!rakna 6*7")', lambda s: isinstance(s, str) and "42" in s, "Svaret ska innehålla 42.")])
    funktionstest(o, 7, bot, "kommandon", [('kommandon.valkomna("Testare")', lambda s: isinstance(s, str) and "Testare" in s, "Hälsningen ska innehålla namnet.")])
    try:
        kraver_docker()
        config = compose_config(CHATT)
        tj = config.get("services", {}).get("bot")
        bygg = (tj or {}).get("build")
        sokvag = bygg.get("context", "") if isinstance(bygg, dict) else str(bygg or "")
        if not tj or not sokvag.replace("\\", "/").rstrip("/").endswith("bot"):
            o.resten("Lägg till tjänsten bot med build: ./bot i chatt/compose.yaml.")
            return o
        o.satt(8, tj.get("restart") in ("unless-stopped", "always", "on-failure"), "Lägg till restart: unless-stopped för bot.")
        with Miljo("19") as m:
            m.starta_compose(config, utan=("belastning",))
            _, v1 = m.tjanst("klient1")
            vanta(lambda: hamta(f"http://{v1}/").status == 200, 30)
            k = vanta(lambda: _anslut(v1), 20)
            if not k:
                raise Fel("Kunde inte ansluta till chatten på /ws.")
            time.sleep(3)  # låt boten ansluta
            k.alla(1)

            def fran_boten(meddelanden):
                return [x for x in typer(meddelanden, "meddelande") if "bot" in str(x.get("namn", "")).lower()]

            k.skicka(chatt_meddelande("!rakna 6*7"))
            svar = vanta(lambda: fran_boten(k.alla(1.5)), 15, 0)
            o.satt(9, any("42" in str(x.get("text")) for x in svar or []),
                   "Boten svarade inte på !rakna 6*7 i chatten. Läs docker compose logs bot.")
            namn = f"Testare{int(time.time()) % 1000}"
            ny = _anslut(v1)
            ny.alla(1)
            skicka_json(ny, typ="hej", namn=namn)
            svar = vanta(lambda: fran_boten(ny.alla(1.5)), 10, 0)
            o.satt(10, any(namn in str(x.get("text")) for x in svar or []),
                   "Boten hälsade inte. Hanterar bot.py {\"typ\":\"anslot\"} (uppgift 8)? Det kräver övning 13.")
            k.stang()
            ny.stang()
    except (WsFel, OSError) as fel:
        o.fel([9, 10], f"Chatten svarar inte på /ws: {fel}")
    except Fel as fel:
        o.fel([8, 9, 10], str(fel))
    return o


# =========================================================================== körning

KONTROLLER = {nr: globals()[f"kontroll_{nr}"] for nr in OVNINGAR}


def kor(nummer):
    resultat = {"tester": [], "avbrutna": {}, "tid": time.strftime("%Y-%m-%d %H:%M:%S")}
    for nr in nummer:
        if not os.path.isdir(os.path.join(ROT, OVNINGAR[nr][0])):
            continue
        Ovning.senaste = None
        try:
            o = KONTROLLER[nr]()
        except InfraFel as fel:
            # Docker svarar inte: det som redan är kontrollerat (svar, filer, bilder) gäller ändå,
            # resten markeras med ⏸ (Kursappen behåller då förra resultatet för dem)
            resultat["avbrutna"][nr] = str(fel)
            o = Ovning.senaste if Ovning.senaste is not None and Ovning.senaste.nr == nr else Ovning(nr, [])
            o.resten(f"⏸ {fel}")
        except Exception as fel:  # en bugg i kontrollen ska inte stoppa de andra övningarna
            resultat["avbrutna"][nr] = f"Kontrollen kraschade: {type(fel).__name__}: {fel}"
            o = Ovning(nr, [])
        resultat["tester"].extend(o.tester())
    return resultat


def progression(resultat):
    """'23/35 01:5/5 02:4/6 ...' – samma format som i C#-kursen, så att lärarpanelen kan läsa det."""
    per = {}
    for t in resultat["tester"]:
        g, n = per.get(t["nr"], (0, 0))
        per[t["nr"]] = (g + t["ok"], n + 1)
    for nr in resultat.get("avbrutna", {}):
        per.setdefault(nr, (0, 0))  # inga uppgifter alls: visas som "bygg"
    g = sum(v[0] for v in per.values())
    n = sum(v[1] for v in per.values())
    return f"{g}/{n} " + " ".join(f"{nr}:{a}/{b}" if b else f"{nr}:bygg" for nr, (a, b) in sorted(per.items()))


def statusar(resultat, max_langd=140):
    """Progressionsraden uppdelad i GitHub-statusar (högst 140 tecken var):
    progression = "totalt del1 ...", progression-2 = "del ..." osv. Lärarpanelen sätter ihop dem."""
    rad = progression(resultat)
    forsta, *delar = rad.split(" ")
    ut, aktuell = [], forsta
    for d in delar:
        if len(aktuell) + 1 + len(d) > max_langd:
            ut.append(aktuell)
            aktuell = d
        else:
            aktuell += " " + d
    ut.append(aktuell)
    return [("progression" if i == 0 else f"progression-{i + 1}", text) for i, text in enumerate(ut)]


def sammanfattning(resultat):
    tester = resultat["tester"]
    g = sum(t["ok"] for t in tester)
    rader = ["## Resultat för autorättningen", ""]
    rader.append(f"### 🎉 Alla {len(tester)} uppgifter är godkända!" if tester and g == len(tester)
                 else f"### {g} av {len(tester)} uppgifter godkända")
    for nr, fel in resultat.get("avbrutna", {}).items():
        rader.append(f"\n⚠ Övning {nr} kunde inte kontrolleras: {fel}")
    rader += ["", "| | Uppgift | Kommentar |", "|---|---|---|"]
    for t in tester:
        rader.append(f"| {'✅' if t['ok'] else '❌'} | {t['namn']} | {t['meddelande'].replace('|', '/') if not t['ok'] else ''} |")
    return "\n".join(rader)


def detaljer(resultat):
    """Varje uppgift med namn, ok och meddelande, per övning. Lärarpanelen läser det från en check run."""
    ovningar = {}
    for t in resultat["tester"]:
        nr = t["nr"]
        o = ovningar.setdefault(nr, {"nr": nr, "namn": OVNINGAR.get(nr, ("", ""))[1], "tester": []})
        namn = t["namn"][len(nr) + 3:] if t["namn"].startswith(nr + " · ") else t["namn"]
        o["tester"].append({"namn": namn, "ok": bool(t["ok"]), "meddelande": "" if t["ok"] else (t["meddelande"] or "")[:300]})
    for nr, fel in resultat.get("avbrutna", {}).items():
        o = ovningar.setdefault(nr, {"nr": nr, "namn": OVNINGAR.get(nr, ("", ""))[1], "tester": []})
        o["fel"] = fel[:300]
    return {"v": 1, "kurs": "docker", "ovningar": [ovningar[n] for n in sorted(ovningar)]}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("ovningar", nargs="*", help="övningsnummer, t.ex. 03 06 (tomt = alla)")
    p.add_argument("--json", help="spara resultatet i den här filen")
    p.add_argument("--progression", metavar="JSON", help="skriv progressionsraden från en resultatfil")
    p.add_argument("--sammanfattning", metavar="JSON", help="skriv en tabell från en resultatfil")
    p.add_argument("--statusar", metavar="JSON", help="skriv GitHub-statusarna (namn TAB text), en per rad")
    p.add_argument("--detaljer", metavar="JSON", help="skriv alla uppgifter med meddelanden som JSON (för lärarpanelen)")
    p.add_argument("--stada", action="store_true", help="ta bort rester från kontroller som avbröts")
    a = p.parse_args()
    if a.progression or a.sammanfattning or a.statusar or a.detaljer:
        with open(a.progression or a.sammanfattning or a.statusar or a.detaljer, encoding="utf-8") as f:
            r = json.load(f)
        if a.detaljer:
            print(json.dumps(detaljer(r), ensure_ascii=False))
        elif a.statusar:
            for namn, text in statusar(r):
                print(f"{namn}\t{text}")
        else:
            print(progression(r) if a.progression else sammanfattning(r))
        return
    if a.stada:
        from verktyg import stada_gamla
        stada_gamla()
        return
    nummer = [n.zfill(2) for n in a.ovningar] or list(OVNINGAR)
    okanda = [n for n in nummer if n not in OVNINGAR]
    if okanda:
        p.error("okänd övning: " + ", ".join(okanda))
    r = kor(nummer)
    if a.json == "-":
        # Kursappen läser resultatet härifrån
        print(json.dumps(r, ensure_ascii=False))
        return
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
    for t in r["tester"]:
        print(("✅ " if t["ok"] else "❌ ") + t["namn"] + ("" if t["ok"] else f"\n     {t['meddelande']}"))
    for nr, fel in r["avbrutna"].items():
        print(f"⚠ Övning {nr}: {fel}")
    print(progression(r))


if __name__ == "__main__":
    main()
