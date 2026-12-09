# Eredeti hangok megőrzése szinkronizáláskor

Állapot: elfogadott termékkövetelmény, PCM-maszk, VAD és MRX integráció kísérleti (2026-12-08).

## Cél

Egy gitár-, erősítő- vagy szintetizátor-bemutatóban az eredeti hangszerhang, zaj, zene, zenei ének és hangeffektus a prezentáció része lehet. A magyar hangsávban csak a fordítandó magyarázó beszédet cseréljük le. A bemutatóhangok beszédmentes és beszéddel egyidejű szakaszokban is megmaradjanak. Az eredeti angol hangsáv továbbra is teljes egészében választható.

## Tervezett jelfeldolgozás

```mermaid
flowchart TD
    A["Eredeti hang (PCM)"] --> B["Beszéd időintervallumok"]
    A --> C["Dialógus / zene / effektus szeparáció"]
    B --> D["Időzített idegen beszédmaszk"]
    C --> E["Zene + effektus háttér"]
    D --> F["Eredeti és szeparált háttér váltása"]
    A --> F
    E --> F
    B --> G["Átirat, fordítás, TTS"]
    G --> H["Időzített magyar narráció"]
    F --> I["Keverés és szinkronizálás"]
    H --> I
    I --> J["Magyar hangsáv"]
    A --> K["Eredeti hangsáv"]
```

1. FFmpeg dekódolja a kiválasztott eredeti hangsávot, egységes időalapra. Őrizzük meg a mintavételi frekvenciát, sztereó elrendezést és a kezdő időeltolást; szükséges modellbemeneti átmintavételezés után igazítsuk vissza a sávot.
2. Whisper időbélyegeit beszédaktivitás-érzékeléssel és ellenőrizhető szakaszokkal kombináljuk. A zenei ének és idézett beszéd nem automatikusan fordítandó. Bizonytalan szakasz kézi jelöléssel javítható.
3. Beszédmentes helyen az eredeti PCM-et közvetlenül használjuk. Ha közben szól zene, pengetés vagy zörej, nincs szükség szeparációra.
4. Beszédes szakaszon és közvetlen környezetében próbáljuk ki a MERL/MRX háromsávos modellt. A dialógus-sáv helyett a zene és effektus sávot összegezzük. A detektorhoz képest kis ráhagyás, sima rövid átmenet, hosszú intervallumoknál átfedéses feldolgozás szükséges. Ha a modell elválasztja a gitárhangot vagy énekhangot a célbeszéddel együtt, adjunk lehetőséget az intervallum kézi korrekciójára. A hosszú, teljes videós szeparáció minősége és erőforrásigénye külön tesztelendő.
5. Magyar TTS időzítése az eredeti beszédhelyekhez. Ha a fordítás túl hosszú, szövegrövidítés vagy ésszerű tempókorrekció; ne tolódjon át automatikusan a következő önálló zenei bemutatóba.
6. A háttér és az időzített narráció keverése. Alapértelmezésben nincs globális háttérhalkítás, automatikus zajszűrés vagy dinamika-kompresszió. Szükség esetén csak a beszéd alatti részeken állítható halkítás, szintillesztés és csúcsértékvédelem. A beszédmentes részek maradjanak érintetlenek a PCM-munkasávban.
7. A videósáv és az eredeti hang változatlan kódolt streamként kerüljön a kimenetbe, ha a konténer engedi. A magyar hangsáv exportálható WAV-ként és MP4-ben AAC-ként. AAC újrakódolás miatt a magyar sávban a beszédmentes részek dekódolt mintái nem feltétlenül bitazonosak; a veszteségmentes munkasávon ellenőrizzük a mintapontosságot.

## Első implementációs mérföldkövek

A Silero VAD külön ellenőrizhető SRT-jelölést készít; a kézzel ellenőrzött forrás SRT maszkolása elérhető a kísérleti CLI/GUI
exportban. A kísérleti MRX lépés előállítja a zene + effektus hátteret. Szeparált háttér nélkül a beszédablakok némítódnak; a teljes
automatikus munkafolyamat még fejlesztendő.

- A beszédmaszk és a két háttérforrás PCM-alapú, determinisztikus összekeverése kézzel megadott SRT-vel és külön háttérrel. A jelenlegi export kompatibilitásának megtartása.
- Szintetikus, ismert referenciájú tesztek zene/effektus/beszéd szakaszokkal. Üres maszk, határok, átfedés, sztereó, időeltolás, végpont, clipping, hiányzó háttér.
- MERL/MRX integráció és mérések helyi modellből. Modelllicenc, verzió, memória és CPU teljesítmény ellenőrzése. Beszédaktivitás-érzékelő kiválasztása és licencaudit.
- Beszédmaszk előnézet és szerkesztés; jelölések: „szinkronizálandó beszéd”, „eredeti hang megtartása”, „bizonytalan”. Felhasználó által jóváhagyott szakaszok elsőbbsége.
- Teszt egy teljes, jogszerűen használható 10–15 perces oktatóvideón.

## Elfogadási kritériumok

| Teszteset | Elvárt eredmény |
|---|---|
| Csak hangszer vagy zene | Az eredeti PCM minták megegyeznek az átmeneti tartományokon kívül |
| Beszéd zene nélkül | Magyar narráció, nincs hallható eredeti beszédmaradék a célminőség mellett |
| Beszéd és gitár egyidejűleg | A gitárhang és dinamika értékelhetően megmarad, angol beszédmaradék minimális |
| Beszéd után húrzörgés vagy sustain | Nincs időbeli levágás, kattogás vagy indokolatlan halkítás |
| Zenei ének magyarázat nélkül | Nem fordítandó; eredeti zene megőrzése |
| Pontatlan beszédfelismerés | Kézi korrekció után újrafeldolgozható |
| Túl hosszú magyar mondat | Egyértelmű figyelmeztetés, nem takarja el a bemutatóhelyet |
| Eredeti hangsáv | Kódolt stream változatlan, választható |
| Hosszú videó | Nem halmozódik időzítési hiba, nincs túlvezérlés, nem sérül a bemeneti fájl |

A szeparáció nem garantálható hibátlannak, különösen átfedő ének, gitár és beszéd mellett. Objektív mérésekhez ismert külön sávokkal rendelkező saját felvételeket használjunk; valós videóknál A/B meghallgatás és észlelt beszédmaradék, hangszín, tranziensek és hangszint vizsgálata szükséges. Videók vagy modellek nyilvános terjesztése csak megfelelő jogosultsággal.

## Nyitott döntések

- Beszédaktivitás-érzékelő és a zenei ének elkülönítésének módszere.
- Szeparációs modell optimális időablaka, átmeneti idő, háttérszint és mérhető minőségi küszöbértékek.
- A felület végleges hangsáv-előnézete és szerkesztési modellje.
