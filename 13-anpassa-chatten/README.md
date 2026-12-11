# Övning 13: Anpassa chatten

**Läs först:** [Guide: Volymer och bind mounts](../guider/volymer.md)
**Innan du börjar:** övning 12 ska vara klar. Chatten använder JSON-meddelanden.

Nu gör du chatten till din egen: animationer, vem som är online, flera chattrum, och en chatt som går att
spara och återuppta. Alla ändringar görs i mappen [`chatt`](../chatt/). Efter varje ändring:

```powershell
cd chatt
docker compose up -d --build
```

och **Ctrl+F5** i webbläsaren. Öppna gärna två eller tre flikar (8081, 8082, 8083) samtidigt.

| Del | Vad du gör | Uppgifter |
|---|---|---|
| A | Animationer med CSS | 1–2 |
| B | Vem är här? Anslöt, lämnade, skriver… och vilka som är online | 3–6 |
| C | Öppna en ny chatt: chattrum och länkar | 7–8 |
| D | Spara chatten: ladda ner, och servern sparar i en volym | 9–10 |
| E | Återuppta chatten | 11–12 |

## Nya meddelandetyper

| Från | Till | Meddelande |
|---|---|---|
| klient | server | `{"typ":"hej","namn":"Anna"}`: så här heter jag |
| server | andra i rummet | `{"typ":"anslot","namn":"Anna","rum":"allmant"}` |
| server | andra i rummet | `{"typ":"lamnade","namn":"Anna","rum":"allmant"}` |
| server | alla i rummet | `{"typ":"narvaro","rum":"allmant","namn":["Anna","Bo"]}` |
| klient | server | `{"typ":"skriver"}` |
| server | andra i rummet | `{"typ":"skriver","namn":"Anna"}` |
| klient | server | `{"typ":"rum","rum":"spel","sedan":0}`: byt rum, skicka historik nyare än `sedan` |
| server | alla i rummet | `{"typ":"meddelande","namn":"Anna","text":"hej","rum":"spel","tid":1733312345678}` |

Alla börjar i rummet `allmant`. Rummets namn får bara innehålla `a-z`, `0-9`, `-` och `_`.

---

## Del A: Animationer

### Uppgift 1: Nya meddelanden glider in

Med `@keyframes` beskriver du en animation, och med `animation` använder du den:

```css
#logg > div { animation: glidIn .25s ease-out; }

@keyframes glidIn {
  from { opacity: 0; transform: translateY(8px); }
  to   { opacity: 1; transform: none; }
}
```

Prova att ändra tiden, riktningen eller lägg till `scale`. Fler idéer:

| Idé | Ledtråd |
|---|---|
| Emojis poppar upp | `@keyframes poppa { 0% { transform: scale(0) } 70% { transform: scale(1.3) } 100% { transform: scale(1) } }` på `img` |
| Felmeddelanden skakar | `translateX(-6px)` och `translateX(6px)` om vartannat |
| Egna meddelanden till höger | En klass på raden när `m.namn` är ditt eget namn, och `text-align: right` |
| Mörkt läge | `@media (prefers-color-scheme: dark) { ... }` |

### Uppgift 2: ”Anna skriver…”

När någon skriver ska de andra se *Anna skriver…* med tre prickar som studsar. Den försvinner efter 3 sekunder.

<details>
<summary>Ledtråd: studsande prickar</summary>

```html
<div id="skriver"></div>
```

```css
#skriver span { display: inline-block; animation: studsa 1s infinite; }
#skriver span:nth-child(2) { animation-delay: .15s; }
#skriver span:nth-child(3) { animation-delay: .3s; }
@keyframes studsa { 0%, 60%, 100% { transform: none; } 30% { transform: translateY(-4px); } }
```

```js
let skriverTimer;
function visaSkriver(vem) {
  const ruta = document.getElementById('skriver');
  ruta.textContent = vem + ' skriver';
  for (let i = 0; i < 3; i++) {
    const s = document.createElement('span');
    s.textContent = '.';
    ruta.append(s);
  }
  clearTimeout(skriverTimer);
  skriverTimer = setTimeout(() => ruta.replaceChildren(), 3000);
}
```
</details>

---

## Del B: Vem är här?

### Uppgift 3: Skriver… går via servern

1. Klienten skickar `{"typ":"hej","namn":...}` direkt när anslutningen öppnas (`ws.onopen`) och när namnet ändras.
   Servern sparar namnet på anslutningen: `ws.namn = m.namn`.
2. När man trycker på en tangent i textrutan skickar klienten `{"typ":"skriver"}`, högst var 2:a sekund.
3. Servern skickar `{"typ":"skriver","namn":ws.namn}` till **alla utom** avsändaren.

<details>
<summary>Ledtråd: skicka till alla utom en</summary>

```js
for (const c of wss.clients) {
  if (c !== ws && c.readyState === 1) c.send(JSON.stringify({ typ: 'skriver', namn: ws.namn }));
}
```
</details>

