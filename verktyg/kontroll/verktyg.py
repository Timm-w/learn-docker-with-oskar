"""Hjälpmedel för kontrollerna: köra docker, starta testmiljöer, hämta webbsidor och läsa svar.

Kontrollerna startar alltid EGNA kopior av elevens containrar, med egna namn,
utan publicerade portar och utan elevens nätverksnamn. Elevens egna containrar
rörs aldrig. Allt som skapas märks med etiketten kursappen.kontroll=1 och tas
bort efteråt.
"""
import base64
import json
import os
import re
import shlex
import socket
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import uuid

ETIKETT = "kursappen.kontroll=1"


class InfraFel(Exception):
    """Något utanför elevens kod: Docker är inte igång, nätverket saknas osv."""


class Fel(Exception):
    """Ett fel som beror på elevens filer. Meddelandet visas för eleven."""


# --------------------------------------------------------------------------- docker

def docker(*argument, timeout=180, indata=None):
    """Kör docker och returnerar (kod, utskrift). Utskriften innehåller även stderr."""
    try:
        p = subprocess.run(["docker", *argument], capture_output=True, text=True,
                           timeout=timeout, input=indata, encoding="utf-8", errors="replace")
    except FileNotFoundError as fel:
        raise InfraFel("Hittar inte programmet docker.") from fel
    except subprocess.TimeoutExpired as fel:
        raise Fel(f"docker {' '.join(argument[:3])} tog för lång tid (över {timeout} s).") from fel
    return p.returncode, (p.stdout or "") + (p.stderr or "")


_docker_ok = None


def kraver_docker():
    global _docker_ok
    if _docker_ok is None:
        try:
            kod, _ = docker("version", "--format", "{{.Server.Version}}", timeout=20)
            _docker_ok = kod == 0
        except (InfraFel, Fel):
            _docker_ok = False
    if not _docker_ok:
        raise InfraFel("Docker svarar inte. Är Docker Desktop igång?")


I_CONTAINER = os.path.exists("/.dockerenv")
JAG = socket.gethostname()


def sista_rad(text, antal=3):
    """De sista raderna av ett felmeddelande, eller en kort förklaring om felet är välkänt."""
    kanda = [
        (r"undefined network chatt-nat",
         "Nätverket chatt-nat saknas i chatt/compose.yaml. Gör chattövning 11 i chatt/README.md först."),
        (r"failed to resolve|no such host|TLS handshake timeout|i/o timeout|connection refused.*registry",
         "Docker kunde inte hämta en image från Docker Hub. Är datorn ansluten till internet?"),
        (r"pull access denied|repository does not exist|manifest unknown|not found: manifest",
         "Imagen finns inte på Docker Hub. Har du stavat image-namnet eller taggen rätt?"),
        (r"port is already allocated", "Porten används redan av en annan container eller ett annat program."),
        (r"no space left on device", "Disken är full. Kör docker system prune."),
    ]
    for monster, forklaring in kanda:
        if re.search(monster, text, re.I):
            return forklaring
    rader = [r for r in text.strip().splitlines() if r.strip()]
    return " | ".join(rader[-antal:])[:400]


def stada_gamla():
    """Tar bort rester från kontroller som avbröts (t.ex. när appen stängdes mitt i)."""
    try:
        kraver_docker()
    except InfraFel:
        return
    kod, ut = docker("compose", "ls", "--all", "--format", "json", timeout=30)
    if kod == 0 and ut.strip().startswith("["):
        for p in json.loads(ut):
            if p.get("Name", "").startswith("kontroll-"):
                docker("compose", "-p", p["Name"], "down", "-v", "--remove-orphans", timeout=120)
    _, ut = docker("ps", "-aq", "--filter", "label=" + ETIKETT)
    if ut.split():
        docker("rm", "-f", *ut.split())
    _, ut = docker("network", "ls", "-q", "--filter", "label=" + ETIKETT)
    for n in ut.split():
        if I_CONTAINER:
            docker("network", "disconnect", "-f", n, JAG)
        docker("network", "rm", n)


# --------------------------------------------------------------------------- http

