# Övning 09: Docker-nätverk

**Läs först:** [Guide: Docker-nätverk](../guider/docker-natverk.md) och [Guide: IP-adresser och subnät](../guider/ip-adresser-och-subnat.md)

I övning 03 räknade du på subnät. Nu bestämmer du själv vilka subnät Docker ska använda, ger containrar fasta
adresser och använder nätverk för att **skydda** en tjänst: den ska bara kunna nås av de containrar som behöver den.

## Det här bygger du

```
        framsida 10.10.1.0/24                     baksida 10.10.2.0/24
  ┌───────────────────────────────┐        ┌───────────────────────────────┐
  │  klient            webb ──────┼────────┼── webb            api         │
  │  (alpine)    10.10.1.10       │        │              10.10.2.20       │
  └───────────────────────────────┘        └───────────────────────────────┘
       klient når webb ✔              webb når api ✔              klient når INTE api ✘
```

`webb` ligger i **båda** nätverken, som en dörr mellan dem. Så ser många riktiga system ut: webbservern
står mot omvärlden, och databasen eller API:t ligger bakom, i ett nät som inte nås utifrån.

Arbeta i den här mappen. Kontrollera filen med `docker compose config` och starta med `docker compose up -d`.

---

## Uppgift 1 och 2: Två nätverk med egna subnät

Lägg till längst ner i `compose.yaml`:

```yaml
networks:
  framsida:
    ipam:
      config:
        - subnet: 10.10.1.0/24
  baksida:
    ipam:
      config:
        - subnet: 10.10.2.0/24
```

`ipam` betyder *IP Address Management*: hur Docker delar ut adresser.

## Uppgift 3: webb i båda nätverken

```yaml
  webb:
    image: nginx:alpine
    ports:
      - "8090:80"
    networks:
      framsida:
        ipv4_address: 10.10.1.10
      baksida:
```

## Uppgift 4 och 5: api och klient

Gör likadant: `api` bara i `baksida` med adressen `10.10.2.20`, och `klient` bara i `framsida` (utan fast adress).

## Uppgift 6–8: Prova vem som når vem

```powershell
docker compose up -d
docker compose exec klient wget -qO- http://webb/       # fungerar
docker compose exec klient wget -qO- -T 3 http://api/   # fungerar inte: bad address
docker compose exec webb wget -qO- http://api/          # fungerar
```

**Svara i svar.txt, Fråga 1:** Varför når inte `klient` tjänsten `api`?

## Undersök nätverken

```powershell
docker network ls
docker network inspect 09-docker-natverk_framsida
docker compose exec klient ip addr
docker compose exec klient cat /etc/resolv.conf
```

*(Heter nätverket något annat? Kolla namnet med `docker network ls`.)*

**Svara i svar.txt:**
- **Fråga 2:** Hur många användbara adresser finns i ett `/24`-nät?
- **Fråga 3:** Vilken adress har **gatewayen** i nätverket `framsida`? (Se `Gateway` i `docker network inspect`.)
- **Fråga 4:** Vilken adress har DNS-servern som containrarna använder? (Raden `nameserver` i `/etc/resolv.conf`.)

<details>
<summary>Varför har containrarna en egen DNS-server?</summary>

Docker har en inbyggd DNS-server i varje eget nätverk. Den svarar på tjänsternas namn (`webb`, `api`) med rätt IP-adress,
och skickar alla andra frågor (t.ex. `example.com`) vidare till datorns vanliga DNS. Därför kan du skriva
`http://api/` i stället för `http://10.10.2.20/`, och adresserna kan ändras utan att något går sönder.
</details>

## Bonus

- Starta två `klient` till: `docker compose up -d --scale klient=3`. Vilka adresser fick de?
- Vad händer om två nätverk på samma dator har **samma** subnät? Prova att ändra `baksida` till `10.10.1.0/24`.
- Ta bort `ipv4_address` och starta om. Fungerar allt ändå? Varför är namn bättre än fasta adresser?

✅ **Klar när** Kursappen visar 12/12 för övning 09. Testa själv innan du pushar: `.\testa.cmd 09` Stäng ner: `docker compose down`

➡️ Nästa: [Övning 10: Docker Compose](../10-docker-compose/)
