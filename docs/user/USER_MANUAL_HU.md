# AI Video Dubber — Felhasználói kézikönyv (magyar)

**Előzetes, a 0.1.0-dev fejlesztői változathoz.** Az első nyilvános telepítő
kiadása előtt bővítjük. A jelenlegi alkalmazás még nem egykattintásos megoldás.

[Főoldal](../README_HU.md) | [English manual](USER_MANUAL_EN.md)

## 1. Mielőtt elkezded

A kipróbáláshoz beállított fejlesztői alkalmazás és helyi AI-modellek szükségesek.
A célplatformok Windows és macOS. Telepítő még nincs; a technikai beállításokat
a [fejlesztői útmutató](../development/DEVELOPER_GUIDE.md) ismerteti.
Olyan videót használj, amelyet jogosult vagy feldolgozni, és tartsd meg az eredetit.

## 2. Szinkronizált videó készítése

A beállítás után indítsd el az alkalmazást. A Workflow menüben:

1. Válaszd ki az angol videót, és készíts átiratot a beszédről.
2. Fordítsd le az átiratot magyarra.
3. Ellenőrizd a magyar feliratot egy szövegszerkesztőben. Figyelj a nevekre,
   számokra, szakkifejezésekre és esetleg kimaradt mondatokra.
   A 3. szakaszban opcionálisan add meg mindkét SRT-fájlt, majd nyomd meg a **Check translation timing and numbers** gombot. A részletekben ellenőrizd az időzítési hiányokat és számeltéréseket; ez nem jelentéshűségi vizsgálat, és nem módosít fájlt.
4. Készítsd el a magyar narrációt. Ha egy mondat nem fér el az időablakban,
   rövidítsd jelentéshűen, vagy gondosan módosítsd az időzítést.
5. Exportáld új nevű MP4-fájlba. Az eredeti fájl nem íródik felül.

Opcionálisan felismerhetők a beszédintervallumok, és becsülhető külön háttérsáv.
Ezek kísérleti funkciók. Ellenőrizd a beszédmaszkot és hallgasd meg az eredményt;
az új sáv csak narrációt tartalmazhat, vagy eredeti beszédmaradék is hallható lehet.

Az exportálásnál, ha ellenőrzött beszédmaszk és elkülönített háttérsáv is meg van adva, a **Background level during speech** (beszéd alatti háttérszint) 0 és −60 dB között állítható. Kezdd 0 dB-en; áthallás esetén hasonlítsd össze például −12 dB-lel. A beszéd alatti zene is halkul, a maszkon kívüli hangok a köztes háttérsávban változatlanok.

### Kísérleti egyszerű (Simple) mód

Az egyszerű mód a helyi Silero modell segítségével külön beszédablakokat ismer fel; ez segít megőrizni a szüneteket és a bemutatóhangokat, de tévedhet. Gitáros videóknál korlátozott műszaki szótár javíthat néhány szakkifejezést. Ha a magyar narráció túl hosszú, először néhány azonos jelentésű, rövidebb megfogalmazást próbál ki (a felirat változatlan marad). Az egyszerű mód a fordításhoz automatikusan összekapcsolhatja az egymáshoz közvetlenül érkező, befejezetlen mondatrészleteket, az átiratban jelölt szünetek meghosszabbítása nélkül. A hosszabb narrációt legfeljebb 25%-kal gyorsíthatja a hangmagasság megtartásával; ha így sem fér el, a feldolgozás megáll, nem vágja le a mondatot. Ezek kísérleti alapbeállítások, nem garantálják a hibátlan fordítást vagy a fel nem ismert hangbemutatók megőrzését.

Az egyszerű mód kísérleti alapbeállítása 6 dB-lel halkítja az elkülönített hátteret a felismert beszéd alatt az áthallás mérséklésére. A beszéd alatti zene is halkul. A beszédmentes részek a köztes PCM háttérben változatlanok; a pontatlan beszédfelismerés és a végső hangkódolás befolyásolhatja az eredményt.

### Hangbemutató védelme (opcionális)

A 3. és 4. szakaszban ugyanazt a **Protected demonstrations (optional)** SRT-fájlt
add meg. Az **Edit protected demonstrations…** gombbal az alkalmazáson belül add meg a beszédmentes bemutatók kezdetét és végét SRT formátumban, rövid címkével. Új fájlba ments; meglévő fájlt nem ír felül. Exportáláskor ellenőrzött, a bemutatókat kizáró beszédmaszk is
kötelező. Ütközéskor a program hibát jelez, nem vágja le automatikusan a hangot
vagy a szöveget. Hallgasd meg a végeredményt.

