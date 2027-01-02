# Eredeti hangok megőrzése szinkronizáláskor

## Jelenlegi működés · 2027-01-02

Az egyszerű mód a teljes eredeti hangsávot halkítja a narráció alatt.
A túl hosszú mondat helyét a dinamikus maszk megőrzi az `[original]` jelöléssel.
A keverő a narrációmentes ablakban 100 ms-os átmenettel engedi vissza az eredeti beszédet.
A külön választható `--separated-background` mód az MRX által becsült hátteret
6 dB-lel halkítja a cserélt szakaszokon. Ennek exportmaszkja kihagyja az eredeti nyelven maradó mondatokat.

A kézi felolvasás a `--fallback-report` kapcsolóval oldalanként legfeljebb
300 ms szabad időt használhat, ha a `--protect-gaps` kapcsoló nincs megadva.

A túl hosszú, kihagyott narráció helyén az eredeti hang marad. Ezt jelzi
az `AVD_ORIGINAL` bejegyzés. A szeparációból eredő halk beszédmaradékot
a program nem jelöli így. Kézzel védett bemutatókhoz a részletes felület
vagy a [parancssor](DEVELOPER_GUIDE.md) használható.

## Cél

Egy gitár-, erősítő- vagy szintetizátor-bemutatóban az eredeti hangszerhang, zaj, zene, zenei ének és hangeffektus a prezentáció része lehet. A magyar hangsávban csak a fordítandó magyarázó beszédet cseréljük le. A bemutatóhangok beszédmentes és beszéddel egyidejű szakaszokban is megmaradjanak. Az eredeti angol hangsáv továbbra is teljes egészében választható.

## Kísérleti szeparációs útvonal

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
6. A háttér és az időzített narráció keverése. A beszéd alatti háttérhalkítás külön állítható. A PCM-munkasáv beszédmentes részei megmaradnak. A végső keverésben a csúcsértékhatároló 0,85-ös mintaszinttel hagy tartalékot az AAC kódolásnak. A határoló a magas csúcsokat beszédmentes részen is módosíthatja. A tényleges AAC csúcsszintet külön mérjük, mert a kódolás után változhat.
7. A videósáv és az eredeti hang változatlan kódolt streamként kerüljön a kimenetbe, ha a konténer engedi. A magyar hangsáv exportálható WAV-ként és MP4-ben AAC-ként. AAC újrakódolás miatt a magyar sávban a beszédmentes részek dekódolt mintái nem feltétlenül bitazonosak; a veszteségmentes munkasávon ellenőrizzük a mintapontosságot.

## Ellenőrzés és hátralévő munka

- A kézi exportnál az ellenőrzött beszédmaszk háttérsáv nélkül némítja a kijelölt beszédet. Külön háttérsávval ugyanott a becsült zene és az effektusok hallhatók.
- Ismert referenciafelvételeken mérjük az átmeneteket, a sztereó egyensúlyt, a jelszintet és az időeltolódást. A 14:24-es export után is szükséges a teljes folyamat próbája friss bemenettel.
- A fejlesztői útmutató `source.audio_quality` parancsa referencia-, kevert és becsült háttérből számol hibacsökkenést, jelszintváltozást, telített mintákat és PCM-egyezést; az új csatornánkénti eredmények segítenek észrevenni, ha a sztereó egyik oldala romlik. Kontrollált, igazított beszédsávval külön beszédmaradék-projekció, ellenőrzött SRT-ablakokkal pedig szakaszonkénti eredmény kérhető. Ez mérnöki mérőszám, nem hallásminőségi vagy beszédérthetőségi pontszám.
- A későbbi idővonalon lehessen megjelölni a fordítandó beszédet, a védett eredeti hangot és a bizonytalan részeket.

## Automatikus szinkron – 10–15% eredeti hang

A teljes folyamat alapértelmezésben a kiválasztott eredeti hangsávot keveri Imre vagy más narrátor alá. A százalék a csúcshatároló előtti lineáris amplitúdó. Az angol szöveg és a háttér együtt halkul. A kézi, rögzített szintű interjúpróbát alább külön tárgyaljuk.

- A vezérlés a narráció 10 ms-os aktivitásjelét használja. A két sáv teljesítményét ugyanazokon az aktív blokkokon hasonlítja össze, 450 ms-os középre igazított ablakban. A narráció hangosabbik csatornáját és az eredeti csatornák átlagos teljesítményét veszi alapul.
- Azonos effektív szintnél 12,5% a cél. Ha az eredeti 3 dB-lel hangosabb, 10%, ha 3 dB-lel halkabb, 15%. Közöttük a dB-különbséggel arányosan változik. A két eredeti csatorna azonos szorzót kap.
- Ha az első aktív magyar hang a beszédablak kezdetétől számított 200 ms-on belül indul, a dinamikus keverés már az ablak elejére lehalkítja az eredeti sávot. Az előretekintés 80 ms, a tartás 180 ms. A felfutás időállandója 28 ms, a visszaengedésé 320 ms. Az aktív blokkoknál a szorzó 10–15% között marad. Ha a magyar narráció legfeljebb két másodpercre szünetel, miközben az eredeti beszéd a maszk szerint folyamatos, a háttér legfeljebb 28%-ig erősödhet vissza. Ez lineáris jelszint. Az egymást érő beszédablakok összetartozhatnak, de a teljesen narráció nélkül maradt ablak megszakítja a folytonosságot. A többi szünetben a szint fokozatosan visszatérhet 100%-ra. A magyar hang nélküli eredeti beszéd gyorsabb visszaengedést kap.
- A kézzel védett, narrációmentes szakaszokban az eredeti PCM változatlan. Az automatikus felismerés első változata tartós, periodikus jelre figyel. A bemutatott zajminták egymáshoz viszonyított szintjét is mérjük, mert az önálló normalizálás meghamisítaná az összehasonlítást.

