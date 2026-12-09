# AI Video Dubber — fejlesztési napló

Élő dokumentum. A fejlesztés során minden érdemi változtatásnál rögzítsük a dátumot, a célt, a műszaki döntést és indokát, a javításokat, a teszteredményeket, a nyitott kérdéseket és a kapcsolódó PR-t. A tervezett funkciókat ne jelöljük késznek az ellenőrzés előtt.

## Projektcél

Ingyenes, GPL-3.0-or-later licencű, helyben futó, nyílt forrású videószinkronizáló alkalmazás Windows és macOS rendszerekre. Elsődleges felhasználás: idegen nyelvű oktatóvideók és hangszerészeti, hangtechnikai bemutatók magyar szinkronja. Hosszú távú végcél: nemzetközi, többnyelvű videószinkronizálás, amely a világ különböző nyelveit beszélő felhasználók számára is hasznos; nem korlátozódik a magyar célnyelvre.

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

### 2026-12-08 — első valós oktatóvideó: sikeres felhasználói teszt
- Teszt: Vital szintetizátoros trance szubbasszus oktatóvideó (12:44, 1920×1080, 30 fps), macOS Apple M1, helyi Whisper.cpp base.en, Silero VAD, OPUS-MT, Piper Imre és FFmpeg.
- Kísérleti feldolgozás: külön beszédintervallumok, az eredeti hang megőrzése a kijelölt beszédablakokon kívül, átmeneti fades és időzített magyar narráció. A fordítás zenei szakkifejezéseit kézzel átnéztük és javítottuk; a jelenlegi gépi fordítás önmagában még nem megfelelő.
- Kimenet: két választható hangsáv, alapértelmezett magyar AAC és eredeti angol AAC. A kódolt eredeti videó- és hangsáv SHA-256 egyezése, valamint a magyar sáv teljes dekódolása ellenőrzött.
- Robert megtekintette a kész videót, és megerősítette, hogy a közölt teszteredmények megfelelnek a valóságnak.
- Korlátok: a beszéddel egyidejű háttérhang még nincs leválasztva; a rövidebb mondatok tempója helyenként túl gyors. A kísérleti szkriptek még nem részei a main alkalmazáskódjának. A teljes automatikus folyamat és a natív grafikus felület tesztje hátravan.
- Következő célok: természetesebb magyar hang, kontextus- és szakterületfüggő fordítás, beszéd/háttér szeparáció, finomabb időzítés, teljes GUI-integráció, natív macOS/Windows telepítők és tesztek.

### 2026-12-08 — több beszélő és következetes szinkronhangok
- Felhasználói észrevétel: két vagy több hangszerész párbeszédében a jelenlegi egyhangos Piper-megoldás minden megszólalást ugyanazzal a hanggal generálna, ami nehezíti a követhetőséget.
- Tervezési irány: helyi beszélő-diarizáció (ki mikor beszél), névtelen stabil beszélőazonosítók, külön magyar TTS-hang hozzárendelése minden beszélőhöz, ugyanaz a hang a teljes videóban. Nem szükséges a személyazonosság meghatározása vagy az eredeti hang klónozása.
- A felületen legyen beszélőlista, hangválasztás és próbahallgatás, kézi azonosító-korrekció, egy beszélőre történő összevonás vagy téves szétválasztás javítása. Az egyhangos mód maradjon elérhető.
- Külön kezelendő az egymás szavába vágás, párhuzamos beszéd, bizonytalan beszélőváltások és a háttérzene/ének téves beszélőként felismerése. Az átfedést jelezni kell, nem szabad önkényesen elveszíteni mondatot vagy prezentált hangot.
- Nyitott döntés: ingyenesen, helyben futtatható diarizációs modell és több, elkülöníthető magyar TTS-hang kiválasztása; modell-, hang- és függőséglicencek auditja. Hangklónozás nem alapkövetelmény, csak későbbi, külön engedélyezett lehetőség.
- Elfogadási teszt: két, majd három beszélős saját felvétel, visszatérő beszélők, rövid váltások, közbeszólás, hangszerbemutató; stabil hang-hozzárendelés, időzítés, javíthatóság és eredeti hangsáv megőrzése.

