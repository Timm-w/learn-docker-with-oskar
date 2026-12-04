# Docker-nätverk

Läs först [IP-adresser och subnät](ip-adresser-och-subnat.md) och [Portar och protokoll](portar-och-protokoll.md).

## Varje container har ett eget nätverk

En container får en egen IP-adress i ett **virtuellt nätverk** inne i Docker. Det nätverket syns inte utifrån.

```
 Din dator 192.168.1.23
 ┌──────────────────────────────────────────────────────┐
 │  Docker-nätverk 172.18.0.0/16                        │
 │   ┌──────────────┐   ┌──────────────┐                │
 │   │ webb         │   │ api          │                │
 │   │ 172.18.0.2:80│   │ 172.18.0.3:80│                │
 │   └──────▲───────┘   └──────────────┘                │
 │          │ -p 8080:80                                │
 └──────────┼───────────────────────────────────────────┘
       localhost:8080
```

## Publicera en port: -p

`-p 8080:80` betyder: allt som kommer till **port 8080 på din dator** skickas till **port 80 i containern**.

| Skrivsätt | Betyder |
|---|---|
| `-p 8080:80` | Port 8080 på alla datorns adresser. Andra i nätet kan också ansluta |
| `-p 127.0.0.1:8080:80` | Bara från din egen dator |
| `-p 80` | En slumpad port på datorn (se den med `docker ps`) |

Utan `-p` kan containern bara nås inifrån Docker-nätverket. Det är bra för t.ex. en databas, som inte ska nås utifrån.

`EXPOSE 80` i en Dockerfile publicerar **ingenting**. Det är bara dokumentation.

## Nätverkstyper

| Typ | Beskrivning |
|---|---|
| `bridge` (standard) | Nätet som containrar hamnar i om du inte väljer. **Ingen DNS**: containrarna når inte varandra med namn |
| **Eget bridge-nät** | `docker network create mittnat`. Containrarna når varandra **med namn**. Det är det Compose använder |
| `host` | Containern använder datorns nätverk direkt, utan isolering (fungerar fullt ut bara på Linux) |
| `none` | Inget nätverk alls |

```powershell
docker network ls
docker network create labb
docker run -d --name webb --network labb nginx:alpine
docker run --rm --network labb alpine wget -qO- http://webb/
docker network inspect labb
docker network rm labb
```

## Dockers DNS

I egna nätverk har Docker en inbyggd **DNS-server** på adressen `127.0.0.11` (se `/etc/resolv.conf` i en container).
Den svarar på containrarnas och tjänsternas **namn**. Därför kan nginx skriva `proxy_pass http://chattserver:3000;`
utan att veta någon IP-adress. Adresserna kan ändras varje gång en container startar om, men namnen är desamma.

Frågor om andra namn (t.ex. `example.com`) skickar Dockers DNS vidare till datorns vanliga DNS-server.

## Egna subnät och fasta adresser

Docker väljer själv ett ledigt subnät, oftast ur `172.16.0.0/12`. Du kan välja själv:

```powershell
docker network create --subnet 10.10.1.0/24 --gateway 10.10.1.1 framsida
docker run -d --name webb --network framsida --ip 10.10.1.10 nginx:alpine
```

I Compose:

```yaml
services:
  webb:
    image: nginx:alpine
    networks:
      framsida:
        ipv4_address: 10.10.1.10

networks:
  framsida:
    ipam:
      config:
        - subnet: 10.10.1.0/24
```

Använd fasta adresser sparsamt. Namn är nästan alltid bättre. Två nätverk på samma dator får inte ha överlappande subnät.

## Isolering med flera nätverk

En container kan ligga i **flera** nätverk. Då kan den nå båda, men containrar i olika nät når inte varandra.

```
  framsida:  klient ── webb
  baksida:             webb ── databas
```

`klient` når `webb`, `webb` når `databas`, men `klient` når **inte** `databas`. Så skyddar man tjänster som inte ska nås utifrån.

## Felsökning

```powershell
docker network inspect NÄT                      # vilka containrar, vilka adresser
docker exec NAMN cat /etc/resolv.conf           # vilken DNS-server
docker exec NAMN getent hosts api               # vad blir namnet api?
docker exec NAMN wget -qO- -T 3 http://api/     # når jag api?
docker inspect -f "{{range .NetworkSettings.Networks}}{{.IPAddress}} {{end}}" NAMN
```

| Felmeddelande | Betyder |
|---|---|
| `bad address 'api'` / `could not resolve host` | Namnet finns inte i nätet. Fel namn, eller inte samma nät |
| `connection refused` | Containern finns, men inget lyssnar på porten |
| `port is already allocated` | Porten på datorn används redan |
| `Pool overlaps with other one` | Subnätet krockar med ett annat nät |

➡️ Övningar: [02 – nginx-container](../02-nginx-container/), [09 – Docker-nätverk](../09-docker-natverk/)
