# Az első nyilvános béta motorja

[A béta aktuális ütemterve és elfogadási feltételei](BETA_ROADMAP_HU.md)

A 0.1.0-beta.1 tervezett kiadási jelölt. A fejlesztői verzió és a címkék változatlanok. A cél helyi angol–magyar szinkron, az összetevők telepítése után hálózat és fizetős API nélkül. A privát felvételek, feliratok és hangminták helyben maradnak.

## Önálló szinkron új videókon

Az Eddie V2 a kézzel támogatott interjúk helyi minőségi referenciája. A cél, hogy a felhasználó kiválaszthassa a videót és a profilt, majd mondatonkénti beavatkozás nélkül érthető magyar szinkront kapjon. Az eredeti teremhang, közönség és hangszer maradjon hallható. A bizonytalan részekhez kapjon időpontos hibajegyzéket. A minőséget [új felvételeken mérjük](DUBBING_LAB_HU.md). A tervezett javulást csak ilyen mérés után számszerűsítsük.

| Ütem | Következő fejlesztés | Ellenőrzés |
|---|---|---|
| Első béta előtt · AVD-022/025/026 | Alapmérés Imrével, majd választható [interjúkeverés](AUDIO_PRESERVATION.md) állítható háttérrel. A videó neveiből, címeiből és szakkifejezéseiből helyi kiejtési lista készüljön. | Ellenőrzött több szavas és ragozott alakok csak a felolvasásban változzanak. A többértelmű név kapjon jelzést. A profil csak sikeres vakpróba után kerüljön a bétába. |
| 0.2.0 · AVD-033/035/038 | A mért időablakhoz igazítsuk a szöveget. A hibás szakaszt korlátozott számban generáljuk újra. Külön vizsgáljuk a beszéd alatt induló zenét. | A rövidebb változat őrizze meg a jelentést, férjen el legfeljebb 1,25× tempóval és ne fedje el a következő megszólalást. Sikertelenségkor őrizzük meg a korábbi érvényes változatot és jelöljük a hibát. |
| 0.3.0 · AVD-039/040 | A helyi lektor a szomszédos mondatok, a beszélő és a videó szójegyzéke alapján javítson. A hangkarakter külön állítható legyen a tempótól. | Ellenőrizzük a neveket, számokat, tagadásokat, hozzáadott vagy elveszett állításokat és a beszélőváltást. Bizonytalan jelentésnél maradjon kézi döntés. |

Az interjúkeverés a lent felsorolt sebességi profiloktól független beállítás. A béta ellenőrzése először csak jelez. Az automatikus átírás és újragenerálás későbbi lépés.

## A funkciólista lezárásáig

1. **AVD-022.** Rögzítsük az alapállapotot. Külön mérjük a hosszú feliratok kezelését és a [teljes folyamatot](PIPELINE_BENCHMARK.md). Azonos gépen és bemeneten rögzítsük az eltelt időt, a memóriaigényt, a lefedettséget, a kihagyott beszédet és az ismételt generálások számát. A rövidítés és a gyorsítás hatását külön vizsgáljuk.
2. **AVD-027–029, AVD-024.** Közös beszédmotor-felület, mögötte a megtartott Piper Imre. A [Supertonic 3](https://huggingface.co/Supertone/supertonic-3) először külön helyi próba. Ugyanazon szövegek és időablakok mellett véletlen sorrendű, azonos hangosságú [vakpróbán](AUDIO_REVIEW_TEMPLATE.md) értékeljük az érthetőséget, természetességet, műszaki kiejtést és levágásokat. Csak igazolt előnnyel és ellenőrzött terjesztési feltételekkel választható. Döntetlen vagy hiányzó értékelés esetén marad az Imre.
3. **AVD-030–031.** A Whisper modell maradjon betöltve egy munka alatt. Mérjük a folyamatindítások számát, a megszakíthatóságot és az ablakok közötti téves szövegátvitelt. A base.en a biztos alap. A small.en opcionális, Apple Siliconon külön Core ML próba, Windowson CPU-próba.
4. **AVD-025, AVD-032, AVD-034.** Ellenőrzött műszaki szótár és kiejtésjavítás. A hosszbecslés csak a mért idővel összevetett kísérlet. A minőségi profilban többnyelvű felismerő ellenőrizze a magyar hangot, különösen a számokat, mértékegységeket és tagadásokat. Első körben csak jelezzen. Az angol base.en erre nem alkalmas. A tempó felső határa minden profilban 1,25×.
5. **AVD-026.** Valós, helyi bemutatóvideókon összehasonlítás, teljes audit, függőség- és modelllicencek, források és ellenőrzőösszegek vizsgálata. Tiszta macOS ARM64 és Windows x64 telepítés, offline próba, eltávolítás. Ezután funkciózár és külön kiadási döntés.

## Tervezett profilok

| Profil | Angol felismerés | Magyar hang | Ellenőrzés |
|---|---|---|---|
| Gyors | base.en | Imre | Alap |
| Kiegyensúlyozott | small.en, ha elérhető | Vakteszt alapján | Normál |
| Minőségi | small.en | Vakteszt alapján | Részletes és magyar visszafelismerés |

A felület jelezze a hiányzó modellt és ajánlja fel az alapbeállítást. Ne töltsön le csendben új súlyokat. A folytatás kulcsa tartalmazza a ténylegesen választott motort, modellt és beállításokat.

## Későbbi célok

- **0.2.0** · AVD-038 BandIt és MRX összehasonlítása, AVD-033 szóillesztés, AVD-037 CTranslate2, AVD-036 OPUS-MT TC Big, AVD-035 korlátozott újragenerálás és AVD-023 grafikus lektorálás.
- **0.3.0** · AVD-039 helyi, kontextust és szójegyzéket használó lektor, AVD-040 automatikus beszélőkiosztás kézi felülbírálással, több hang és narrációs stílus.
- **1.0.0** · Több nyelv, idővonal, mondatonkénti újragenerálás, saját szótár, hardverhez igazított beállítások és kötegelt feldolgozás.

Az új motorok jelöltek. A kód és a súlyok külön vizsgálatát a [függőségi leltárban](DEPENDENCIES.md) kell vezetni. A terv önmagában nem engedélyez kiadást.