class _IngenOmdirigering(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_oppnare = urllib.request.build_opener(_IngenOmdirigering)


class Svar:
    def __init__(self, status, huvud, text):
        self.status = status
        self.huvud = {k.lower(): v for k, v in (huvud or {}).items()}
        self.text = text

    def __repr__(self):
        return f"Svar({self.status})"


def hamta(url, timeout=5, anvandare=None, metod="GET", data=None):
    """Hämtar en adress. Följer inte omdirigeringar. Returnerar Svar (status None om ingen svarade)."""
    fraga = urllib.request.Request(url, method=metod, data=data)
    if anvandare:
        fraga.add_header("Authorization", "Basic " + base64.b64encode(f"{anvandare[0]}:{anvandare[1]}".encode()).decode())
    if data is not None:
        fraga.add_header("Content-Type", "application/json")
    try:
        with _oppnare.open(fraga, timeout=timeout) as r:
            return Svar(r.status, dict(r.headers), r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        try:
            text = e.read().decode("utf-8", "replace")
        except OSError:
            text = ""
        return Svar(e.code, dict(e.headers or {}), text)
    except (urllib.error.URLError, OSError, ValueError) as e:
        return Svar(None, {}, str(getattr(e, "reason", e)))


def vanta(funktion, sekunder=30, paus=1.0):
    """Anropar funktionen tills den returnerar något sant, eller tiden går ut. Returnerar sista värdet."""
    slut = time.time() + sekunder
    while True:
        varde = funktion()
        if varde or time.time() > slut:
            return varde
        time.sleep(paus)


def json_eller_none(text):
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None


# --------------------------------------------------------------------------- testmiljöer

class Miljo:
    """En eller flera containrar som kontrollen startar. Används med `with`."""

    def __init__(self, nr):
        self.namn = f"kontroll-{nr}-{uuid.uuid4().hex[:6]}"
        self.containrar = []
        self.natverk = []
        self.images = []
        self.projekt = None
        self.compose_fil = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.stang()

    # ---- enskilda containrar
    def nytt_natverk(self):
        namn = f"{self.namn}-nat"
        kod, ut = docker("network", "create", "--label", ETIKETT, namn)
        if kod != 0:
            raise InfraFel("Kunde inte skapa ett nätverk: " + sista_rad(ut))
        self.natverk.append(namn)
        if I_CONTAINER:
            docker("network", "connect", namn, JAG)
        return namn

    def bygg(self, mapp, tagg=None):
        tagg = tagg or f"{self.namn}:test"
        kod, ut = docker("build", "-t", tagg, "--label", ETIKETT, mapp, timeout=600)
        if kod != 0:
            raise Fel("Bygget misslyckades: " + sista_rad(ut, 4))
        self.images.append(tagg)
        return tagg

    def kor(self, image, alias="test", argument=(), filer=()):
        """Startar en container i ett eget nätverk. filer = [(fil_eller_mapp, mål_i_containern)] kopieras in före start."""
        natverk = self.natverk[0] if self.natverk else self.nytt_natverk()
        namn = f"{self.namn}-{alias}"
        kod, ut = docker("create", "--name", namn, "--label", ETIKETT, "--network", natverk,
                         "--network-alias", alias, image, *argument, timeout=600)
        if kod != 0:
            raise Fel(f"Kunde inte skapa containern från {image}: " + sista_rad(ut))
        self.containrar.append(namn)
        for kalla, mal in filer:
            kopiera_in(namn, kalla, mal)
        kod, ut = docker("start", namn)
        if kod != 0:
            raise Fel("Containern startade inte: " + sista_rad(ut))
        return namn

    def adress(self, container, alias):
        """Värdnamnet som kontrollen ska använda för att nå containern."""
        if I_CONTAINER:
            return alias
        _, ut = docker("inspect", "-f", "{{range .NetworkSettings.Networks}}{{.IPAddress}} {{end}}", container)
        ip = ut.split()
        if not ip:
            raise Fel(f"Containern {alias} har ingen IP-adress. Har den stannat?")
        return ip[0]

    def loggar(self, container):
        return docker("logs", container)[1]

    # ---- compose
    def compose(self, *argument, timeout=300):
        return docker("compose", "-p", self.namn, "-f", self.compose_fil, *argument, timeout=timeout)

    def starta_compose(self, config, utan=()):
        """Startar en kopia av elevens compose-projekt.

        Portar, containernamn och fasta nätverks- och volymnamn tas bort så att
        kopian inte krockar med elevens egna containrar. Filer som eleven monterar
        (bind mounts) kopieras in i stället, så att det fungerar även när
        kontrollen själv körs i en container.
        """
        config = json.loads(json.dumps(config))
        for namn in utan:
            # t.ex. chattboten (övning 19): en halvfärdig bot ska inte stoppa kontrollen av chatten
            config.get("services", {}).pop(namn, None)
        for tj in config.get("services", {}).values():
            beror = tj.get("depends_on")
            if isinstance(beror, dict):
                for namn in utan:
                    beror.pop(namn, None)
            elif isinstance(beror, list):
                tj["depends_on"] = [b for b in beror if b not in utan]
        kopior = []
        for tjanst, t in config.get("services", {}).items():
            t.pop("ports", None)
            t.pop("container_name", None)
            t.setdefault("labels", {})
            if isinstance(t["labels"], dict):
                t["labels"]["kursappen.kontroll"] = "1"
            behall = []
            for v in t.get("volumes", []) or []:
                if isinstance(v, dict) and v.get("type") == "bind":
                    kopior.append((tjanst, v["source"], v["target"]))
                else:
                    behall.append(v)
            t["volumes"] = behall
            nat = t.get("networks")
            if isinstance(nat, dict):
                for inst in nat.values():
                    if isinstance(inst, dict):
                        inst.pop("ipv4_address", None)
                        inst.pop("ipv6_address", None)
        for n in (config.get("networks") or {}).values():
            if isinstance(n, dict):
                n.pop("name", None)
                n.pop("external", None)
                n.pop("ipam", None)
        for v in (config.get("volumes") or {}).values():
            if isinstance(v, dict):
                v.pop("name", None)
                v.pop("external", None)
        config.pop("name", None)

        fd, self.compose_fil = tempfile.mkstemp(prefix="kontroll-", suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(config, f)
        self.projekt = self.namn

        kod, ut = self.compose("create", "--build", timeout=900)
        if kod != 0:
            raise Fel("docker compose kunde inte bygga eller skapa tjänsterna: " + sista_rad(ut, 4))
        for tjanst, kalla, mal in kopior:
            if not os.path.exists(kalla):
                raise Fel(f"Tjänsten {tjanst} monterar {kalla}, men filen eller mappen finns inte.")
            for cid in self.tjanst_idn(tjanst):
                kopiera_in(cid, kalla, mal)
        kod, ut = self.compose("start", timeout=300)
        if kod != 0:
            raise Fel("Tjänsterna startade inte: " + sista_rad(ut, 4))
        if I_CONTAINER:
            _, ut = docker("network", "ls", "-q", "--filter", f"label=com.docker.compose.project={self.namn}")
            for n in ut.split():
                docker("network", "connect", n, JAG)
        return config

    def tjanst_idn(self, tjanst):
        _, ut = self.compose("ps", "-a", "-q", tjanst)
        return ut.split()

    def tjanst(self, tjanst):
        """(container-id, värdnamn) för en tjänst."""
        idn = self.tjanst_idn(tjanst)
        if not idn:
            raise Fel(f"Tjänsten {tjanst} finns inte eller startade inte.")
        return idn[0], self.adress(idn[0], tjanst)

    def tjanst_lever(self, tjanst):
        idn = self.tjanst_idn(tjanst)
        if not idn:
            return False
        _, ut = docker("inspect", "-f", "{{.State.Running}}", idn[0])
        return ut.strip() == "true"

    def tjanst_loggar(self, tjanst):
        return self.compose("logs", "--no-color", tjanst)[1]

    def stang(self):
        if self.projekt:
            if I_CONTAINER:
                _, ut = docker("network", "ls", "-q", "--filter", f"label=com.docker.compose.project={self.namn}")
                for n in ut.split():
                    docker("network", "disconnect", "-f", n, JAG)
            self.compose("down", "-v", "--remove-orphans", "--rmi", "local", timeout=180)
            try:
                os.remove(self.compose_fil)
            except OSError:
                pass
        if self.containrar:
            docker("rm", "-f", "-v", *self.containrar)
        for n in self.natverk:
            if I_CONTAINER:
                docker("network", "disconnect", "-f", n, JAG)
            docker("network", "rm", n)
        if self.images:
            docker("rmi", "-f", *self.images)


def kopiera_in(container, kalla, mal):
    if os.path.isdir(kalla):
        kod, ut = docker("cp", kalla.rstrip("/\\") + "/.", f"{container}:{mal}")
    else:
        kod, ut = docker("cp", kalla, f"{container}:{mal}")
    if kod != 0:
        raise Fel(f"Kunde inte kopiera {os.path.basename(kalla)} till {mal}: " + sista_rad(ut))


def compose_config(mapp, fil="compose.yaml"):
    """Elevens compose-fil som Docker tolkar den (med include och fullständiga sökvägar)."""
    sokvag = os.path.join(mapp, fil)
    if not os.path.exists(sokvag):
        raise Fel(f"Filen {fil} saknas.")
    kod, ut = docker("compose", "-f", sokvag, "config", "--format", "json", timeout=60)
    if kod != 0:
        raise Fel("compose-filen är inte giltig: " + sista_rad(ut, 3))
    start = ut.find("{")
    data = json_eller_none(ut[start:]) if start >= 0 else None
    if data is None:
        raise Fel("Kunde inte läsa compose-filen: " + sista_rad(ut))
    return data


def publicerade(tjanst):
    """Publicerade portar som (värdport, containerport)."""
    ut = []
    for p in tjanst.get("ports", []) or []:
        if isinstance(p, dict):
            ut.append((str(p.get("published", "")), int(p.get("target", 0))))
        else:
            delar = str(p).split(":")
            if len(delar) >= 2:
                ut.append((delar[-2], int(delar[-1].split("/")[0])))
    return ut


def hitta_tjanst(config, image_del=None, namn=None):
    for n, t in config.get("services", {}).items():
        if namn and n == namn:
            return n, t
        if image_del and image_del in str(t.get("image", "")):
            return n, t
    return None, None


def miljovariabler(tjanst):
    env = tjanst.get("environment") or {}
    if isinstance(env, list):
        env = dict(e.split("=", 1) if "=" in e else (e, "") for e in env)
    return {k: ("" if v is None else str(v)) for k, v in env.items()}


# --------------------------------------------------------------------------- svar.txt

def las_svar(mapp):
    """Läser svar.txt: rader som 'Fråga 3: mitt svar'. Returnerar {3: 'mitt svar'}."""
    svar = {}
    fil = os.path.join(mapp, "svar.txt")
    if not os.path.exists(fil):
        return svar
    with open(fil, encoding="utf-8-sig", errors="replace") as f:
        for rad in f:
            m = re.match(r"\s*Fråga\s+(\d+)\s*:(.*)$", rad.rstrip("\r\n"), re.IGNORECASE)
            if m:
                svar[int(m.group(1))] = m.group(2).strip()
    return svar


def normalisera(text):
    text = (text or "").replace("`", "").replace("’", "'").strip().strip('"').strip()
    return re.sub(r"\s+", " ", text).lower()


def fingeravtryck(text):
    """Svaren på räknefrågor jämförs som fingeravtryck, så att facit inte står i klartext i repot."""
    import hashlib
    ren = re.sub(r"\s+", "", normalisera(text)).rstrip(".")
    return hashlib.sha256(("docker-med-oskar:" + ren).encode()).hexdigest()[:16]


def ar_ipv4(text):
    delar = text.split(".")
    return len(delar) == 4 and all(d.isdigit() and 0 <= int(d) <= 255 and (d == "0" or not d.startswith("0")) for d in delar)


def ar_cidr(text, maste_vara_natverk=False):
    import ipaddress
    try:
        n = ipaddress.ip_network(text.strip(), strict=maste_vara_natverk)
        return n.version == 4 and "/" in text
    except ValueError:
        return False


def las_fil(*delar):
    sokvag = os.path.join(*delar)
    if not os.path.exists(sokvag):
        return None
    with open(sokvag, encoding="utf-8-sig", errors="replace") as f:
        return f.read()


# --------------------------------------------------------------------------- docker run-kommandon

MED_VARDE = {"-p", "--publish", "-v", "--volume", "--name", "-e", "--env", "--network", "--net", "--mount",
             "-w", "--workdir", "--restart", "-l", "--label", "--env-file", "-u", "--user", "--entrypoint",
             "-h", "--hostname", "--memory", "-m", "--cpus", "--network-alias", "--platform", "--pull", "--health-cmd"}


def tolka_run(kommando):
    """Tolkar ett 'docker run ...'-kommando. Returnerar dict eller None om det inte är ett sådant kommando."""
    kommando = (kommando or "").strip().replace("`\n", " ").replace("\\\n", " ")
    # PowerShell skriver ${PWD} eller $PWD, bash $(pwd): gör om till något neutralt
    kommando = re.sub(r"\$\{PWD\}|\$PWD|\$\(pwd\)|%cd%", "PWD", kommando, flags=re.IGNORECASE)
    try:
        delar = shlex.split(kommando, posix=True)
    except ValueError:
        return None
    if len(delar) < 3 or delar[0] != "docker":
        return None
    i = 1
    if delar[i] == "container":
        i += 1
    if i >= len(delar) or delar[i] != "run":
        return None
    i += 1
    r = {"detach": False, "rm": False, "namn": None, "portar": [], "volymer": [], "image": None, "kommando": [], "andra": []}
    while i < len(delar):
        d = delar[i]
        if not d.startswith("-"):
            r["image"] = d
            r["kommando"] = delar[i + 1:]
            break
        flagga, varde = d, None
        if d.startswith("--") and "=" in d:
            flagga, varde = d.split("=", 1)
        elif not d.startswith("--") and len(d) > 2 and d[:2] in ("-p", "-v", "-e", "-w", "-l", "-u", "-h", "-m"):
            flagga, varde = d[:2], d[2:]
        if flagga in MED_VARDE:
            if varde is None:
                i += 1
                varde = delar[i] if i < len(delar) else ""
            if flagga in ("-p", "--publish"):
                r["portar"].append(varde)
            elif flagga in ("-v", "--volume"):
                r["volymer"].append(varde)
            elif flagga == "--name":
                r["namn"] = varde
            else:
                r["andra"].append((flagga, varde))
        elif flagga in ("--detach", "-d"):
            r["detach"] = True
        elif flagga == "--rm":
            r["rm"] = True
        elif not flagga.startswith("--"):
            # ihopskrivna korta flaggor, t.ex. -dit
            if "d" in flagga[1:]:
                r["detach"] = True
            r["andra"].append((flagga, None))
        else:
            r["andra"].append((flagga, None))
        i += 1
    return r if r["image"] else None


def port_par(text):
    """'8080:80' -> ('8080', 80). '127.0.0.1:8080:80/tcp' -> ('8080', 80)."""
    delar = text.split(":")
    if len(delar) < 2:
        return None
    try:
        return delar[-2], int(delar[-1].split("/")[0])
    except ValueError:
        return None


def ar_nginx(image):
    return bool(image) and re.match(r"^(docker\.io/)?(library/)?nginx(:[\w.-]+)?$", image) is not None


# --------------------------------------------------------------------------- prometheus-text

def tolka_metrics(text):
    """Prometheus textformat -> {'namn{etiketter}': värde}. Kastar Fel om raderna inte följer formatet."""
    varden = {}
    for nr, rad in enumerate(text.splitlines(), 1):
        rad = rad.strip()
        if not rad or rad.startswith("#"):
            continue
        m = re.match(r'^([a-zA-Z_:][a-zA-Z0-9_:]*)(\{[^}]*\})?\s+(\S+)(\s+\d+)?$', rad)
        if not m:
            raise Fel(f"Rad {nr} i /metrics följer inte formatet: {rad[:80]}")
        try:
            varden[m.group(1) + (m.group(2) or "")] = float(m.group(3))
        except ValueError as fel:
            raise Fel(f"Rad {nr} i /metrics har inget tal: {rad[:80]}") from fel
    return varden


def metric(varden, namn, etiketter=None):
    """Värdet för en metric, med eller utan etiketter. Summerar om flera matchar."""
    traffar = []
    for nyckel, v in varden.items():
        bas = nyckel.split("{")[0]
        if bas != namn:
            continue
        if etiketter:
            if not all(f'{k}="{val}"' in nyckel for k, val in etiketter.items()):
                continue
        traffar.append(v)
    return sum(traffar) if traffar else None