### 2026-12-08 — eredeti hang megőrzése, első integráció
- PCM háttérmaszk külön, blokkos feldolgozással, forrás SRT alapján: eredeti minták a beszédablakon kívül, sztereó megőrzés, rövid átmenetek; opcionális külön háttér a beszéd alatt.
- CLI: `--speech-mask`, GUI: opcionális ellenőrzött forrás SRT. A korábbi exportmódok megmaradnak.
- Négy determinisztikus helyi PCM teszt sikeres; MP4 és GUI regressziós teszt a CI-ben ellenőrizendő. Automatikus VAD és szeparáció még nincs integrálva.
- Korlát: nulla kezdőidő, mono/sztereó, 16 bites PCM munkasáv; az AAC és a végső limiter módosíthat mintákat.

### 2026-12-08 — automatikus beszédaktivitás-maszk
- A rögzített whisper.cpp forrás VAD segédprogramja és a Silero 5.1.2 GGML modell külön, ellenőrizhető SRT beszédmaszkot készít. A modell revíziója, mérete és SHA-256 rögzítve.
- CLI és opcionális GUI lépés; nem kötelező a meglévő munkafolyamathoz. Az export előtt a maszkot ellenőrizni kell, különösen zenei ének és rövid közbeszólások esetén.
- Mac M1: a valódi 12:44 Vital videó 16 kHz-es PCM-jén 58 intervallum készült; a pontosság kézi referenciával még nem mért. Nyolc helyi VAD/PCM egységteszt sikeres.
- A szeparáció (beszéddel egyidejű hangszer és zene megőrzése) továbbra is külön nyitott mérföldkő. A detektor nem beszélőazonosító.

### 2026-12-08 — kísérleti MERL/MRX háttérszeparáció
- A mentett forrásarchívum hash egyezik; a futtatott mrx.py és default SNR checkpoint SHA-256 ellenőrzése kötelező. Külön letöltött forrás, nem kerül modell vagy upstream kód a repository-ba.
- CPU PyTorch 2.8, 8 s feldolgozási blokk és 1 s kontextus; zene + effektus összege, eredeti beszédreziduum visszaadása nélkül. CLI/GUI opcionális háttérgenerálás, időben igazított PCM, eredeti mintavétel visszaállítása.
- Mac M1 valós 12 s és 24 s Vital részlet sikeresen feldolgozva; pontos sztereó mintaszám. A 24 s részlet középső 12 s zenei szakaszán RMS 4512 → 4598 PCM egység; két beszédes tartományban 1472 → 87 és 1472 → 46. Ez nem igazolja az egyidejű beszéd és zene minőségét.
- Tíz helyi logikai teszt sikeres (VAD, PCM, MRX ablakok és hash). Teljes videó, egyidejű hangszer és beszéd, blokkhatárok hallásvizsgálata, Windows és GUI natív teszt még hátravan.

### 2026-12-09 — referenciaalapú szeparációs minőségmérés
- Új offline mérőeszköz: `audio_quality.py`, ismert tiszta háttér, beszéddel kevert bemenet és szeparált háttér összehasonlítása.
- Blokkos, 16 bites PCM feldolgozás; csatornaszám, mintavétel és mintaszám egyezése kötelező. JSON: referenciahiba, hibacsökkenés dB-ben, háttérszint-változás és teljes skálájú minták.
- Négy helyi Python egységteszt sikeres Linuxon: sztereó átfedés ismert hibával (+12,04 dB), csend és pontos egyezés, formátumeltérések, túlvezérelt/rosszabb becslés. Ezek a mérőeszközt tesztelik, nem az MRX modellt.
- Döntés: nincs automatikus gain- vagy időeltolás-illesztés, mivel a szinkronizálás mintapontossága fontos. A mérés nem választja szét a beszédmaradékot és a háttértorzítást. Meghallgatás továbbra is szükséges.
- Következő: saját külön sávos gitár/beszéd teszt több keverési aránnyal, valós MRX futtatás és teljes videó teszt. Ebben a Linux munkakörnyezetben az előző Mac modell- és médiafájlok nem álltak rendelkezésre.

