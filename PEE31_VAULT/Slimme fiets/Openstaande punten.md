---
title: Openstaande punten
tags:
  - pee30
  - todo
---

# Openstaande punten

> [!note] Nummering
> Oudere bestanden uit de chat (Excel, Word) kunnen andere V-nummers gebruiken. De nummering van het Miro-bord hieronder geldt.

Zie ook [[Beslissingen en voortgang]]: de rem blijft digitaal en kalibratie gaat via USB.

## Open vragen (bord)
- V2: "eerdere gemiddelden": laatste rit, periode of rollend?
- V3: hoe lang data bewaren?
- V5: coach live of achteraf, 1 of meerdere fietsers?
- V8: data per fietser scheiden (accounts, privacy)?
- V9: eisen aan kosten of batterijduur?

Beantwoord: V1 (hard remmen = schakelaar aan; de afstand tussen rem en schakelaar is de drempel), V4 (display op de fiets), V6 (lokaal bufferen), V7 (kalibratie via kabel/USB).

## Inconsistenties (tabel op het bord)
1. Kalibratie: besloten, alleen via USB-C. Teksten op Miro zijn aangepast (2 januari 2027); het diagram van DFD 2.0 heeft geen blok 2.4 meer
2. Coach: opgelost, de coach krijgt de data via zijn cloud (WiFi, of BLE via de telefoon), zoals de vragenlijst vraagt (2 januari 2027)
3. Afstand en tijd: toegevoegd aan DFD 3.0 (2 januari 2027)
4. Lichaamstemperatuur genoemd door klant, geen sensor in de flows
5. Geen flow om historie terug te zien
6. Onduidelijk welke 3 extra sensoren de klant bedoelt

## Na controle van de diagrammen (2 januari 2027)
- [x] Coach in ACD: lijn naar de fietscomputer is nu BLE (2 januari 2027)
- [x] Afstand en tijd in DFD 3.0: processen 3.1.5 en 3.1.6 (2 januari 2027)
- [x] Bandendruk uit PSPEC 5.2 gehaald (2 januari 2027)
- [ ] Oude ritten terugzien (E5): voor Thije
- [x] AID: lijnen blijven zoals ze zijn (2 januari 2027)
- [x] Losse pijlen in DFD 0, 2.0, 3.0, 4.0 en 5.0: prima volgens Jamie (2 januari 2027)
- [x] Flownaam "Remkracht" hernoemd naar "Rem"
- [x] Eisentabel: E5 verwijst nu naar V3, E11 naar V2, N6 naar V6 (2 januari 2027)

## Controle DD's en PSPEC's op Miro (2 januari 2027)
- [x] DD 4.0/5.0 aangevuld op het bord (2 januari 2027)
- [x] DD 2.0: rijtijd en afstand toegevoegd, vervallen kalibratieregels en PSPEC 2.4 verwijderd (2 januari 2027)
- [x] Coachdata via BLE en historische gemiddelden (E11, D5) staan in DD en PSPEC; ontvangstbevestiging alleen als tekst bij de PSPEC's 2.0, geen aparte flow (nagekeken 2 januari 2027)
- [x] Remnaam gelijk: "Rem waarde" (in) en "Rem data" (uit) in DD en PSPEC 3.0, niveau 1 en 4.0 (2 januari 2027)
- [ ] Ontbrekende waarden: hartslaggrens (5.2), decimalen (5.1), VO2Max-formule (3.1.4)
- [x] Op het bord nagekeken: DD 2.0, DD 3.0 en DD 4.0/5.0 zijn bijgewerkt (2 januari 2027)
- [x] Eisentabel "Eisen" bijgewerkt: coach via BLE (E13, V5, N8), N1/N2 naar 3.1.6/3.1.5, E12 bevestigd, "remkracht" vervangen door rem (E3, N4, K1) (2 januari 2027)
- [x] Oude tweede eisentabel van het bord verwijderd, kopie in [[Oude eisentabel (backup)]] (2 januari 2027)
- [x] Klant noemde "coach via cloud" in de vragenlijst: het ontwerp doet dat nu (2 januari 2027)
- [x] Verbindingssignaal als invoer in DFD 2.0 en DFD 0 gezet (2 januari 2027)
- [x] DFD 0 en 2.0 aangepast: pijlpunten bij meetdata, BLE-pijl, gestippeld Verbindingssignaal, kalibratiepijl (nagekeken 2 januari 2027)
- [x] DFD 0, 3.0, 4.0 en 5.0: namen Lamp en Rem, historische gemiddelden naar 5.2, tekst kalibratiepijl (nagekeken 2 januari 2027)