## Automatikus visszakeverés pengetésnél és halk búgásnál

Az automatikus keverő a forrásbeszéd maszkjában és a magyar narrációban egyszerre üres, legalább 300 ms hosszú szüneteket vizsgálja, ha a háttér még halkított. A forrásból legfeljebb az első 400 ms-ot olvassa vissza. Két egymást követő 100 ms-os blokkban közös ismétlődést keres normalizált autokorrelációval (kb. 45–900 Hz, 0,70 fölötti korreláció). A nagyobb váltakozó energiájú csatornát vizsgálja, így az ellenfázisú sztereó jel sem tűnik el. A mérés 8 kHz-es vagy nagyobb mintavételnél működik.

A szünet előtti 100 ms-ot is megvizsgáljuk, ha az előző beszédablakban volt magyar narráció, de az utolsó 100 ms-ban már nem szólt. Ha ez a blokk és a szünet első két blokkja közös periódust mutat, a visszaengedés 100 ms-mal korábban indul.

Egyéb találatkor a szünet elejétől 60 ms alatt visszaállhat az eredeti szint. A következő beszéd előtt 80 ms marad a halkításra. A felismert rész közepén nincs külön normalizálás. A kézi védelem továbbra is elsőbbséget élvez. Üres maszk, túl rövid szünet vagy bizonytalan jel esetén megmarad a megszokott dinamikus keverés.

A módszer nem azonosít hangszert. A tartott hangot vagy az ismétlődő búgást felismerheti, de a zajos akkord és a rövid ütés kimaradhat. Hibás beszédmaszk esetén egy kitartott magánhangzó is okozhat téves találatot. Ha a pengetés közvetlenül a beszéd végére esik, a 60 ms-os átmenet érintheti a kezdetét. Pontos mérési bemutatónál továbbra is ajánlott a védett időablak.

## Interjúkeverés az exportban · első kísérlet

A [parancssori próba](GUIDE_HU.md) a narrációt 10 ms-os blokkokban vizsgálja. A belépéshez két egymást követő blokkban kell legalább egy csatornán 90 fölötti PCM16 effektív érték. A már megkezdett beszéd halk szóvégeit 45 fölött követjük. Az egyetlen impulzusból álló WAV nem érvényes narráció. Ezek kísérleti értékek külön felvett, tiszta magyar sávhoz.

A tényleges magyar hang vezérli a halkítást. A 37%-os eredeti beszédszinthez az angol ablakon belül két teljes, egymást követő aktív blokk kell. A korlátozás az első ilyen pár előtt legfeljebb 500 ms-mal kezdődik és az utolsó után legfeljebb 2500 ms-ig tart, az átmeneteken felül. A két időhatár között még lehet hosszabb szünet. Az átfedésből csak becsüljük, hogy készült-e magyar fordítás.

Ha nincs ilyen átfedés, a narrációmentes részen 100 ms alatt visszaengedjük az eredeti beszédet. Közeli magyar megszólalásnál a visszatérés rövidülhet. Ha az ablak után van rá hely, a következő narráció előtt megmarad a 300 ms-os halkítás. A vezérlés mindkét csatornán azonos, a pontok között mintánként lineáris. A hangszeres szakaszok gyors visszaállítása és az automatikus felismerés még nyitott.

A `python -m unittest tests.test_interview_bed` szintetikus próbái a kész AAC sávon is ellenőrzik a két teszthang arányát.

## Tervezett interjúprofil · Eddie V2

A tolmácsolt interjúban a magyar hang alatt halkan hallható az eredeti beszéd is. Az alábbi értékek egy helyi próba kiindulópontjai. A százalék a teljes sztereó jel amplitúdójára vonatkozik a végső csúcshatároló előtt.

| Helyzet | Helyi próba | Ellenőrzés |
|---|---|---|
| Magyar megszólalás | Kb. 300 ms előzetes halkítás, majd 25% (−12,04 dB) | A tényleges narráció határait kövessük. A teremhang maradjon folyamatos mindkét csatornán. |
| Magyar szünet, az angol beszéd folytatódik | Általában legfeljebb 37% | Az angol szóvég ne ugorjon elő két mondat között. |
| Szabad háttér, taps | 230 ms tartás, majd 1,75 s alatt vissza 100%-ig | Rövid szünetben se pumpáljon. Új megszólalás előtt ismét halkuljon. |
| Gitárbemutató | 65 ms tartás, 420 ms visszaállás | Az első pengetés és a lecsengés külön is hallható legyen. |

A gitárrészeket a próbában kézzel jelöltük. Az automatikus határfelismerést külön kell igazolni. Szintetikus sztereó próbában vonjuk ki a keverékből a pontosan illesztett magyar sávot, majd csatornánként mérjük a maradék és az eredeti RMS-arányát. A stabil beszédszakaszokon 0,25 az elvárt arány ennél a beállításnál. Néma bemenetnél külön vizsgáljuk a csendet. Az átmeneteket, a megszakított visszaállást és a hangszer kezdetét külön teszteljük. A [vakpróbán](AUDIO_REVIEW_TEMPLATE.md) a magyar érthetőség és a háttér folytonossága együtt dönt.

Az alábbi táblázat beszédmaradékra vonatkozó követelményei a beszédeltávolításra érvényesek. Az interjúprofilban a zavaró áthallás számít hibának.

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
