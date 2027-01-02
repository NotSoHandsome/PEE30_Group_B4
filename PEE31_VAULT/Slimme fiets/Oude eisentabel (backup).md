---
title: Oude eisentabel (backup)
tags:
  - pee30
---

# Oude eisentabel (backup)

Kopie van de oude tabel "Table" op het Miro-bord, gemaakt op 2 januari 2027 voor het verwijderen. Verouderd: de tabel "Eisen" op het bord geldt.

| ID | Type | Omschrijving | Bron | Toegewezen aan | Status | Notities | Status |
|---|---|---|---|---|---|---|---|
| E1 | Moet | Het systeem moet de omgevingstemperatuur meten. | Cursushandleiding |  | Open |  |  |
| E2 | Moet | Het systeem moet de cadans meten. | Cursushandleiding |  | Open |  |  |
| E3 | Moet | Het systeem moet minimaal 2 aanvullende grootheden meten (zelf te kiezen). | Cursushandleiding |  | Open | Zie K1 voor de keuze |  |
| E4 | Moet | Het systeem moet de gemeten waarden aan de fietser weergeven. | Klantvraag |  | Open | Zie V5 |  |
| E5 | Moet | Het systeem moet de gemeten waarden opslaan zodat de fietser deze later kan terugkijken. | Klantvraag |  | Open | Zie V4 |  |
| E6 | Moet | Het systeem moet de gemeten data naar de cloud versturen voor opslag. | Klantvraag |  | Open |  |  |
| E7 | Moet | De verbinding met de cloud moet mogelijk zijn via WiFi. | Klantvraag |  | Open |  |  |
| E8 | Moet | De verbinding met de cloud moet mogelijk zijn via Bluetooth naar een smartphone (GSM). | Klantvraag |  | Open |  |  |
| E9 | Moet | Het (voor)licht moet automatisch aan- en uitgaan op basis van de gemeten lichtsterkte. | Klantvraag |  | Open | Lichtsterkte-sensor ontbrak nog in DCD |  |
| E10 | Moet | Het achterlicht moet knipperen wanneer de fietser hard remt. | Klantvraag |  | Open | Zie V2 |  |
| E11 | Moet | Het systeem moet de fietser informeren wanneer zijn gem. snelheid hoger/lager ligt dan eerdere gemiddelden. | Klantvraag |  | Open | Zie V3 |  |
| E12 | Moet | Een servicemonteur moet de gemeten waarden (sensoren) kunnen kalibreren. | Klantvraag |  | Open | Zie V8 |  |
| E13 | Moet | Een coach moet inzicht kunnen krijgen in de prestaties van de fietser. | Klantvraag |  | Open | Zie V6 |  |
| F1 | DCD-flow | Sensoren -> Systeem: omgevingsdata, fietsdata, bandendruk, remkracht, vermogen. | DCD |  | Info | Nog te atomiseren per sensor |  |
| F2 | DCD-flow | Systeem <-> Fietser: waarden/waarschuwingen (uit) / hartslagdata (in). | DCD |  | Info |  |  |
| F3 | DCD-flow | Systeem -> Verlichting: licht aan/uit, achterlicht knipperen. | DCD |  | Info |  |  |
| F4 | DCD-flow | Systeem <-> Servicemonteur: sensorwaarden (uit) / kalibratiewaarden (in). | DCD |  | Info |  |  |
| F5 | DCD-flow | Systeem <-> Cloud/Internet: meetdata via wifi of bt+telefoon (uit) / historische gemiddelden (in). | DCD |  | Info |  |  |
| F6 | DCD-flow | Systeem -> Coach: prestatie-inzichten, historische data. | DCD |  | Info | Aanname - rechtstreeks of via cloud? Zie V6 |  |
| K1 | Mag | Keuze extra grootheden (naast temp. + cadans): snelheid, lichtsterkte, hartslag, VO2Max, bandendruk, remkracht, vermogen. | Team |  | Open | Minimaal 2 kiezen (E3) |  |
| K2 | Mag | Hardware-architectuur: welke sensoren, microcontroller(s), indeling in units. | Team |  | Open |  |  |
| K3 | Mag | Hoe data lokaal wordt weergegeven: display op stuur, app op telefoon, of beide. | Team |  | Open | Zie V5 |  |
| K4 | Mag | Hoe 'hard remmen' gedetecteerd wordt (afgeleide van snelheid, of losse remkracht-sensor). | Team |  | Open | Zie V2 |  |
| K5 | Mag | Architectuur van de cloud-verbinding: rechtstreeks WiFi vs. relay via smartphone. | Team |  | Open |  |  |
| V1 | Vraag | Bij welke bandendrukwaarde moet de waarschuwing afgaan? Geldt dit alleen als we bandendruk kiezen? | Open vraag |  | Open |  |  |
| V2 | Vraag | Wat is de drempelwaarde/definitie van 'hard remmen'? | Open vraag |  | Open |  |  |
| V3 | Vraag | 'Eerdere gemiddelden' (E11): over de laatste rit, een periode, of rollend gemiddelde? | Open vraag |  | Open |  |  |
| V4 | Vraag | Hoe lang moet data bewaard blijven (E5)? Alleen laatste rit of hele geschiedenis? | Open vraag |  | Open |  |  |
| V5 | Vraag | Weergave op display op de fiets, in een app, of beide? Real-time of achteraf? | Open vraag |  | Open |  |  |
| V6 | Vraag | Coach: live meekijken tijdens de rit, of achteraf via een dashboard? Voor 1 of meerdere fietsers? | Open vraag |  | Open |  |  |
| V7 | Vraag | Wat moet er gebeuren zonder (tijdelijke) internetverbinding? Lokaal bufferen? | Open vraag |  | Open |  |  |
| V8 | Vraag | Via welke interface kalibreert de monteur? Los apparaat, of menu op het systeem zelf? | Open vraag |  | Open |  |  |
| V9 | Vraag | Moet data van meerdere fietsers gescheiden worden opgeslagen (accounts, privacy)? | Open vraag |  | Open |  |  |
| V10 | Vraag | Zijn er kosten- of stroomverbruik-eisen (batterijduur op de fiets)? | Open vraag |  | Open |  |  |
