# Vad är Docker?

## Problemet

*"Det fungerar på min dator!"* Ett program behöver rätt version av språket, rätt bibliotek, rätt inställningar och
rätt operativsystem. På en annan dator saknas något, och programmet startar inte.

**Docker** paketerar programmet **tillsammans med allt det behöver** i en **image**. Imagen kan köras likadant på din dator,
kompisens dator, skolans server och i molnet.

## Image och container

| Begrepp | Är | Liknelse |
|---|---|---|
| **Image** | En färdig, oföränderlig mall: filer, program, inställningar | Ett recept, eller en ritning |
| **Container** | En körande instans av en image, med ett eget skrivbart lager | Kakan du bakade, eller huset du byggde |
| **Registry** | En tjänst där images lagras och hämtas, t.ex. [Docker Hub](https://hub.docker.com) | Ett bibliotek med recept |
| **Dockerfile** | Receptet för att bygga en egen image | |

```
  Docker Hub ──docker pull──► image nginx:alpine ──docker run──► container webb
                                                ──docker run──► container webb2
```

Från **en** image kan du starta **många** containrar. Varje container har sina egna ändringar, som försvinner när containern tas bort.

### Namn och taggar

`nginx:alpine` = imagen **nginx** med **taggen** `alpine`. Taggen är oftast en version eller variant.
Skriver du ingen tagg blir det `latest`. `alpine` betyder att imagen bygger på Alpine Linux, som är mycket liten.

## Container eller virtuell maskin?

```
   Virtuella maskiner                       Containrar
 ┌──────┐ ┌──────┐ ┌──────┐            ┌──────┐ ┌──────┐ ┌──────┐
 │ App  │ │ App  │ │ App  │            │ App  │ │ App  │ │ App  │
 │ OS   │ │ OS   │ │ OS   │            └──────┘ └──────┘ └──────┘
 └──────┘ └──────┘ └──────┘            ┌──────────────────────────┐
 ┌──────────────────────────┐          │ Docker                   │
 │ Hypervisor               │          ├──────────────────────────┤
 ├──────────────────────────┤          │ Operativsystemets kärna  │
 │ Datorn                   │          │ Datorn                   │
 └──────────────────────────┘          └──────────────────────────┘
```

En virtuell maskin har ett helt eget operativsystem. En container delar operativsystemets **kärna** med datorn och
har bara sina egna filer och program. Därför startar en container på under en sekund och tar lite minne.

> På Windows och Mac kör Docker Desktop en liten Linux-maskin i bakgrunden, där containrarna körs.

## Isolering

En container har sitt eget:
- **filsystem**: den ser bara filerna i sin image (och det du monterar in)
- **nätverk**: en egen IP-adress, och portar som inte syns utifrån förrän du publicerar dem
- **processer**: `ps` i containern visar bara containerns program

Men en container är **inte** lika avskild som en virtuell maskin. Kör inte program du inte litar på.

## Livscykel

```
 created ──start──► running ──stop──► exited ──rm──► (borta)
                       │  ▲
                 pause │  │ unpause
                       ▼  │
                     paused
```

En container lever så länge dess **huvudprogram** kör. När programmet avslutas stannar containern.
`hello-world` skriver ut text och avslutas direkt. `nginx` väntar på besökare och kör tills du stoppar den.

## De vanligaste kommandona

| Kommando | Gör |
|---|---|
| `docker run IMAGE` | Skapa och starta en container |
| `docker ps` / `docker ps -a` | Körande / alla containrar |
| `docker images` | Images på datorn |
| `docker stop NAMN` / `docker start NAMN` | Stoppa / starta |
| `docker rm NAMN` | Ta bort en container |
| `docker rmi IMAGE` | Ta bort en image |
| `docker logs NAMN` | Vad containern har skrivit ut |
| `docker exec -it NAMN sh` | Ett skal i en körande container |

Alla kommandon finns i [COMMANDS.md](../COMMANDS.md).

➡️ Övning: [01 – Hej Docker](../01-hej-docker/)
