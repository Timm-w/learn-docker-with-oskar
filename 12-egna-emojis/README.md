# Övning 12: Egna emojis i chatten

**Läs först:** [Guide: Volymer och bind mounts](../guider/volymer.md) och [Guide: Dockerfile](../guider/dockerfile.md)
**Innan du börjar:** chattövningarna 16–19 i [övning 11](../11-chatten/) ska vara klara.

Du bygger ut chatten så att man kan använda **egna emojis**: först emojis som du ritar själv och bygger in
i klient-imagen, sedan emojis som någon **ritar i chatten** och som skickas via servern till alla andra.
Till sist ser du till att emojierna överlever en omstart, med en **volym** som servern och nginx delar.

Alla ändringar görs i mappen [`chatt`](../chatt/). Efter varje ändring:

```powershell
cd chatt
docker compose up -d --build
```

och **Ctrl+F5** i webbläsaren.

| Del | Vad du gör | Docker-begrepp | Uppgifter |
|---|---|---|---|
| A | Egna emojis som filer i klient-imagen | `COPY` av en mapp, bygga om | 1–2 |
| B | Byt till JSON-meddelanden | (programmering) | 3 |
| C | Rita en emoji och skicka den till alla | (programmering) | 4–5 |
| D | Servern kontrollerar emojierna | Säkerhet | 6–7, 10 |
| E | Emojierna överlever en omstart | **Volymer**, en volym som delas av två tjänster | 8–9 |

```
                       ┌────────────── chatt-nat ──────────────┐
 Webbläsare ─► klient1 (nginx) ── /ws ──► chattserver (Node)   │
             │  /emojis/  ← inbyggda (COPY i Dockerfile)       │
             │  /egna/    ← ritade  ◄─┐                        │
             │                        │ volymen "emojis"       │
             │                  chattserver skriver /emojis/   │
                       └───────────────────────────────────────┘
```

---

## Del A: Egna emojis som filer

### Uppgift 1: Rita minst tre emojis

1. Skapa mappen `chatt/klient/emojis`.
2. Lägg dit minst **tre** bilder: `.svg` eller `.png`, gärna 32 × 32 pixlar. Rita i valfritt program, eller skriv
   en SVG för hand:
   ```xml
   <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
     <circle cx="16" cy="16" r="14" fill="gold"/>
     <circle cx="11" cy="13" r="2"/><circle cx="21" cy="13" r="2"/>
     <path d="M10 20q6 6 12 0" stroke="black" fill="none" stroke-width="2"/>
   </svg>
   ```
3. Skapa `chatt/klient/emojis/emojis.json` som listar dem. **Koden** står mellan kolon och får bara innehålla
   små bokstäver a–z, siffror och `_` (2–20 tecken):
   ```json
   [
     { "kod": ":glad:", "fil": "glad.svg" },
     { "kod": ":katt:", "fil": "katt.svg" },
     { "kod": ":pizza:", "fil": "pizza.svg" }
   ]
   ```

### Uppgift 2: Bygg in dem i imagen

Lägg till en rad i `chatt/klient/Dockerfile` som kopierar hela mappen `emojis/` till `/usr/share/nginx/html/emojis/`.
Bygg om och kontrollera:

```powershell
curl.exe http://localhost:8081/emojis/emojis.json
```

Visa dem i chatten: när sidan laddas hämtar den listan, och när ett meddelande innehåller `:katt:` visas bilden i stället.

<details>
<summary>Ledtråd: hämta listan och visa bilder i meddelanden</summary>

```js
const emojis = {};   // kod -> bildadress, t.ex. ":katt:" -> "/emojis/katt.svg"

fetch('/emojis/emojis.json')
  .then((svar) => svar.json())
  .then((lista) => { for (const e of lista) emojis[e.kod] = '/emojis/' + e.fil; });

// Bygger en rad av text och bilder. Använd ALDRIG innerHTML med text från andra (se uppgift 10).
function visaText(element, text) {
  for (const del of text.split(/(:[a-z0-9_]{2,20}:)/)) {
    if (emojis[del]) {
      const img = document.createElement('img');
      img.src = emojis[del];
      img.alt = del;
      img.style.height = '1.4em';
      element.append(img);
    } else {
      element.append(document.createTextNode(del));
    }
  }
}
```
`split` med parenteser i mönstret behåller koderna i listan, så `"hej :katt: !"` blir `["hej ", ":katt:", " !"]`.
</details>