### 2026-12-09 — nemzetközi, többnyelvű végcél
- Felhasználói döntés: a szoftver hosszú távon több forrásnyelvről több választható célnyelvre készítsen szinkront, a világ széles felhasználói köre számára.
- Az angol–magyar munkafolyamat marad az első stabilizálandó mérföldkő. A bővítés fokozatos, a nyelvpárok minősége és a helyben futtatható, jogszerűen használható modellek elérhetősége alapján.
- Tervezés: nyelvfüggetlen feldolgozási lánc; automatikus vagy kézi forrásnyelv-választás; célnyelv-választó; cserélhető beszédfelismerő, fordító és TTS motorok; nyelvi kódok és modellképességek nyilvántartása. Nem támogatott pároknál egyértelmű jelzés.
- Nyelvenkénti hangválasztás, több beszélő kezelése, írásrendszerek és jobbról balra írt szövegek támogatása; később többnyelvű GUI és dokumentáció.
- Az eredeti hangsáv és a bemutatott hangok megőrzése minden nyelvpárnál alapkövetelmény. Később több szinkronnyelv egyetlen videóban, választható hangsávokkal.
- Ingyenes, offline működés és nyílt forráskód továbbra is cél; a modellek külön licenc-, minőség- és erőforrásvizsgálata nyelvenként szükséges. Nem ígérünk minden nyelvet vagy azonos minőséget.
- Elfogadási feltétel: legalább két nem magyar célnyelv és két különböző forrásnyelv végponttól végpontig tesztelve, köztük egy angoltól eltérő forrás–célnyelv pár; eredeti hang megőrzése, nyelvi metaadatok, időzítés és anyanyelvi ellenőrzés. A pontos nyelvek később kerülnek kiválasztásra.

### 2026-12-09 — nyelvfüggetlen export-metaadatok első lépése
- A CLI export forrás- és célnyelvi hangsávcímkéi paraméterezhetők hárombetűs ISO 639-2 alakú kódokkal. Az alapértelmezett eng/hun változatlan.
- Német/francia címkékkel tényleges MP4 export és ffprobe ellenőrzés sikeres szintetikus hanggal; hibás kód elutasítása, alapértelmezett magyar sáv, eredeti stream hash és meglévő regressziók ellenőrizve. Nyolc helyi test_dub teszt sikeres Linuxon.
- Ez csak metaadat és exportképesség, nem új beszédfelismerő vagy fordító modell. A GUI továbbra is az angol–magyar munkafolyamatot kínálja. A káros kompatibilitási változás elkerülése érdekében a nyelvpárok fokozatosan kerülnek be.

## Fejlesztési terv — sorrend és célok

| Prioritás | Feladat | Állapot | Elfogadási feltétel |
|---|---|---|---|
| P0 | A fejlesztési napló és műszaki célok vezetése | Aktív | PR-ek és fontos döntések követhetők |
| P0 | Beszédmentes szakaszok megőrzése | Kísérleti PCM-integráció; CI és valós retest hátravan | Eredeti PCM a maszkon kívül, mintapontos időzítés |
| P0 | Beszéd + zene + környezeti hang szétválasztás | Kísérleti MRX integráció; minőségi teszt hátravan | Külön dialógus és háttér; valós gitáros teszt |
| P0 | Magyar narráció illesztése és keverése | Kísérleti teszt igazolt; finomítás hátravan | Nincs levágott mondat, túlvezérlés vagy elveszett bemutatóhang |
| P0 | Automatikus beszédaktivitás-maszk | Integrálva, kísérleti | Ellenőrzött SRT, valós teszt, téves jelölések vizsgálata |
| P1 | Beszédszakaszok kézi javítása | Tervezve | Hibás felismerés korrigálható, próbahallgatás |
| P1 | Jobb szövegfordítás, műszaki szótár | Folyamatban | Mértékegységek, számok és szakkifejezések ellenőrizhetők |
| P1 | Hosszú videó, folytatható feldolgozás | 12:44 teszt igazolt; folytathatóság tervezve | 15 perces teszt, korlátozott memóriaigény, hibák után folytatható |
| P1 | Természetesebb magyar TTS, kiejtés és tempó | Tervezve | Érthető, természetes, nem kapkodó szinkron, terminológiai próba |
| P1 | Több beszélő diarizációja és külön hangok | Tervezve | Stabil beszélő-hang megfeleltetés, kézi korrekció, átfedés jelzése |
| P1 | Kódból épített GUI, hangellenőrzés, folyamatjelzés | Folyamatban | Minden fontos lépés elérhető, natív platformtesztek |
| P2 | Szerzői SVG-logó és About | Várakozik | A szerző által átadott vektoros grafika |
| P1 | macOS Apple Silicon, Windows x64 csomagolás | Tervezve | Telepítés, offline működés, natív teszt |
| P2 hosszú táv | Nemzetközi, többnyelvű szinkron és felület | Tervezve | Több forrás- és célnyelv, offline nyelvi modellek, ellenőrzött hangminőség |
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
