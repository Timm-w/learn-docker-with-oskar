"""Övning 17: Python och nätverk.

Skriv din kod i funktionerna nedan. Ta bort raden  raise NotImplementedError  när du börjar på en funktion.
Prova dina funktioner med:   python prova.py   (i den här mappen)

Läs guiden först: guider/python-natverk.md
"""
import socket


# ---------------------------------------------------------------- Uppgift 1–6: adresser och subnät

def binart(tal):
    """Talet (0–255) som 8 bitar.

    binart(192) -> "11000000"
    binart(5)   -> "00000101"
    """
    raise NotImplementedError


def natmask(prefix):
    """Nätmasken för ett prefix, skriven som fyra tal.

    natmask(24) -> "255.255.255.0"
    natmask(26) -> "255.255.255.192"
    """
    raise NotImplementedError


def natverksadress(cidr):
    """Den första adressen i subnätet.

    natverksadress("192.168.10.77/26") -> "192.168.10.64"
    """
    raise NotImplementedError


def broadcast(cidr):
    """Den sista adressen i subnätet.

    broadcast("192.168.10.77/26") -> "192.168.10.127"
    """
    raise NotImplementedError


def antal_vardar(prefix):
    """Antal användbara adresser i ett subnät med prefixet.

    antal_vardar(26) -> 62
    """
    raise NotImplementedError


def samma_subnat(a, b, prefix):
    """Ligger adresserna a och b i samma subnät?

    samma_subnat("192.168.10.77", "192.168.10.100", 26) -> True
    samma_subnat("192.168.10.77", "192.168.10.130", 26) -> False
    """
    raise NotImplementedError


# ---------------------------------------------------------------- Uppgift 7–9: prata med nätverket

def sla_upp(namn):
    """Fråga DNS efter IPv4-adressen för ett namn.

    sla_upp("localhost") -> "127.0.0.1"
    """
    raise NotImplementedError


def port_oppen(vard, port, timeout=1.0):
    """Försök ansluta med TCP. True om något lyssnar på porten, annars False.

    port_oppen("localhost", 8080) -> True om din nginx från övning 02 kör
    """
    raise NotImplementedError


def http_get(vard, port, sokvag="/"):
    """Skicka en HTTP GET-förfrågan med socket (inte urllib!) och returnera (statuskod, innehåll).

    http_get("localhost", 8080, "/") -> (200, "<!DOCTYPE html>...")
    """
    raise NotImplementedError
