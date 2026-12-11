"""KURSAPPEN för Docker-kursen: elevens dashboard.

  - bevakar elevens filer och kör kontrollerna för den övning som ändrats
  - visar resultatet på http://localhost:5283 och uppdateras av sig själv
  - visar kursens innehåll (README, guider och övningar) så att det är lätt att läsa och hitta
  - är bara elevens egen: den skickar ingenting till läraren (läraren ser det som är pushat till GitHub)
  - sparar (commit) och pushar elevens arbete av sig själv, så att autorättningen och läraren
    ser progressionen utan att eleven behöver komma ihåg att pusha

Installera:  installera.cmd i repots rotmapp (ikon i Start-menyn och på skrivbordet)
Kör direkt:  dashboard.cmd i repots rotmapp

På Windows körs appen i en container (kursappen-docker), så eleven behöver ingen Python på datorn.
Containern har repot på /kurs och Dockers socket. Det som måste göras på datorn (pusha med elevens
inloggning, hitta lärarpanelen i nätverket) gör verktyg/bakgrund.ps1, som skriver till .git/kursappen.

Kontrollerna körs i en container (imagen kursappen-kontroll, som appen bygger
själv), eftersom de måste kunna nå de testcontainrar de startar.
Elevens inställningar sparas i %APPDATA%\\KursappenDocker (macOS/Linux: ~/.config/KursappenDocker).
Bara Pythons standardbibliotek används.

Val:  --inte-oppna   öppna inte webbläsaren (används när appen startar med Windows)
      --bygg         bygg bara kontroll-imagen (används av installera.cmd)
      --testa 05 06  kör kontrollerna en gång och skriv resultatet (används av testa.cmd)
"""
import hashlib
import importlib
import json
import os
import queue
import re
import socket
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import subprocess
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

