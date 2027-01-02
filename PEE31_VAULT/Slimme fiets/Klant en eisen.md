---
title: Klant en eisen
tags:
  - pee30
  - eisen
---

# Klant en eisen

## Vragenlijst
| Vraag | Antwoord |
|---|---|
| VO2Max meten of berekenen? | Berekenen |
| Voeding van de fiets? | Hoeft geen e-bike te zijn, eigen keuze |
| Remkracht meten of afremmen met accelerometer? | Geen voorkeur |
| Cloud of lokaal? | Coach via cloud, servicemonteur lokaal |
| Extra sensoren? | Alle 3 top |
| Afgelegde afstand bijhouden? | Ja |
| Tijd bijhouden? | Ja |

Extra commentaar: display moet leesbaar en niet te vol zijn; luchtvochtigheid en lichaamstemperatuur mogen naar de cloud; type fiets maakt niet uit zolang het prototype goed te laten zien is.

## Eisen (Moet, tenzij anders vermeld)
| ID | Omschrijving | Status op bord |
|---|---|---|
| E1 | Omgevingstemperatuur meten | Bevestigd |
| E2 | Cadans meten | Bevestigd |
| E3 | Minimaal 2 extra grootheden meten | Ingevuld |
| E4 | Waarden aan de fietser tonen | Bevestigd |
| E5 | Waarden opslaan om later terug te kijken | Gat |
| E6 | Data naar de cloud versturen voor opslag | Bevestigd |
| E7 | Cloudverbinding via WiFi | Bevestigd |
| E8 | Cloudverbinding via BLE en smartphone (reserve zonder WiFi) | Bevestigd |
| E9 | Voorlicht automatisch op lichtsterkte | Bevestigd |
| E10 | Achterlicht knippert bij hard remmen | Bevestigd |
| E11 | Melden of gem. snelheid hoger/lager is dan eerdere gemiddelden | Deels |
| E12 | Monteur kan sensoren kalibreren | Bevestigd |
| E13 | Coach krijgt inzicht in prestaties | Deels |
| N1 | Afgelegde afstand bijhouden | Nieuw |
| N2 | Tijd bijhouden | Nieuw |
| N3 | VO2Max berekenen uit snelheid en hartslag | Nieuw |
| N4 | Hartslag, snelheid, luchtvochtigheid en de stand van de rem meten | Nieuw |
| N5 | Weerdata berekenen uit temperatuur en vochtigheid | Nieuw |
| N6 | Lokaal bufferen zonder internet | Nieuw |
| N7 | Automatisch kiezen tussen WiFi en BLE | Nieuw |
| N8 | Coachdata via de cloud, kalibratie lokaal | Nieuw |
| N9 | Waarschuwingen op het display | Nieuw |
| N10 | Luchtvochtigheid mag naar de cloud | Nieuw |
| N11 | (Niet-functioneel) Display leesbaar, niet te vol | Nieuw |
| N12 | (Randvoorwaarde) Geen e-bike nodig, voeding eigen keuze | Nieuw |

E1 t/m E3 komen uit de cursushandleiding.

## Keuzes
- K1 extra grootheden: snelheid, lichtsterkte, hartslag, luchtvochtigheid, rem, VO2Max (berekend)
- K2 hardware-architectuur: **open**
- K3 lokale weergave: display
- K4 hard remmen: aparte remsensor (microswitch); schakelaar aan = hard remmen, de afstand tot de rem is de drempel
- K5 verbindingen: WiFi naar de cloud, of zonder WiFi BLE via de telefoon naar de cloud; automatisch gekozen