## Controle na verbeteringen op Miro (2 januari 2027)
- [x] Namen kalibratie gelijk ("Kalibratiewaardes / Kalibratie-uitvoer") in DCD, ACD, AID en DFD 0 (screenshots nagekeken 2 januari 2027)
- [ ] Temperatuur, luchtvochtigheid en weerdata gaan niet naar 5.0 (Sensor data komt alleen uit 3.1), terwijl E4 tonen vraagt. Voor nu zo gelaten; Jamie vraagt Jort of hij dit op het scherm wil
- [x] Deelschema 3.1: invoer "Scherm waarde", uitvoer "Sensor data" en "Data" (screenshot nagekeken 2 januari 2027)
- [x] DD 2.0: Data, Meetpakket en Gebufferde meetdata toegevoegd op Miro (2 januari 2027)
- [x] DD 3.0: Scherm waarde, Sensor data en Data toegevoegd op Miro (2 januari 2027)
- [x] DD 4.0/5.0: alleen Historische gemiddelden stond erin; 9 regels toegevoegd op Miro (2 januari 2027)
- [x] ACD: eigen elektromagnetische lijn voor licht staat erin (screenshot nagekeken 2 januari 2027)
- [x] AID: typfout "harslag data" opgelost (gemeld door Jamie, 2 januari 2027)
- [x] DFD 5.0, 5.2: dubbele pijl verwijderd, Historische gemiddelden komt alleen uit D5 (screenshot nagekeken 2 januari 2027)

## Code naast diagrammen gelegd (2 januari 2027, commit d3a20c8)
> [!note] Op 2 januari 2027 in PSPEC's en DD's verwerkt

Diagram of tekst week af van de code:
- [x] PSPEC 1.5: servicemenu, gefilterde en gekalibreerde waardes
- [x] DD 1.0 Kalibratiewaardes: alle 16
- [x] PSPEC 1.2: hartslag op 100 Hz
- [x] SpO2 in DD 3.0 en PSPEC 3.1.3
- [x] Pijl "SpO2 data" staat in deelschema 3.1 (nagekeken 2 januari 2027)
- [x] PSPEC 3.0: alleen vochtigheid begrensd
- [x] PSPEC 3.1.6 volgt nu de code: afstand uit wielpulsen via 1.1 (nagekeken 2 januari 2027)
- [x] Hartslagbereik: standaard 40-200
- [x] PSPEC 4.1: drempels 40 en 80 lux
- [x] Ontvangstbevestiging: wifi via MQTT qos 1, BLE niet

Nog niet gebouwd: lampaansturing (4.0), display (5.0), VO2Max (3.1.4), dauwpunt (3.6), historische gemiddelden ontvangen (2.3)

## Extra opgemerkt door Claude (niet op het bord)
- [x] Service-opdracht in de DCD gezet (Servicemonteur naar proces 0, door Jamie; nagekeken op Miro 2 januari 2027)
- [x] Control flows toegevoegd op Miro: Servicestand aan/uit naar 1.5 en Communicatie aan/uit naar 2.3 (2 januari 2027)
- [x] Stores op Miro: D4 Ritgegevens (3.1.5, 3.1.6) en D5 Historische gemiddelden (DFD 0, 2.0 en 5.0) (2 januari 2027)
- [x] D4 en D5 in de PSPEC's en DD's op Miro gezet (2 januari 2027)
- [x] DFD 2.0: uitgaande pijlen gelijk aan DFD 0 (screenshot nagekeken, twee dubbele pijlen van Claude verwijderd, 2 januari 2027)
- [x] Control flows Service-opdracht, Servicestand aan/uit en Communicatie aan/uit in DD's en PSPEC 1.5 en 2.3 op Miro (2 januari 2027)
- [x] PSPEC's en DD's gelijkgetrokken met de code: PSPEC 1.2, 1.5, 3.x (begrenzen, SpO2), 4.1 (drempels 40/80), ontvangstbevestiging, DD kalibratiewaardes (16), hartslagbereik, SpO2 (2 januari 2027; team nog inlichten)
- [x] Niet bufferen in de servicestand, zoals de code: Communicatie aan/uit naar 2.1 en 2.3, PSPEC 2.1 en DD 2.0 aangepast; STD gebruikt dezelfde namen als DFD 0 (nagekeken op Miro 2 januari 2027; de ontbrekende stuurlijn naar 2.3 teruggezet)
- [x] Screenshots nagekeken (2 januari 2027): pijlen bij 3.1.6 en 3.1.5, Service-opdracht naar 6.0 in DFD 0, één stuurlijn bij 2.1 en 2.3
- [x] Waarheidstabel 2.2 staat op Miro (screenshot nagekeken 2 januari 2027)
- [x] CSPEC 6.0 (STD) is definitief; "(voorstel)" van het Miro-frame gehaald (2 januari 2027)
- **DCD:** de lijn tussen Telefoon en Cloud verbindt twee terminators; controleren of de docent dat goed vindt.
> [!warning] Controleren met het team
> - **Bandendruk:** vervallen (2 januari 2027). De opdracht (zie [[Cursus PEE3]]) noemt wel een waarschuwing bij lage bandendruk.
