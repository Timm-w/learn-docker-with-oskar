FROM python:3.13-alpine
WORKDIR /app
COPY server.py .
EXPOSE 7000
# -u: skriv ut direkt, så att docker logs visar utskrifterna
CMD ["python", "-u", "server.py"]