### Uppgift 4: ”Anna har anslutit”

När servern får det **första** `hej` från en anslutning skickar den `{"typ":"anslot","namn":"Anna"}` till de andra.
Klienten visar raden *Anna har anslutit* i grått.

### Uppgift 5: ”Anna lämnade chatten”

I `ws.on('close', ...)` skickar servern `{"typ":"lamnade","namn":...}` till de som är kvar.

### Uppgift 6: Vilka är online?

Varje gång någon ansluter, lämnar eller byter namn skickar servern en lista till alla:
`{"typ":"narvaro","namn":["Anna","Bo"]}`. Klienten visar t.ex. *● 2 online: Anna, Bo* högst upp.

---

## Del C: Öppna en ny chatt

### Uppgift 7: Chattrum

Varje anslutning hör till ett rum: `ws.rum = 'allmant'` när den ansluter. När klienten skickar
`{"typ":"rum","rum":"spel"}` byter servern rum. **Allt** (meddelanden, skriver, anslöt, lämnade, närvaro)
skickas bara till dem i samma rum.

<details>
<summary>Ledtråd: historik per rum</summary>

```js
const historik = {};   // rum -> lista med meddelanden

function tillRummet(rum, data, utom = null) {
  const text = JSON.stringify(data);
  for (const c of wss.clients) {
    if (c.rum === rum && c !== utom && c.readyState === 1) c.send(text);
  }
}
```
När någon byter rum: skicka *lämnade* i det gamla rummet, sätt `ws.rum`, skicka rummets historik till
den som bytte, skicka *anslöt* i det nya rummet, och en ny närvarolista i båda rummen.
</details>

### Uppgift 8: Länk till ett rum

Adressen `http://localhost:8081/#spel` ska öppna rummet *spel* direkt. Då kan man dela en länk till en ny chatt.
Läs rummet med `location.hash.slice(1)`, och lyssna på `window.onhashchange` om någon ändrar adressen.
Lägg också till en ruta och en knapp **Öppna rum**.

---

## Del D: Spara chatten

### Uppgift 9: Ladda ner chatten

En knapp **Ladda ner chatten** sparar det som syns som en textfil, t.ex. `chatt-spel-2026-12-04.txt`.

<details>
<summary>Ledtråd: skapa en fil i webbläsaren</summary>

```js
const fil = new Blob([rader.join('\n')], { type: 'text/plain' });
const a = document.createElement('a');
a.href = URL.createObjectURL(fil);
a.download = 'chatt.txt';
a.click();
```
</details>

### Uppgift 10: Servern sparar historiken i en volym

Historiken försvinner när servern startar om. Spara den i filen `/data/historik.json` (som du sparade emojierna i övning 12),
och läs in den när servern startar.

Använd en **egen** volym för det här, inte `emojis`:

```yaml
services:
  chattserver:
    volumes:
      - emojis:/emojis
      - chattdata:/data

volumes:
  emojis:
  chattdata:
```

**Fundera på:** varför ska `chattdata` *inte* monteras i klienterna, som `emojis`?
(Tips: allt i `emojis` går att hämta med webbläsaren via `/egna/`.)

Kontrollera:

```powershell
docker compose restart chattserver
docker compose exec chattserver cat /data/historik.json
```

---

## Del E: Återuppta chatten

### Uppgift 11: Bara det du missat

Om anslutningen bryts (chattövning 17) och sidan ansluter igen, vill man inte få hela historiken en gång till.

1. Servern ger varje meddelande en tid: `tid: Date.now()`.
2. Klienten kommer ihåg tiden för det senaste meddelandet den har sett: `senast`.
3. När klienten ansluter igen skickar den `{"typ":"rum","rum":rum,"sedan":senast}`.
4. Servern skickar bara meddelanden med `m.tid > sedan`.

Prova: `docker compose stop chattserver`, skriv inget, `docker compose start chattserver`. Inga dubbletter ska synas.

### Uppgift 12: Sidan kommer ihåg dig

Spara namn och rum i webbläsaren med `localStorage`, så att de finns kvar när man laddar om sidan:

```js
localStorage.setItem('namn', namn.value);
namn.value = localStorage.getItem('namn') ?? '';
```

---

✅ **Klar när** Kursappen visar 12/12 för övning 13. Testa själv innan du pushar: `.\testa.cmd 13`

### Bonus

| Bonus | Mål |
|---|---|
| Rumslista | Servern skickar vilka rum som finns och hur många som är i varje |
| Privata meddelanden | `/msg Anna hej` når bara Anna |
| Läst | Visa ✓✓ när alla i rummet har tagit emot ett meddelande |
| Ljud | Spela ett kort ljud när ett meddelande kommer och fliken inte är i fokus (`document.hidden`) |
| Notiser | `Notification.requestPermission()` och en notis när någon nämner ditt namn |

➡️ Nästa: [Övning 14: Prometheus](../14-prometheus/)
