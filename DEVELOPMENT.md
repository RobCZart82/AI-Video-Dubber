# AI Video Dubber — fejlesztési napló

Élő dokumentum. A fejlesztés során minden érdemi változtatásnál rögzítsük a dátumot, a célt, a műszaki döntést és indokát, a javításokat, a teszteredményeket, a nyitott kérdéseket és a kapcsolódó PR-t. A tervezett funkciókat ne jelöljük késznek az ellenőrzés előtt.

## Projektcél

Ingyenes, GPL-3.0-or-later licencű, helyben futó, nyílt forrású videószinkronizáló alkalmazás Windows és macOS rendszerekre. Elsődleges felhasználás: idegen nyelvű oktatóvideók és hangszerészeti, hangtechnikai bemutatók magyar szinkronja. Később további nyelvpárok.

## Fejlesztési napló

### 2026-12-08 — 0.1.0-dev alapok
- Elkészült az angol beszédfelismerés (Whisper), fordítás (OPUS-MT), magyar beszédszintézis (Piper Imre), időzített SRT és kétnyelvű MP4-export prototípusa.
- Rövid szintetikus példán a teljes munkafolyamat működött. A fordító a „neck relief” szakkifejezést hibásan értelmezte; ezért bekerült a jóváhagyott mondatok felülírása.
- A videó és az első eredeti hangsáv másolása újrakódolás nélkül ellenőrzött.
- A külső források és modellek egy részét archiváltuk, SHA-256 integritásellenőrzéssel. A pontos továbbterjesztési jogok és az összes futtatási függőség még kiadás előtti feladat.

### 2026-12-08 — felhasználói teszt
- Robert kipróbálta az első, 12 másodperces demóvideót. A magyar hangsáv alapértelmezésben megszólalt, és az eredeti angol hangsávra is sikeresen át tudott váltani. Ezzel a kétnyelvű MP4 használhatósága felhasználói oldalról is igazolódott. A háttérhang-megőrzés és a hosszú videó feldolgozása még külön tesztelendő.

### 2026-12-08 — grafikus felület
- [PR #1](https://github.com/RobCZart82/AI-Video-Dubber/pull/1) beolvasztva.
- Qt/PySide6 kezelőfelület teljes egészében programkódból, négy munkafázissal, nem blokkoló QProcess futtatással.
- About egyelőre szöveges. A szerző később saját vektoros logót ad. A felülethez ne használjunk raszteres bőrt, képes gombokat vagy külső UI-sablonokat.
- CI javítás: hiányzó Linux Qt futtatási könyvtárak (libEGL és társai), GitHub Actions verziófrissítés.
- Hét helyi teszt sikerült. A main ág [CI-futása](https://github.com/RobCZart82/AI-Video-Dubber/actions/runs/48082772931) sikeres. Natív Windows/macOS teszt még nincs.

### 2026-12-08 — alapkövetelmény: az eredeti bemutatóhangok megőrzése
- Felhasználói döntés: az idegen nyelvű beszéd cserélendő; a bemutatott zene, gitárhang, hanghatás és környezet hangja maradjon meg, a beszéd alatti részekben is.
- Jelenlegi korlát: a magyar sáv narrációból áll, kivéve, ha kézzel megadott, időben igazított háttér-WAV-ot használunk. Az automatikus megőrzés még nincs implementálva.
- Részletes tervezés és elfogadási kritériumok: [AUDIO_PRESERVATION.md](AUDIO_PRESERVATION.md).
- Döntés: a funkció az alap szinkronizálási mód része legyen. A tisztán narrációs export opcionális maradhat. Ne ígérjünk tökéletes hangszétválasztást valós bemutatókon végzett mérés előtt.

## Fejlesztési terv — sorrend és célok

| Prioritás | Feladat | Állapot | Elfogadási feltétel |
|---|---|---|---|
| P0 | A fejlesztési napló és műszaki célok vezetése | Aktív | PR-ek és fontos döntések követhetők |
| P0 | Beszédmentes szakaszok megőrzése | Tervezve | Eredeti PCM a maszkon kívül, mintapontos időzítés |
| P0 | Beszéd + zene + környezeti hang szétválasztás | Tervezve | Külön dialógus és háttér; valós gitáros teszt |
| P0 | Magyar narráció illesztése és keverése | Tervezve | Nincs levágott mondat, túlvezérlés vagy elveszett bemutatóhang |
| P1 | Beszédszakaszok kézi javítása | Tervezve | Hibás felismerés korrigálható, próbahallgatás |
| P1 | Jobb szövegfordítás, műszaki szótár | Folyamatban | Mértékegységek, számok és szakkifejezések ellenőrizhetők |
| P1 | Hosszú videó, folytatható feldolgozás | Tervezve | 15 perces teszt, korlátozott memóriaigény, hibák után folytatható |
| P1 | Kódból épített GUI, hangellenőrzés, folyamatjelzés | Folyamatban | Minden fontos lépés elérhető, natív platformtesztek |
| P2 | Szerzői SVG-logó és About | Várakozik | A szerző által átadott vektoros grafika |
| P1 | macOS Apple Silicon, Windows x64 csomagolás | Tervezve | Telepítés, offline működés, natív teszt |
| P0 kiadás előtt | Licenc- és függőségaudit | Tervezve | Források, modellek, binárisok és licencek dokumentálva |

## Munkamódszer

- A main stabilitása érdekében külön ág és PR; beolvasztás előtt sikeres CI és releváns tesztek. A kötelező szabályok aktuális állapotát GitHub Settings alatt kell ellenőrizni.
- A napló tényszerű: hibák és sikertelen próbák is szerepelnek. Új mérföldkőnél frissítsük a tervet és a README-t.
- A modellek verziója és ellenőrzőösszege legyen rögzítve. Fizetős szolgáltatás ne legyen a működés előfeltétele.
- Eredeti médiafájlt ne írjunk felül. Őrizzük meg a választható eredeti hangsávot.
- A hangminőségről mérési és meghallgatási tesztekkel döntsünk.

## Új naplóbejegyzés sablonja

- Dátum / verzió / PR:
- Cél és indok:
- Elvégzett változtatások:
- Javított hibák:
- Tesztek (környezet, eredmény):
- Döntések és kompromisszumok:
- Nyitott feladatok és következő lépés:
