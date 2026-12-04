# Miljön som kontrollerna körs i: Python och Docker-klienten.
# Kursappen bygger den här imagen själv (kursappen-kontroll) och startar en
# container från den för varje kontroll. Kontrollen startar i sin tur egna,
# tillfälliga kopior av elevens containrar via Docker Desktop.
FROM python:3.13-alpine
RUN apk add --no-cache docker-cli docker-cli-compose
WORKDIR /kurs
