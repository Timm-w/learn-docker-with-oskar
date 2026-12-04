// Belastningsverktyget: låtsas vara många användare i chatten samtidigt.
// Färdigt, du behöver inte ändra något här. Inställningarna görs med miljövariabler:
//
//   MAL         vart den ansluter               ws://klient1/ws
//   KLIENTER    hur många användare             10
//   PER_MINUT   meddelanden per användare/min   6
//   SEKUNDER    hur länge testet pågår          120
//   EMOJIS      emojis som används i texten     :katt:,:hjarta:,:val:
//
// Exempel:  docker compose run --rm -e KLIENTER=100 belastning
const WebSocket = require('ws');

const MAL = process.env.MAL || 'ws://klient1/ws';
const KLIENTER = Number(process.env.KLIENTER || 10);
const PER_MINUT = Number(process.env.PER_MINUT || 6);
const SEKUNDER = Number(process.env.SEKUNDER || 120);
const EMOJIS = (process.env.EMOJIS || ':katt:,:hjarta:,:val:').split(',').map((e) => e.trim()).filter(Boolean);

let anslutna = 0;
let skickade = 0;
let mottagna = 0;
let fel = 0;
let svarstider = [];
const klienter = [];

function percentil(lista, p) {
  if (!lista.length) return 0;
  const s = [...lista].sort((a, b) => a - b);
  return s[Math.min(s.length - 1, Math.floor((p / 100) * s.length))];
}

function starta(nr) {
  const namn = `test${nr}`;
  const ws = new WebSocket(MAL);
  const vantar = new Map();   // id -> tid då meddelandet skickades
  let timer;
  ws.on('open', () => {
    anslutna++;
    ws.send(JSON.stringify({ typ: 'hej', namn }));
    // sprid ut meddelandena så att alla inte skickar samtidigt
    const intervall = 60000 / PER_MINUT;
    setTimeout(() => {
      timer = setInterval(() => {
        const id = `${nr}-${Date.now()}`;
        const emoji = EMOJIS.length ? ' ' + EMOJIS[Math.floor(Math.random() * EMOJIS.length)] : '';
        vantar.set(id, Date.now());
        ws.send(JSON.stringify({ typ: 'meddelande', namn, text: `Hej från ${namn} [${id}]${emoji}` }));
        skickade++;
      }, intervall);
    }, Math.random() * intervall);
  });
  ws.on('message', (data) => {
    mottagna++;
    const m = data.toString().match(/\[(\d+-\d+)\]/);
    if (m && vantar.has(m[1])) {
      svarstider.push(Date.now() - vantar.get(m[1]));
      vantar.delete(m[1]);
    }
  });
  ws.on('error', () => { fel++; });
  ws.on('close', () => {
    anslutna--;
    clearInterval(timer);
  });
  klienter.push(ws);
}

console.log(`Belastning: ${KLIENTER} klienter mot ${MAL}, ${PER_MINUT} meddelanden per klient och minut, i ${SEKUNDER} s.`);
console.log(`Förväntat: ${(KLIENTER * PER_MINUT / 60).toFixed(1)} meddelanden in per sekund till servern.`);

// anslut 20 klienter per sekund, så att servern inte får alla på en gång
let nr = 0;
const anslut = setInterval(() => {
  for (let i = 0; i < 20 && nr < KLIENTER; i++) starta(++nr);
  if (nr >= KLIENTER) clearInterval(anslut);
}, 1000);

const start = Date.now();
const rapport = setInterval(() => {
  const s = Math.round((Date.now() - start) / 1000);
  console.log(`${String(s).padStart(4)} s  anslutna ${String(anslutna).padStart(4)}  skickade ${String(skickade).padStart(6)}`
    + `  mottagna ${String(mottagna).padStart(8)}  fel ${fel}  svarstid p50 ${percentil(svarstider, 50)} ms  p95 ${percentil(svarstider, 95)} ms`);
  svarstider = [];
}, 5000);

setTimeout(() => {
  clearInterval(rapport);
  console.log('Klart. Stänger anslutningarna.');
  klienter.forEach((ws) => ws.close());
  setTimeout(() => process.exit(0), 1000);
}, SEKUNDER * 1000);
