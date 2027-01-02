---
title: Servicemenu en testen
tags:
  - PEE30
  - slimme-fiets
  - testen
datum: 2027-01-01
branch: main
---

# Slimme fiets: servicemenu en testen

Repository: https://github.com/NotSoHandsome/PEE30_Group_B4

> [!danger] Eerst doen: wifi-wachtwoord wijzigen
> De geschiedenis van `main` is herschreven en bevat het wachtwoord niet meer. Via pull request #1 zijn de oude commits nog wel op te halen.
> - [ ] Wifi-wachtwoord wijzigen
> - [ ] ThingsBoard-token vervangen
> - [x] `lib/Wifi_secrets.py` uit git gehaald en in `.gitignore` gezet
- [ ] Het echte bestand rechtstreeks op de ESP32 zetten (`lib/Wifi_secrets.py`, voorbeeld: `lib/Wifi_secrets.example.py`)
- [x] Pull request #1 gemerged en branch verwijderd: alleen `main` is over
- [x] Geschiedenis van `main` opgeschoond met `git filter-repo`
- [x] Jamie: repo opnieuw gecloned (2 januari 2027)
- [ ] Jamie: controleren dat de oude map ook uit de prullenbak van OneDrive weg is
- [ ] Thije en de anderen: repo opnieuw clonen, niet pullen of pushen vanuit de oude map

## Wat er veranderd is
- `lib/instelling.py` is de enige opslag van instellingen (16 waardes, `/instellingen.json`).
- `lib/kalibratie.py` bevat het servicemenu via USB. Openen met Enter of `hulp`, sluiten met `start`.
- In het menu staan meetregels en verzenden stil. Na 5 minuten zonder invoer sluit het vanzelf.
- `GET`, `SET`, `RESET`, `MEET` en `LIVE` zijn vervallen.
- Oude waardes uit `/kalibratie.json` worden vanzelf overgenomen.

## Opdrachten
| Opdracht | Doel |
|---|---|
| `hulp` | menu tonen |
| `status` | sensoren en verbinding |
| `meet` | alle meetwaardes één keer |
| `lijst` | alle instellingen (* = aangepast) |
| `test wiel / trapas / rem / licht / klimaat / hart` | elke seconde meten, `stop` om te stoppen |
| `kal_start`, `kal_stop METERS` | wielomtrek bepalen |
| `ijk temp/vocht/druk/licht WAARDE` | ijken met referentiemeter |
| `zet NAAM WAARDE` | instellen en opslaan |
| `herstel NAAM` of `herstel alles` | terug naar standaard |
| `start` | menu sluiten |

## Getest op het bord (nieuw menu)
- [x] `hulp`, `stop`, `start`
- [x] `status` (sensoren, wifi, ThingsBoard OK)
- [x] `meet`
- [x] `test rem`
- [x] `test licht`
- [x] `test hart`

## Nog open
- [ ] `test wiel`
- [ ] `test trapas`
- [ ] `kal_start` / `kal_stop` (na de wieltest)
- [ ] `test klimaat`
- [ ] `lijst`, `zet`, `herstel`, `ijk`

## Daarna
- [ ] `docs/PROJECT_INFO.md` bijwerken (noemt fouten die al opgelost zijn)
- [ ] Uploadcommando's in `Main.py` aanvullen met `lib/bme280_float.py` en `lib/max30102/circular_buffer.py`
- [x] Hulpscripts `pas_main_aan.py` en `pas_servicemenu_toe.py`: niet in de pull request en niet gevonden in de lokale map