## 3. Az elkészült videó megtekintése

Nyisd meg az exportált MP4-et olyan lejátszóban, amely több hangsávot kezel,
például VLC-ben. A Hang menüben válthatsz a magyar és az eredeti angol sáv között.
A jelenlegi munkafolyamatban a magyar az alapértelmezett.

## 4. Hibaelhárítás

- Ha a kimeneti fájlnév már létezik, válassz másikat.
- Hibás fordítás esetén javítsd a feliratot a narráció elkészítése előtt.
- Ha egy mondat túl hosszú, módosítsd a megfogalmazást vagy az időzítést.
- Ha a zene hiányzik vagy az eredeti beszéd áthallatszik, ellenőrizd az opcionális
  háttérsáv és beszédmaszk beállításait. Hasonlítsd össze az eredeti sávval.
- Hiányzó eszköz vagy modell esetén lásd a fejlesztői útmutatót.

## 5. Mire képes az AI-szinkron, és mik a korlátai?

Ha a beszéd, a zene és a hanghatások már egyetlen hangsávba vannak keverve,
az AI csak becsülni tudja a különálló hangforrásokat. A tökéletes szétválasztás
nem garantálható.

| Helyzet | Mi hallható az eredményben? |
|---|---|
| Beszédmentes zene vagy hangszerbemutató | Általában könnyebben megőrizhető; a téves beszédfelismerés mégis érintheti. |
| Beszéd zene, gitározás vagy környezeti zaj mellett | Az eredeti beszéd részben megmaradhat; a háttér halkulhat, torzulhat vagy eltűnhet. |
| Visszhangos, zajos vagy erősen tömörített felvétel | Csilingelő, fémes vagy szakadozó műtermékek, pontatlanabb beszédfelismerés. |
| Egyszerre több ember beszél | Szavak maradhatnak ki, illetve összetéveszthetők a beszélők. |

A beszédfelismerés, a fordítás és a gépi kiejtés is hibázhat, különösen nevek,
számok és szakkifejezések esetén. A szinkronhang nem feltétlenül követi az
eredeti beszélő érzelmeit vagy szájmozgását.

Őrizd meg az eredeti hangsávot. Hasonlítsd össze vele az eredményt, ellenőrizd
az átiratot és a beszédmaszkot, jelöld meg a beszédmentes hangbemutatókat,
és szükség esetén próbálj más háttérszintet. A háttér halkítása a kívánt
hangokat is halkítja beszéd közben; az elveszett hangokat nem állítja vissza.
Nem megfelelő eredménynél használd az eredeti hangsávot vagy javítsd a
beállításokat. A jelenlegi fejlesztői változat még nem ismeri fel automatikusan
a több beszélőt, és nem választja szét megbízhatóan az egymásra beszélő hangokat.

## 6. A végleges kézikönyv tervezett bővítése

Windows/macOS telepítés, első indítás és modellek beállítása, képernyőképes
lépésenkénti útmutató, háttérhang-megőrzés, hang- és nyelvválasztás,
akadálymentesség, hibaelhárítás és szószedet. Csak kiadott és tesztelt funkciókat
mutatunk be elérhetőként. Kiadáskor az ellenőrzött kézikönyvből külön magyar PDF készül, a korlátok fejezetének megtartásával.

## Több beszélő (kísérleti parancssor)

Használat: `python -m source.dub speak translated.srt fallback.onnx narration.wav --speaker-manifest speakers.json`. A JSON minden lefordított feliratblokkhoz sorrendben beszélőt rendel, a beszélőkhöz helyi hangmodellt. A relatív útvonalak a JSON mappájához viszonyítottak. A tartalék modell ilyenkor nem használatos. Automatikus felismerés még nincs.

```json
{"speakers":{"A":"voice-a.onnx","B":"voice-b.onnx"},"cues":["A","B","A"]}
```

## Megszakított munka folytatása

Egyszerű módban válaszd ki újra ugyanazt a videót és ugyanazt a még nem létező kimeneti fájlt. A program ellenőrzi a korábban elkészült lépéseket. A megszakított lépés elölről indul.

A kimenet mellett egy rejtett `.avd-` kezdetű mappában feliratok és hangfelvételek maradhatnak. Privát videóhoz válassz saját, nem megosztott mappát. Sikeres export után a program eltávolítja a felhasznált mentéseket. A régi mentések a videó vagy a modell változása után megmaradhatnak. Leállított alkalmazás mellett törölheted a már nem szükséges mentési mappát.
