# Volymer och bind mounts

## Problemet: containrar glömmer

Allt en container skriver hamnar i containerns eget **skrivbara lager**. När containern tas bort försvinner det.
Startar du en ny container från samma image börjar den från början.

Det är bra (containrar är lätta att byta ut), men data som ska finnas kvar, som en databas, uppladdade bilder eller
chattens historik, måste sparas **utanför** containern.

## Tre sätt att lagra data

| Sätt | Skrivs så här | Datan ligger | Passar till |
|---|---|---|---|
| **Bind mount** | `-v C:\mapp:/i/containern` eller `./mapp:/i/containern` | I en mapp på din dator | Utveckling: ändra filer och se resultatet direkt |
| **Namngiven volym** | `-v data:/i/containern` | Där Docker väljer, hanteras av Docker | Data som programmet sparar: databaser, uppladdningar |
| **tmpfs** | `--tmpfs /tmp` | Bara i minnet | Tillfälliga filer |

Skillnaden i skrivsättet: börjar den första delen med `/`, `.` eller en enhetsbokstav är det en **mapp** (bind mount).
Annars är det **namnet på en volym**.

## Bind mount

```powershell
docker run -d -p 8080:80 -v "${PWD}/html:/usr/share/nginx/html:ro" nginx:alpine
```

- Mappen `html` på din dator och `/usr/share/nginx/html` i containern är **samma filer**.
- Ändrar du en fil syns det direkt i containern.
- `:ro` (read-only) betyder att containern bara får läsa.
- Det som låg i `/usr/share/nginx/html` i imagen **döljs** medan mappen är monterad.

## Namngivna volymer

```powershell
docker volume create chattdata
docker run -d -v chattdata:/data minserver
docker volume ls
docker volume inspect chattdata
docker volume rm chattdata
```

I Compose deklareras volymerna längst ner:

```yaml
services:
  chattserver:
    build: ./server
    volumes:
      - chattdata:/data

volumes:
  chattdata:
```

| Kommando | Volymerna |
|---|---|
| `docker compose down` | Finns kvar |
| `docker compose down -v` | Tas bort |

## Dela en volym mellan containrar

Två containrar kan montera **samma** volym. Den ena kan skriva och den andra läsa:

```yaml
services:
  chattserver:
    volumes:
      - emojis:/emojis                          # servern sparar bilder här
  klient1:
    volumes:
      - emojis:/usr/share/nginx/html/egna:ro    # nginx visar dem på /egna/

volumes:
  emojis:
```

Tänk på **vad** du delar. Allt i volymen som nginx visar kan hämtas av vem som helst med webbläsaren.
Hemlig eller privat data hör hemma i en egen volym som bara servern har.

## COPY, bind mount eller volym?

| | `COPY` i Dockerfile | Bind mount | Namngiven volym |
|---|---|---|---|
| Filerna hamnar | I imagen | I en mapp på datorn | I Dockers lagring |
| Ändring kräver | Nytt bygge | Bara spara filen | Programmet skriver |
| Följer med när imagen delas | Ja | Nej | Nej |
| Används till | Programkod och fasta filer (leverans) | Utveckling | Data som programmet skapar |

➡️ Övningar: [05 – Egen hemsida med volym](../05-egen-hemsida-volym/), [12 – Egna emojis](../12-egna-emojis/), [13 – Anpassa chatten](../13-anpassa-chatten/)