**Extra:** gör en rad med knappar under textrutan, en per emoji. Ett klick lägger till koden i textrutan.

---

## Del B: Meddelanden som JSON

Hittills skickar chatten ren text, t.ex. `Anna: hej`. När vi även ska skicka emojis behöver servern och klienterna
kunna se **vad** ett meddelande är. Därför byter vi till JSON, med ett fält `typ`:

| Från | Till | Exempel |
|---|---|---|
| klient | server | `{"typ":"meddelande","namn":"Anna","text":"hej :katt:"}` |
| server | alla | `{"typ":"meddelande","namn":"Anna","text":"hej :katt:","tid":1733312345678}` |
| klient | server | `{"typ":"emoji","kod":":sol:","bild":"data:image/png;base64,iVBOR..."}` |
| server | alla | `{"typ":"emoji","kod":":sol:","url":"/egna/sol.png"}` (eller med `bild` i stället för `url` före del E) |
| server | avsändaren | `{"typ":"fel","text":"Emojin avvisades: ..."}` |

### Uppgift 3: Skicka och ta emot JSON

**Klienten** skickar ett objekt i stället för en textrad:

```js
ws.send(JSON.stringify({ typ: 'meddelande', namn: namn.value || 'anonym', text: text.value }));
```

**Servern** läser objektet, lägger till tiden och skickar det vidare:

```js
ws.on('message', (data) => {
  let m;
  try {
    m = JSON.parse(data.toString());
  } catch {
    return;                       // inte JSON: strunta i det
  }
  if (m.typ === 'meddelande') {
    const ut = JSON.stringify({ typ: 'meddelande', namn: String(m.namn), text: String(m.text), tid: Date.now() });
    // ... spara i historiken och skicka ut till alla, som förut
  }
});
```

**Klienten** tolkar det den får: `const m = JSON.parse(e.data);` och visar `m.namn`, `m.text` och klockslaget från `m.tid`.

**Fungerar historiken (chattövning 19) fortfarande?** Den sparar nu JSON-texten, och det är precis rätt.

---

## Del C: Rita en emoji i chatten

### Uppgift 4: Rita och skicka

Lägg till en liten ritruta i `index.html`: en `<canvas>` på 16 × 16 pixlar som visas förstorad, en färgväljare,
en textruta för koden och en knapp.

<details>
<summary>Ledtråd: ritrutan</summary>

```html
<canvas id="rita" width="16" height="16" style="width:160px;height:160px;image-rendering:pixelated;border:1px solid #888"></canvas>
<input type="color" id="farg" value="#e63946">
<input id="kod" placeholder=":min_emoji:">
<button id="sparaEmoji">Skicka emojin</button>
```

```js
const canvas = document.getElementById('rita');
const ctx = canvas.getContext('2d');
let ritar = false;
function pixel(e) {
  const r = canvas.getBoundingClientRect();
  const x = Math.floor((e.clientX - r.left) / r.width * 16);
  const y = Math.floor((e.clientY - r.top) / r.height * 16);
  ctx.fillStyle = document.getElementById('farg').value;
  ctx.fillRect(x, y, 1, 1);
}
canvas.onpointerdown = (e) => { ritar = true; pixel(e); };
canvas.onpointermove = (e) => { if (ritar) pixel(e); };
window.onpointerup = () => { ritar = false; };

document.getElementById('sparaEmoji').onclick = () => {
  const kod = document.getElementById('kod').value.trim();
  ws.send(JSON.stringify({ typ: 'emoji', kod, bild: canvas.toDataURL('image/png') }));
};
```
`toDataURL` gör om bilden till text (`data:image/png;base64,...`), så att den kan skickas i ett WebSocket-meddelande.
</details>

**Servern** skickar vidare emojin till alla. **Klienterna** lägger in den i `emojis`:

```js
if (m.typ === 'emoji') {
  emojis[m.kod] = m.url ?? m.bild;   // en data-URL fungerar som bildadress
}
```

Prova: rita i flik 1 (port 8081), skicka, och använd koden i ett meddelande från flik 2 (port 8082).

### Uppgift 5: Nya klienter ska få emojierna

Öppna en tredje flik. Den känner inte till emojin. Låt servern **komma ihåg** alla emojis (t.ex. i ett objekt
`const emojis = {}`) och skicka dem till varje ny klient direkt när den ansluter, före historiken.