APPMAPP = os.path.dirname(os.path.abspath(__file__))
KURS = os.environ.get("KURS_MAPP") or os.path.abspath(os.path.join(APPMAPP, "..", ".."))
DATA = os.environ.get("DATA_MAPP") or os.path.join(
    os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config"), "KursappenDocker")
PORT = int(os.environ.get("PORT", "5283"))
I_DOCKER = os.environ.get("KURSAPPEN_I_DOCKER") == "1"   # appen körs i containern kursappen-docker
LARAREN = "OskarRayFrayssinet"
KURS_ID = "docker"
UPPTACKT_PORT = 5282
KONTROLLMAPP = os.path.join(KURS, "verktyg", "kontroll")

sys.path.insert(0, KONTROLLMAPP)
os.makedirs(DATA, exist_ok=True)

# Utan konsolfönster (pythonw) skrivs utskrifterna till en loggfil
if sys.stdout is None or sys.stderr is None:
    _logg = open(os.path.join(DATA, "kursappen.log"), "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stderr = _logg

# Programmen startas utan att ett konsolfönster blinkar upp (Windows)
DOLT = {"creationflags": 0x08000000} if os.name == "nt" else {}

# Övningar som påverkas när en mapp ändras (utöver övningens egen mapp)
BEROENDEN = {
    "chatt": ["11", "12", "13", "16", "19"],
    "14-prometheus": ["15"],
}
IGNORERA = {".git", "node_modules", "verktyg", ".github", "__pycache__", "bin", "obj", ".vscode", ".idea"}


# --------------------------------------------------------------------------- små hjälpare

def las_json(fil, standard):
    try:
        with open(fil, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return standard


def skriv_json(fil, data):
    tmp = fil + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, fil)


def fingeravtryck_for(mapp):
    h = hashlib.sha256()
    for rot, mappar, filer in sorted(os.walk(mapp)):
        mappar[:] = sorted(m for m in mappar if m not in ("__pycache__",))
        for f in sorted(filer):
            with open(os.path.join(rot, f), "rb") as fil:
                h.update(f.encode() + fil.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def mappsignatur(namn):
    """Ändras när någon fil i mappen ändras."""
    h = hashlib.sha256()
    for rot, mappar, filer in os.walk(os.path.join(KURS, namn)):
        mappar[:] = sorted(m for m in mappar if m not in IGNORERA)
        for f in sorted(filer):
            try:
                s = os.stat(os.path.join(rot, f))
                h.update(f"{rot}/{f}:{s.st_mtime_ns}:{s.st_size};".encode())
            except OSError:
                pass
    return h.hexdigest()[:16]


def signatur(mapp):
    """Signaturen för en övning: dess egen mapp och mapparna den bygger på."""
    delar = [mapp] + [m for m, beroende in BEROENDEN.items() if mapp[:2] in beroende]
    return "-".join(mappsignatur(m) for m in sorted(delar))


# --------------------------------------------------------------------------- inställningar och git

class Installningar:
    FIL = os.path.join(DATA, "installningar.json")

    def __init__(self):
        d = las_json(self.FIL, {})
        self.id = d.get("id") or "dk" + uuid.uuid4().hex[:10]
        self.namn = d.get("namn") or ""
        self.lararpanel = d.get("lararpanel") or ""
        self.spara()

    def spara(self):
        d = las_json(self.FIL, {})
        d.update({"id": self.id, "namn": self.namn, "lararpanel": self.lararpanel})
        skriv_json(self.FIL, d)


def git_config():
    """Läser .git/config i repot: remotes och user.name."""
    text = ""
    try:
        with open(os.path.join(KURS, ".git", "config"), encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        pass
    remotes, sektion, namn = {}, None, ""
    for rad in text.splitlines():
        rad = rad.strip()
        m = re.match(r'\[remote "([^"]+)"\]', rad)
        if m:
            sektion = m.group(1)
            continue
        if rad.startswith("["):
            sektion = "user" if rad == "[user]" else None
            continue
        m = re.match(r"(\w+)\s*=\s*(.*)", rad)
        if m and sektion == "user" and m.group(1) == "name":
            namn = m.group(2).strip()
        elif m and sektion and m.group(1) == "url":
            agare = re.search(r"github\.com[:/]([A-Za-z0-9-]+)/", m.group(2))
            remotes[sektion] = agare.group(1) if agare else ""
    return remotes, namn


def git_lage():
    remotes, _ = git_config()
    origin, upstream = remotes.get("origin", ""), remotes.get("upstream", "")
    fel = bool(origin) and (origin.lower() == LARAREN.lower() or origin.lower() == upstream.lower())
    return {"origin": origin, "upstream": upstream, "originFel": fel, "upstreamSaknas": not upstream}


INST = Installningar()


def elevnamn():
    if INST.namn.strip():
        return INST.namn.strip()
    _, namn = git_config()
    return namn or os.environ.get("USERNAME") or os.environ.get("USER") or "Elev"


# --------------------------------------------------------------------------- händelser till webbsidan (SSE)

class Handelser:
    def __init__(self):
        self.klienter = []
        self.las = threading.Lock()

    def skicka(self, typ, data):
        text = f"event: {typ}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
        with self.las:
            for q in self.klienter:
                q.put(text)

    def ny(self):
        q = queue.Queue()
        with self.las:
            self.klienter.append(q)
        return q

    def bort(self, q):
        with self.las:
            if q in self.klienter:
                self.klienter.remove(q)


HANDELSER = Handelser()


# --------------------------------------------------------------------------- kontroller

def docker(*argument, timeout=60):
    try:
        p = subprocess.run(["docker", *argument], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout, **DOLT)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except FileNotFoundError:
        return 127, "Hittar inte programmet docker. Är Docker Desktop installerat?"
    except subprocess.TimeoutExpired:
        return 124, f"docker {' '.join(argument[:2])} tog för lång tid."


def kontrollimage():
    """Namnet på kontroll-imagen. Taggen ändras när läraren ändrar dess Dockerfile, så att den byggs om."""
    with open(os.path.join(KONTROLLMAPP, "Dockerfile"), "rb") as f:
        return "kursappen-kontroll:" + hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()[:12]


def bygg_kontrollimage(visa=False):
    """Bygger kontroll-imagen om den saknas. Returnerar ett felmeddelande, eller None om allt gick bra."""
    if I_DOCKER:
        return None  # appen körs redan i kontroll-imagen
    namn = kontrollimage()
    if docker("image", "inspect", namn)[0] == 0:
        return None
    print(f"Bygger {namn} (görs en gång) ...")
    if visa:
        kod = subprocess.call(["docker", "build", "-t", namn, KONTROLLMAPP])
        return None if kod == 0 else "Kunde inte bygga kontroll-imagen. Läs felet ovanför."
    kod, ut = docker("build", "-t", namn, KONTROLLMAPP, timeout=900)
    if kod != 0:
        print(ut)
        return "Kunde inte bygga kontroll-imagen: " + " ".join(ut.strip().splitlines()[-2:])[:300]
    return None


def kor_kontroll(*argument, timeout=1800):
    """Kör kontroll.py i en container med repot på /kurs och Dockers socket."""
    if I_DOCKER:
        # Appen körs redan i en sådan container: kör kontroll.py direkt
        try:
            p = subprocess.run([sys.executable, os.path.join(KONTROLLMAPP, "kontroll.py"), *argument], capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=timeout, cwd=KURS)
            return p.returncode, (p.stdout or "") + (p.stderr or "")
        except subprocess.TimeoutExpired:
            return 124, "Kontrollen tog för lång tid."
    return docker("run", "--rm", "-v", f"{KURS}:/kurs", "-v", "/var/run/docker.sock:/var/run/docker.sock",
                  kontrollimage(), "python", "/kurs/verktyg/kontroll/kontroll.py", *argument, timeout=timeout)


class Kontrollerare:
    CACHE = os.path.join(DATA, "resultat.json")

    def __init__(self):
        self.resultat = las_json(self.CACHE, {})
        self.ko = []
        self.kor = None
        self.docker_ok = None
        self.las = threading.Lock()
        self.signal = threading.Event()
        self.lyssnare = []
        self.kontroll = None
        self.problem = None

    def ladda(self):
        """Läser in listan med övningar på nytt, så att lärarens nya övningar syns direkt."""
        try:
            for namn in ("verktyg", "wsklient", "kontroll"):
                if namn in sys.modules:
                    importlib.reload(sys.modules[namn])
                else:
                    importlib.import_module(namn)
            self.kontroll = sys.modules["kontroll"]
        except Exception as fel:  # noqa: BLE001  (t.ex. en halvsparad fil efter git pull)
            print("Kunde inte läsa kontrollerna:", fel)
        return self.kontroll

    def ovningar(self):
        k = self.kontroll or self.ladda()
        if k is None:
            return []
        return [(nr, mapp, namn) for nr, (mapp, namn) in k.OVNINGAR.items() if os.path.isdir(os.path.join(KURS, mapp))]

    def kolla(self, nummer):
        with self.las:
            for nr in nummer:
                if nr not in self.ko and nr != self.kor:
                    self.ko.append(nr)
            self.ko.sort()
        self.signal.set()
        self.meddela()

    def arbeta(self):
        forsta = True
        while True:
            self.signal.wait(5)
            self.signal.clear()
            while True:
                with self.las:
                    if not self.ko:
                        break
                if forsta and self.redo():
                    forsta = False
                    kor_kontroll("--stada", timeout=300)  # rester från en kontroll som avbröts
                with self.las:
                    if not self.ko:
                        break
                    self.kor = self.ko.pop(0)
                self.meddela()
                self.kor_en(self.kor)
                with self.las:
                    self.kor = None
                self.meddela()
                for f in self.lyssnare:
                    f()

    def redo(self):
        """Är Docker igång och finns kontroll-imagen? Sätter docker_ok och self.problem."""
        kod, _ = docker("version", "--format", "{{.Server.Version}}", timeout=20)
        self.docker_ok = kod == 0
        if not self.docker_ok:
            self.problem = "Docker svarar inte. Är Docker Desktop igång?"
            return False
        self.problem = bygg_kontrollimage()
        return self.problem is None

    def kor_en(self, nr):
        mapp = dict((n, m) for n, m, _ in self.ovningar()).get(nr, "")
        sig = signatur(mapp) if mapp else ""
        if not self.redo():
            r = {"tester": [], "avbrutna": {nr: self.problem}}
        else:
            kod, ut = kor_kontroll(nr, "--json", "-")
            rad = next((r for r in reversed(ut.strip().splitlines()) if r.startswith("{")), "")
            try:
                r = json.loads(rad)
            except json.JSONDecodeError:
                r = {"tester": [], "avbrutna": {nr: "Kontrollen kunde inte köras: " + " ".join(ut.strip().splitlines()[-2:])[:300]}}
        gammalt = self.resultat.get(nr, {})
        if nr in r.get("avbrutna", {}):
            # Docker är inte igång e.d.: det som kunde kontrolleras gäller, resten behåller förra resultatet
            forra = {x["namn"]: x for x in gammalt.get("tester", [])}
            tester = [forra.get(x["namn"], x) if x["meddelande"].startswith("⏸") else x for x in r["tester"]]
            self.resultat[nr] = {**gammalt, "tester": tester or gammalt.get("tester", []),
                                 "avbruten": r["avbrutna"][nr], "tid": time.strftime("%H:%M")}
        else:
            self.resultat[nr] = {"tester": r["tester"], "avbruten": None, "tid": time.strftime("%H:%M"), "signatur": sig}
        skriv_json(self.CACHE, self.resultat)

    def status(self):
        ovningar, g_alla, t_alla, nasta = [], 0, 0, None
        for nr, mapp, namn in self.ovningar():
            r = self.resultat.get(nr, {})
            tester = r.get("tester", [])
            g = sum(1 for t in tester if t["ok"])
            g_alla += g
            t_alla += len(tester)
            if nasta is None:
                forsta = next((t for t in tester if not t["ok"]), None)
                if forsta:
                    nasta = {"namn": forsta["namn"], "meddelande": forsta["meddelande"]}
            ovningar.append({"nr": nr, "namn": namn, "mapp": mapp, "godkanda": g, "totalt": len(tester),
                             "tid": r.get("tid"), "avbruten": r.get("avbruten"), "tester": tester,
                             "kors": self.kor == nr, "iKo": nr in self.ko})
        return {"elev": elevnamn(), "git": git_lage(), "docker": self.docker_ok, "godkanda": g_alla, "totalt": t_alla,
                "nasta": nasta, "ovningar": ovningar, "kor": self.kor, "nyVersion": ny_version(),
                "autopush": AUTOPUSH.lage()}

    def meddela(self):
        HANDELSER.skicka("status", self.status())


KONTROLL = Kontrollerare()


# --------------------------------------------------------------------------- filbevakning

def bevaka():
    """Tittar efter ändrade filer varannan sekund (fungerar även med mappar från Windows)."""
    senast = None
    while True:
        if ny_version():
            starta_om()
        tider = {}
        try:
            for namn in sorted(os.listdir(KURS)):
                mapp = os.path.join(KURS, namn)
                if not os.path.isdir(mapp) or namn in IGNORERA or namn.startswith("."):
                    continue
                h = 0
                for rot, mappar, filer in os.walk(mapp):
                    mappar[:] = [m for m in mappar if m not in IGNORERA]
                    for f in filer:
                        try:
                            s = os.stat(os.path.join(rot, f))
                            h ^= hash((f, rot, s.st_mtime_ns, s.st_size))
                        except OSError:
                            pass
                tider[namn] = h
        except OSError:
            time.sleep(5)
            continue
        if senast is not None:
            andrade = [n for n in tider if tider[n] != senast.get(n)] + [n for n in senast if n not in tider]
            nummer = set()
            for n in andrade:
                if re.match(r"^\d\d-", n):
                    nummer.add(n[:2])
                nummer.update(BEROENDEN.get(n, []))
            if andrade:
                AUTOPUSH.andrat()
            if nummer:
                time.sleep(1.2)  # vänta tills eleven har sparat klart
                KONTROLL.kolla(sorted(nummer))
        senast = tider
        time.sleep(2)


# --------------------------------------------------------------------------- autopush

# Filer som läraren äger: efter en hämtning är de alltid exakt lärarens version (elevens svar och kod rörs inte)
LARARENS_FILER = ["verktyg", ".github", "guider", "README.md", "COMMANDS.md", "installera.cmd", "avinstallera.cmd",
                  "dashboard.cmd", "dashboard.sh", "testa.cmd", "testa.sh", "uppdatera.cmd", "uppdatera.sh",
                  ".gitattributes", ".gitignore", ":(glob)*/README.md", ":(glob)*/bilder/README.md"]


class Autopush:
    """Committar och pushar elevens arbete av sig själv till elevens fork.

    När eleven har sparat något och sedan varit stilla i LUGN sekunder görs en commit och en push,
    högst en gång var INTERVALL sekund. Varje push startar autorättningen på GitHub, och läraren ser
    progressionen i Lärarpanelen. Pushar aldrig till lärarens repo och rör inget mitt i en merge.
    Hämtar också lärarens nya commits (upstream) och slår ihop dem. Där både eleven och läraren har
    ändrat samma rader vinner elevens rader, precis som i uppdatera.cmd.
    Stängs av med "autopush": false i installningar.json.
    """
    LUGN = 90
    INTERVALL = 240

    def __init__(self):
        self.senast_andrat = 0.0
        self.senast_forsok = 0.0
        self.senast_pushat = None
        self.lage_ = "vantar"
        self.meddelande = ""
        self.knuff = threading.Event()

    def andrat(self):
        self.senast_andrat = time.time()

    def lage(self):
        if I_DOCKER:
            # bakgrund.ps1 på datorn pushar (med elevens inloggning) och skriver hur det gick
            d = las_json(os.path.join(DATA, "autopush.json"), {})
            return {"lage": d.get("lage", "vantar"), "meddelande": d.get("meddelande", ""), "senast": d.get("senast")}
        return {"lage": self.lage_, "meddelande": self.meddelande, "senast": self.senast_pushat}

    @staticmethod
    def git(*argument, timeout=120):
        miljo = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never", LC_ALL="C")
        try:
            p = subprocess.run(["git", "-C", KURS, *argument], capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=timeout, env=miljo, **DOLT)
            return p.returncode, ((p.stdout or "") + (p.stderr or "")).strip()
        except FileNotFoundError:
            return 127, "git är inte installerat."
        except subprocess.TimeoutExpired:
            return 124, f"git {argument[0]} tog för lång tid."

    def satt(self, lage, meddelande=""):
        if (lage, meddelande) != (self.lage_, self.meddelande):
            self.lage_, self.meddelande = lage, meddelande
            KONTROLL.meddela()

    def loop(self):
        time.sleep(20)
        while True:
            try:
                self.forsok()
            except Exception as fel:  # aldrig krascha appen för en push
                print("autopush:", fel)
            self.knuff.wait(30)
            self.knuff.clear()

    def forsok(self):
        if las_json(Installningar.FIL, {}).get("autopush") is False:
            return self.satt("av", "Autopush är avstängd.")
        lage = git_lage()
        if not lage["origin"]:
            return self.satt("fel", "Repot saknar origin. Har du klonat din fork?")
        if lage["originFel"]:
            return self.satt("fel", "origin pekar på lärarens repo. Se den röda rutan.")
        gitmapp = os.path.join(KURS, ".git")
        if any(os.path.exists(os.path.join(gitmapp, f)) for f in ("MERGE_HEAD", "rebase-merge", "rebase-apply", "CHERRY_PICK_HEAD")):
            return self.satt("vantar", "Väntar: en merge pågår. Kör uppdatera.cmd eller avsluta mergen.")
        kod, gren = self.git("symbolic-ref", "--short", "-q", "HEAD")
        if kod != 0 or not gren:
            return self.satt("vantar", "Väntar: du står inte på en gren (detached HEAD).")
        nu = time.time()
        if nu - self.senast_andrat < self.LUGN or nu - self.senast_forsok < self.INTERVALL:
            return
        kod, andringar = self.git("status", "--porcelain")
        if kod != 0:
            return self.satt("fel", "git status: " + andringar[-200:])
        kod, foran = self.git("rev-list", "--count", f"origin/{gren}..HEAD")
        har_osparat = bool(andringar)
        har_opushat = kod != 0 or (foran.isdigit() and int(foran) > 0)
        nytt_fran_lararen = False
        if lage["upstream"] and nu - getattr(self, "senast_hamtat", 0) > self.INTERVALL:
            self.senast_hamtat = nu
            if self.git("fetch", "-q", "upstream")[0] == 0:
                kod, nya = self.git("rev-list", "--count", f"HEAD..upstream/{gren}")
                nytt_fran_lararen = kod == 0 and nya.isdigit() and int(nya) > 0
        if not har_osparat and not har_opushat and not nytt_fran_lararen:
            if self.lage_ not in ("ok",):
                self.satt("ok", "Allt är pushat.")
            return
        self.senast_forsok = nu
        if har_osparat:
            self.git("add", "-A")
            identitet = []
            if self.git("config", "user.email")[0] != 0:
                identitet = ["-c", f"user.name={elevnamn()}", "-c", f"user.email={lage['origin']}@users.noreply.github.com"]
            kod, ut = self.git(*identitet, "commit", "-q", "-m", f"Autosparat av Kursappen {time.strftime('%Y-%m-%d %H:%M')}")
            if kod != 0 and "nothing to commit" not in ut:
                return self.satt("fel", "Kunde inte committa: " + ut[-200:])
        if nytt_fran_lararen and not self.hamta_fran_lararen(gren):
            return
        kod, ut = self.git("push", "-q", "origin", f"HEAD:{gren}")
        if kod != 0 and ("rejected" in ut or "fetch first" in ut or "non-fast-forward" in ut):
            # GitHub har commits som inte finns här (t.ex. pushat från en annan dator): slå ihop, dina rader vinner
            self.git("pull", "-q", "--no-rebase", "--no-edit", "-X", "ours", "origin", gren)
            kod, ut = self.git("push", "-q", "origin", f"HEAD:{gren}")
        if kod != 0:
            if "Authentication" in ut or "could not read Username" in ut or "terminal prompts disabled" in ut or "403" in ut:
                return self.satt("fel", "Kursappen får inte pusha åt dig än. Kör git push en gång i terminalen och logga in.")
            return self.satt("fel", "Push misslyckades: " + ut.splitlines()[-1][:200] if ut else "Push misslyckades.")
        self.senast_pushat = time.strftime("%H:%M")
        self.satt("ok", f"Pushat {self.senast_pushat}. Läraren ser din progression om några minuter.")


    def hamta_fran_lararen(self, gren):
        """Slår ihop lärarens nya commits. Dina rader vinner vid krock. Avbryter om det inte går."""
        kod, ut = self.git("merge", "-q", "--no-edit", "-X", "ours", "-m", "Uppdatering från läraren", f"upstream/{gren}")
        if kod != 0:
            # kvarvarande krockar, t.ex. en fil som den ena har tagit bort: behåll din version om den finns
            _, filer = self.git("diff", "--name-only", "--diff-filter=U")
            for fil in filer.splitlines():
                if self.git("checkout", "--ours", "--", fil)[0] == 0 and os.path.exists(os.path.join(KURS, fil)):
                    self.git("add", "--", fil)
                else:
                    self.git("checkout", "--theirs", "--", fil)
                    self.git("add", "-A", "--", fil)
            kod, ut = self.git("commit", "-q", "--no-edit")
            if kod != 0:
                self.git("merge", "--abort")
                self.satt("fel", "Lärarens uppdatering gick inte att slå ihop. Kör uppdatera.cmd.")
                return False
        # Lärarens filer ska vara exakt lärarens version (en sammanslagning kan annars ge en blandning)
        self.git("checkout", f"upstream/{gren}", "--", *LARARENS_FILER)
        self.git("add", "-A", "--", *LARARENS_FILER)
        if self.git("diff", "--cached", "--quiet")[0] != 0:
            self.git("commit", "-q", "-m", "Lärarens filer som läraren har dem")
        print("autopush: hämtade lärarens uppdatering")
        return True


AUTOPUSH = Autopush()


# --------------------------------------------------------------------------- lärarpanelen

class Lararkoppling:
    def __init__(self):
        self.adress = None
        self.ansluten = False
        self.quiz = None
        self.senaste_quiz = None
        self.senast_skickat = 0
        self.andrat = True

    def lage(self):
        manuell = INST.lararpanel
        if self.ansluten:
            text = f"Ansluten till lärarpanelen ({self.adress})"
        elif manuell:
            text = f"Kan inte nå lärarpanelen på {manuell}"
        else:
            text = "Söker efter lärarpanelen i nätverket…"
        return {"ansluten": self.ansluten, "adress": self.adress, "manuell": bool(INST.lararpanel), "text": text}

    def http(self, metod, sokvag, data=None, timeout=4):
        fraga = urllib.request.Request(self.adress + sokvag, method=metod,
                                       data=json.dumps(data).encode() if data is not None else None,
                                       headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(fraga, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")

    @staticmethod
    def upptack():
        """Frågar hela nätverket efter lärarpanelen. Den svarar med sin port (samma som C#-kursens Kursapp)."""
        if I_DOCKER:
            # Från en container når frågan inte klassrummets nätverk. bakgrund.ps1 frågar och skriver adressen hit.
            try:
                with open(os.path.join(DATA, "larare.txt"), encoding="utf-8-sig") as f:
                    return f.read().strip() or None
            except OSError:
                return None
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            s.settimeout(2)
            s.sendto(b"LARARPANEL?", ("255.255.255.255", UPPTACKT_PORT))
            s.sendto(b"LARARPANEL?", ("127.0.0.1", UPPTACKT_PORT))
            data, (ip, _) = s.recvfrom(256)
            s.close()
            text = data.decode(errors="replace")
            if text.startswith("LARARPANEL "):
                return f"http://{ip}:{text.split()[1]}"
        except OSError:
            pass
        return None

    @staticmethod
    def normalisera(adress):
        adress = (adress or "").strip().rstrip("/")
        if adress and not adress.startswith("http"):
            adress = "http://" + (adress if ":" in adress else adress + ":5280")
        return adress

    def byt_adress(self):
        self.ansluten = False
        self.adress = None
        HANDELSER.skicka("larare", self.lage())

    def progression(self):
        s = KONTROLL.status()
        return {
            "id": INST.id, "kurs": KURS_ID, "namn": s["elev"],
            "github": "" if s["git"]["originFel"] else s["git"]["origin"],
            "felOrigin": s["git"]["originFel"], "dator": os.environ.get("COMPUTERNAME") or socket.gethostname(),
            "godkanda": s["godkanda"], "totalt": s["totalt"], "kodtips": 0, "nasta": s["nasta"],
            "ovningar": [{"nr": o["nr"], "namn": o["namn"], "godkanda": o["godkanda"], "totalt": o["totalt"],
                          "byggfel": bool(o["avbruten"]) and o["totalt"] == 0, "provkord": None} for o in s["ovningar"]],
        }

    def loop(self):
        while True:
            try:
                if not self.ansluten:
                    self.adress = self.normalisera(INST.lararpanel) or self.upptack()
                    if self.adress:
                        kod, text = self.http("GET", "/api/hej")
                        if kod == 200:
                            self.ansluten = True
                            self.andrat = True
                            HANDELSER.skicka("larare", self.lage())
                if self.ansluten:
                    if self.andrat or time.time() - self.senast_skickat > 30:
                        self.http("POST", "/api/elev/progression", self.progression())
                        self.senast_skickat = time.time()
                        self.andrat = False
                    kod, text = self.http("GET", f"/api/quiz/aktiv?elev={INST.id}")
                    nyckel = text if kod == 200 else ""
                    if nyckel != self.senaste_quiz:
                        self.senaste_quiz = nyckel
                        self.quiz = json.loads(text) if kod == 200 else None
                        HANDELSER.skicka("quiz", self.quiz or {"aktiv": False})
            except (urllib.error.URLError, OSError, ValueError):
                if self.ansluten:
                    self.ansluten = False
                    HANDELSER.skicka("larare", self.lage())
            time.sleep(3 if self.ansluten else 5)

    def skicka_svar(self, quiz_id, svar):
        if not self.ansluten:
            return False
        try:
            kod, _ = self.http("POST", "/api/quiz/svar", {"elev": INST.id, "namn": elevnamn(), "quiz": quiz_id, "svar": svar})
            self.senaste_quiz = None
            return kod == 200
        except (urllib.error.URLError, OSError):
            return False


LARARE = Lararkoppling()
KONTROLL.lyssnare.append(lambda: setattr(LARARE, "andrat", True))


# --------------------------------------------------------------------------- version

BYGGD_FRAN = fingeravtryck_for(APPMAPP)


def ny_version():
    """Läraren har uppdaterat Kursappen (eleven har hämtat med git pull). Då startar appen om sig själv."""
    try:
        return fingeravtryck_for(APPMAPP) != BYGGD_FRAN
    except OSError:
        return False


def starta_om():
    print("Kursappen har uppdaterats. Startar om ...")
    SERVER["server"].shutdown()
    SERVER["server"].server_close()
    if I_DOCKER:
        os.execv(sys.executable, [sys.executable, os.path.abspath(__file__), "--inte-oppna", "--vanta"])
    if os.name == "nt" and lamna_over_till_docker():
        os._exit(0)
    subprocess.Popen([sys.executable, os.path.abspath(__file__), "--inte-oppna", "--vanta"], cwd=KURS, **DOLT)
    os._exit(0)


SERVER = {}


# --------------------------------------------------------------------------- webbservern

class Webb(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def svara(self, kod, data, typ="application/json; charset=utf-8"):
        kropp = data if isinstance(data, bytes) else (data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)).encode()
        self.send_response(kod)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(kropp)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(kropp)

    def las_kropp(self):
        langd = int(self.headers.get("Content-Length") or 0)
        try:
            return json.loads(self.rfile.read(langd) or b"{}")
        except json.JSONDecodeError:
            return {}

    def do_GET(self):
        vag = self.path.split("?")[0]
        if vag == "/api/innehall":
            return self.svara(200, innehall())
        if vag.startswith("/fil/"):
            return self.skicka_fil(urllib.parse.unquote(vag[len("/fil/"):]))
        if vag == "/":
            with open(os.path.join(APPMAPP, "sidor", "index.html"), "rb") as f:
                return self.svara(200, f.read(), "text/html; charset=utf-8")
        if vag == "/markdown.js":
            with open(os.path.join(APPMAPP, "sidor", "markdown.js"), "rb") as f:
                return self.svara(200, f.read(), "text/javascript; charset=utf-8")
        if vag == "/api/status":
            return self.svara(200, KONTROLL.status())
        if vag == "/api/larare":
            return self.svara(200, LARARE.lage())
        if vag == "/api/quiz":
            return self.svara(200, LARARE.quiz or {"aktiv": False})
        if vag == "/api/installningar":
            return self.svara(200, {"namn": elevnamn(), "egetNamn": INST.namn, "lararpanel": INST.lararpanel,
                                    "hittad": LARARE.adress if LARARE.ansluten and not INST.lararpanel else ""})
        if vag == "/api/handelser":
            return self.handelser()
        self.svara(404, {"fel": "finns inte"})

    def do_POST(self):
        vag = self.path.split("?")[0]
        d = self.las_kropp()
        if vag == "/api/kor":
            nr = d.get("nr")
            KONTROLL.kolla([nr] if nr else [n for n, _, _ in KONTROLL.ovningar()])
            return self.svara(200, {"ok": True})
        if vag == "/api/installningar":
            INST.namn = str(d.get("namn") or "").strip()[:60]
            INST.lararpanel = LARARE.normalisera(str(d.get("lararpanel") or ""))
            INST.spara()
            LARARE.byt_adress()
            KONTROLL.meddela()
            return self.svara(200, {"ok": True})
        if vag == "/api/quiz/svar":
            ok = LARARE.skicka_svar(d.get("quiz"), d.get("svar"))
            return self.svara(200 if ok else 503, {"ok": ok})
        if vag == "/api/stang":
            # används av installera.cmd och avinstallera.cmd
            self.svara(200, {"ok": True})
            threading.Thread(target=lambda: (time.sleep(0.3), os._exit(0)), daemon=True).start()
            return
        self.svara(404, {"fel": "finns inte"})

    def skicka_fil(self, relativ):
        """Läsning i appen: markdown, text och bilder från repot (inte .git eller filer utanför repot)."""
        fil = os.path.realpath(os.path.join(KURS, relativ))
        ext = os.path.splitext(fil)[1].lower()
        typ = FILTYPER.get(ext) if ext or os.path.basename(fil).startswith("Dockerfile") else None
        if (typ is None or not fil.startswith(os.path.realpath(KURS) + os.sep)
                or os.sep + ".git" + os.sep in fil or not os.path.isfile(fil)):
            return self.svara(404, {"fel": "finns inte"})
        with open(fil, "rb") as f:
            return self.svara(200, f.read(), typ)

    def handelser(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        q = HANDELSER.ny()
        try:
            self.wfile.write(b": ansluten\n\n")
            self.wfile.flush()
            while True:
                try:
                    text = q.get(timeout=20)
                except queue.Empty:
                    text = ": hej\n\n"
                self.wfile.write(text.encode())
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        finally:
            HANDELSER.bort(q)


def autostart():
    """Lägger Kursappen i Windows autostart (en gång), så att den alltid är igång och kan pusha."""
    if os.name != "nt" or las_json(Installningar.FIL, {}).get("autostart") is False:
        return
    mapp = os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs", "Startup")
    fil = os.path.join(mapp, "Kursappen Docker.lnk")
    if not os.path.isdir(mapp) or os.path.exists(fil):
        return
    pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    if not os.path.exists(pythonw):
        return
    app = os.path.abspath(__file__)
    skript = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:KA_FIL);"
              "$s.TargetPath=$env:KA_PY;$s.Arguments='\"'+$env:KA_APP+'\" --inte-oppna';"
              "$s.WorkingDirectory=$env:KA_KURS;$s.Save()")
    try:
        kodad = __import__("base64").b64encode(skript.encode("utf-16-le")).decode()
        subprocess.run(["powershell", "-NoProfile", "-EncodedCommand", kodad], timeout=30, capture_output=True,
                       env=dict(os.environ, KA_FIL=fil, KA_PY=pythonw, KA_APP=app, KA_KURS=KURS), **DOLT)
    except (OSError, subprocess.TimeoutExpired):
        pass


FILTYPER = {".md": "text/markdown; charset=utf-8", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
            ".gif": "image/gif", ".webp": "image/webp", ".svg": "image/svg+xml",
            **{e: "text/plain; charset=utf-8" for e in (".txt", ".py", ".yaml", ".yml", ".conf", ".json", ".js", ".html",
                                                        ".css", ".sh", ".cmd", ".ps1", ".ini", ".toml", "")}}


def rubrik(fil, standard):
    """Första raden som börjar med '# ' i en markdown-fil."""
    try:
        with open(fil, encoding="utf-8", errors="replace") as f:
            for rad in f:
                if rad.startswith("# "):
                    return rad[2:].strip()
    except OSError:
        pass
    return standard


def innehall():
    """Kursens innehåll för läsningen i appen: README, guider och övningar i ordning."""
    guider = []
    gmapp = os.path.join(KURS, "guider")
    if os.path.isdir(gmapp):
        # Samma ordning som i guider/README.md, resten i bokstavsordning
        try:
            with open(os.path.join(gmapp, "README.md"), encoding="utf-8") as f:
                ordning = re.findall(r"\(([\w-]+\.md)\)", f.read())
        except OSError:
            ordning = []
        for namn in sorted(os.listdir(gmapp), key=lambda n: (ordning.index(n) if n in ordning else 999, n)):
            if namn.endswith(".md") and namn != "README.md":
                guider.append({"fil": f"guider/{namn}", "titel": rubrik(os.path.join(gmapp, namn), namn[:-3])})
    ovningar = []
    for nr, mapp, namn in KONTROLL.ovningar():
        readme = f"{mapp}/README.md"
        ovningar.append({"nr": nr, "mapp": mapp, "namn": namn,
                         "readme": readme if os.path.isfile(os.path.join(KURS, readme)) else None})
    extra = []
    if os.path.isfile(os.path.join(KURS, "chatt", "README.md")):
        extra.append({"fil": "chatt/README.md", "titel": "Chatten (övningarna i chatt/)"})
    for fil in ("COMMANDS.md",):
        if os.path.isfile(os.path.join(KURS, fil)):
            extra.append({"fil": fil, "titel": rubrik(os.path.join(KURS, fil), fil)})
    return {"readme": "README.md", "guider": guider, "ovningar": ovningar, "extra": extra}


def redan_igang():
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/status", timeout=1) as r:
            return r.status == 200
    except (urllib.error.URLError, OSError):
        return False


def lamna_over_till_docker():
    """På Windows körs Kursappen i Docker. Startas den med Python på datorn (en gammal genväg, gamla dashboard.cmd
    eller en äldre Kursapp som startar om sig själv) lämnar den över till containern och avslutas."""
    skript = os.path.join(KURS, "verktyg", "bakgrund.ps1")
    if not os.path.isfile(skript):
        return False
    print("Kursappen körs nu i Docker. Startar den ...")
    try:
        subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-ExecutionPolicy", "Bypass",
                          "-File", skript, "-Loop" if "--inte-oppna" in sys.argv else "-Oppna"], cwd=KURS, **DOLT)
    except OSError:
        return False
    return True


def main():
    adress = f"http://localhost:{PORT}/"
    if os.name == "nt" and not I_DOCKER and "--testa" not in sys.argv and lamna_over_till_docker():
        return
    if "--testa" in sys.argv:
        # Samma kontroller som Kursappen och autorättningen på GitHub, en gång, i terminalen
        nummer = [a for a in sys.argv[sys.argv.index("--testa") + 1:] if not a.startswith("--")]
        if docker("version", "--format", "{{.Server.Version}}", timeout=20)[0] != 0:
            print("Docker svarar inte. Starta Docker Desktop och försök igen.")
            sys.exit(1)
        fel = bygg_kontrollimage(visa=True)
        if fel:
            print(fel)
            sys.exit(1)
        print("Kontrollerar " + (", ".join(f"övning {n}" for n in nummer) if nummer else "alla övningar") + " ...\n")
        sys.exit(subprocess.call(["docker", "run", "--rm", "-v", f"{KURS}:/kurs", "-v", "/var/run/docker.sock:/var/run/docker.sock",
                                  kontrollimage(), "python", "/kurs/verktyg/kontroll/kontroll.py", *nummer]))
    if "--bygg" in sys.argv:
        fel = bygg_kontrollimage(visa=True)
        if fel:
            print(fel)
        sys.exit(1 if fel else 0)
    if redan_igang():
        # Kursappen är redan igång: öppna bara webbläsaren
        webbrowser.open(adress)
        return
    server = None
    for _ in range(40 if "--vanta" in sys.argv else 1):
        try:
            server = ThreadingHTTPServer(("0.0.0.0" if I_DOCKER else "127.0.0.1", PORT), Webb)
            break
        except OSError:
            time.sleep(0.5)  # den gamla versionen håller fortfarande porten
    if server is None:
        print(f"Port {PORT} används redan av ett annat program.")
        sys.exit(1)
    server.daemon_threads = True
    SERVER["server"] = server
    print("KURSAPPEN (Docker-kursen)")
    print(f"Din dashboard: {adress}")
    print("Låt det här fönstret vara öppet. Stäng det för att avsluta appen.")
    threading.Thread(target=KONTROLL.arbeta, daemon=True).start()
    threading.Thread(target=bevaka, daemon=True).start()
    if not I_DOCKER:
        threading.Thread(target=AUTOPUSH.loop, daemon=True).start()
        threading.Thread(target=autostart, daemon=True).start()
    # Kontrollera de övningar som har ändrats sedan förra gången appen körde (eller aldrig har kontrollerats)
    KONTROLL.kolla([nr for nr, mapp, _ in KONTROLL.ovningar()
                    if KONTROLL.resultat.get(nr, {}).get("signatur") != signatur(mapp) or KONTROLL.resultat.get(nr, {}).get("avbruten")])
    if "--inte-oppna" not in sys.argv and not I_DOCKER:
        webbrowser.open(adress)
    server.serve_forever()
    # serve_forever slutar bara när appen startar om: vänta här tills starta_om har startat den nya versionen,
    # annars avslutas programmet (och containern) innan dess
    while True:
        time.sleep(60)


if __name__ == "__main__":
    main()
