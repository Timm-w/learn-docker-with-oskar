# Övervakning

Ett system som är i drift måste man kunna **se in i**. Lever det? Hur många använder det? Blir det långsammare?
Är minnet på väg att ta slut? Det kallas **övervakning** (*monitoring*) eller **observerbarhet**.

## Tre sorters signaler

| Signal | Är | Exempel | Verktyg i kursen |
|---|---|---|---|
| **Metrics** (mätvärden) | Tal som mäts om och om igen | 42 anslutna, 180 anrop/s, 51 MB minne | Prometheus |
| **Loggar** | Textrader om enskilda händelser | `Ansluten. Antal: 2` | `docker logs` |
| **Spår** (*traces*) | En förfrågans väg genom flera tjänster | nginx → server → databas, 12 ms | (inte i kursen) |

Metrics passar för att se **trender** och för **larm**. Loggar passar för att förstå **vad** som hände när något gick fel.

## Vad ska man mäta?

Två vanliga minnesregler:

**De fyra gyllene signalerna** (från Googles bok om drift):

| Signal | Fråga | I chatten |
|---|---|---|
| **Latens** | Hur lång tid tar det? | Svarstiden för ett meddelande |
| **Trafik** | Hur mycket används det? | Meddelanden per sekund |
| **Fel** | Hur ofta går något fel? | Avvisade meddelanden, 502 från nginx |
| **Mättnad** | Hur nära gränsen är vi? | Minne jämfört med `mem_limit`, CPU |

**RED** för tjänster: **R**ate (anrop per sekund), **E**rrors (fel per sekund), **D**uration (svarstid).

## Pull eller push

Prometheus **hämtar** (*pull*) mätvärden från varje mål med jämna mellanrum. Målen behöver bara visa sina siffror på
en adress, oftast `/metrics`. Prometheus vet alltså själv om ett mål inte svarar: då blir `up` = 0.

```
 Prometheus ──var 5:e s: GET /metrics──► chattserver
            ──var 5:e s: GET /metrics──► exporter ──► nginx
```

## Exporters

Många program kan inte visa sina siffror i Prometheus format. Då kör man en **exporter** bredvid: ett litet program som
hämtar siffrorna och översätter dem. Det finns exporters för nginx, databaser, Linux-datorer, Docker-containrar m.m.

## Medelvärden ljuger: percentiler

Om 99 förfrågningar tar 10 ms och en tar 5 sekunder är **medelvärdet** 60 ms. Det låter bra, men en av hundra användare
väntade 5 sekunder. Därför mäter man **percentiler**:

| | Betyder |
|---|---|
| **p50** (median) | Hälften av förfrågningarna var snabbare än så här |
| **p95** | 95 % var snabbare. De 5 % långsammaste var långsammare |
| **p99** | 99 % var snabbare |

Växer p95 och p99 medan p50 är oförändrad, får **vissa** användare det mycket sämre. Ofta det första tecknet på att något håller på att ta slut.

## Larm

Ett **larm** är en fråga som kontrolleras hela tiden: *är chattservern nere i mer än 30 sekunder?* Larma på **symptom**
som användarna märker (tjänsten är nere, svarstiden är för hög), inte på allt som går att mäta. För många larm gör att
ingen bryr sig om dem.

## Belastningstester

För att veta var gränsen går **innan** användarna hittar den, låtsas man vara många användare samtidigt och ser vad som
händer. Ändra **en sak i taget** (t.ex. antal klienter), mät samma saker varje gång, och skriv ner resultatet.

| Fråga | Mät |
|---|---|
| Klarar den förväntad trafik? | Trafik, latens, fel |
| Var går gränsen? | Öka tills latensen eller felen sticker iväg |
| Vad tar slut först? | Mättnad: minne, CPU, anslutningar |
| Vad händer när den går sönder? | Startar den om? Larmar det? Tappas data? |

➡️ Övningar: [14 – Prometheus](../14-prometheus/), [16 – Övervaka chatten](../16-overvaka-chatten/)