---

## Del D: Servern bestämmer

Servern får aldrig lita på det klienterna skickar. Vem som helst kan skicka vad som helst till `/ws`, även utan webbsidan.

### Uppgift 6: Bara giltiga koder

Servern ska bara ta emot koder som matchar `/^:[a-z0-9_]{2,20}:$/` och bilder som börjar med `data:image/png;base64,`.
Annars ska **bara avsändaren** få `{"typ":"fel","text":"..."}`, och inget skickas till de andra.

### Uppgift 7: Inte för stora

En bild får vara högst **20 000 tecken** (`m.bild.length`). Större bilder avvisas på samma sätt.
Varför är det viktigt? Tänk på att servern skickar varje emoji till **alla** klienter, och har en minnesgräns på 64 MB (chattövning 16).

### Uppgift 10: Varför inte innerHTML?

Prova att skicka meddelandet `<b>fet</b><img src=x onerror="alert('hej')">`. Händer något konstigt?

**Svara i [svar.txt](svar.txt), Fråga 1:** Varför bygger vi raderna med `textContent`/`createTextNode` och
`createElement('img')` i stället för att skriva `rad.innerHTML = m.text`?

---

## Del E: Emojierna överlever en omstart

Kör `docker compose restart chattserver` och ladda om sidan. De ritade emojierna är borta, eftersom de bara
fanns i serverns minne. Nu ska de sparas i en **volym**.

### Uppgift 8: Servern sparar i en volym

1. Lägg till en namngiven volym längst ner i `chatt/compose.yaml`, och montera den i `chattserver`:
   ```yaml
   services:
     chattserver:
       # ... som förut
       volumes:
         - emojis:/emojis

   volumes:
     emojis:
   ```
2. När servern får en giltig emoji sparar den **bilden som en fil** och **listan** som JSON i mappen `/emojis`.
   När servern startar läser den in listan igen.

<details>
<summary>Ledtråd: spara och läsa filer i Node</summary>

```js
const fs = require('fs');

// vid start
let emojis = {};
try {
  emojis = JSON.parse(fs.readFileSync('/emojis/emojis.json', 'utf8'));
} catch {
  emojis = {};                    // första gången finns ingen fil
}

// när en giltig emoji kommer in
const namn = m.kod.slice(1, -1);  // ":sol:" -> "sol"
fs.writeFileSync(`/emojis/${namn}.png`, Buffer.from(m.bild.split(',')[1], 'base64'));
emojis[m.kod] = `/egna/${namn}.png`;
fs.writeFileSync('/emojis/emojis.json', JSON.stringify(emojis));
```
Nu skickar servern `{"typ":"emoji","kod":":sol:","url":"/egna/sol.png"}` i stället för hela bilden.
Det är mycket mindre data per klient.
</details>

### Uppgift 9: nginx visar bilderna från samma volym

Adressen `/egna/sol.png` ska fungera på alla klienter. Montera **samma volym** i varje klient, skrivskyddad:

```yaml
  klient1:
    # ... som förut
    volumes:
      - emojis:/usr/share/nginx/html/egna:ro
```

Gör samma sak för `klient2` och `klient3`. Kontrollera:

```powershell
docker compose restart chattserver
curl.exe -I http://localhost:8082/egna/sol.png
docker volume ls
docker compose down          # volymen finns kvar
docker compose up -d
docker compose down -v       # nu tas volymen bort
```

**Fundera på:** två containrar från olika images delar data via en volym. Den ena skriver, den andra läser.
Vad hade hänt om du hade använt en **bind mount** (en mapp på din dator) i stället?

---

✅ **Klar när** Kursappen visar 10/10 för övning 12. Testa själv innan du pushar: `.\testa.cmd 12`

### Bonus

| Bonus | Mål |
|---|---|
| Reaktioner | Klicka på ett meddelande och reagera med en emoji. Skicka `{"typ":"reaktion",...}` |
| Topplista | Servern räknar hur ofta varje emoji används och skickar en topplista varje minut |
| Ta bort | Den som ritade en emoji kan ta bort den (hur vet servern vem som ritade den?) |
| Animerade | Tillåt GIF, men fundera på vilka gränser som behövs |

➡️ Nästa: [Övning 13: Anpassa chatten](../13-anpassa-chatten/)
