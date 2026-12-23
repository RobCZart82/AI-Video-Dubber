# AI Video Dubber — Felhasználói kézikönyv (magyar)

**0.1.10-dev · 2026-12-19 · Előzetes kézikönyv**

[Főoldal](../README_HU.md) | [English manual](USER_MANUAL_EN.md)

## 1. Mielőtt elkezded

A beépített motort tartalmazó béta jelöltben a helyi feldolgozó és a
médiaeszközök is megtalálhatók. Válaszd a gépedhez való Apple Silicon macOS
vagy Windows x64 telepítőt, majd kövesd a telepítő lépéseit. A teljes
Windows-videófolyamatot a közzététel előtt fizikai gépen is ellenőrizni kell.

Az első indításkor válaszd az **AI-modellek előkészítése…** lehetőséget.
Ez az eredeti forrásokból letölti és ellenőrzi a modelleket és az MRX
forrást. A letöltés körülbelül 1 GB, internetkapcsolatot igényel. Várd meg
az előkészítés végét. A szükséges fájlok elkészülte után a beépített motor
automatikusan csatlakozik. A videónak és az ideiglenes fájloknak is hagyj
elegendő szabad helyet.

### Hol találod az AI-modelleket?

A beépített motoros változat az AI-modellek előkészítésekor alapértelmezésben
a saját felhasználói adatkönyvtáradba menti a modelleket és az MRX fájljait. Az alábbi helyeken keresd őket.

- **macOS** `~/Library/Application Support/AI Video Dubber` — a Finderben nyomd meg a `Command+Shift+G` billentyűket, majd illeszd be az útvonalat.
- **Windows** `%LOCALAPPDATA%\AI Video Dubber` — a Fájlkezelő címsorába illeszd be az útvonalat.

Az `assets` mappában a `whisper`, `opus`, `imre` és `vad` almappák tartalmazzák
a modelleket. Az MRX forrásarchívuma az `assets/sources`, az előkészített MRX
fájljai az `mrx` mappába kerülnek. A rendszer a felhasználói könyvtárat más helyre
is irányíthatja. A külön csatlakoztatott fejlesztői motornál a beállított mappák
érvényesek. A modellekre a szinkronizáláshoz szükség van, ezért áthelyezésük vagy
törlésük után új előkészítés válhat szükségessé.

**Csak a mérnöki előzeteshez**

A külön mérnöki előzetes Apple Silicon Macen és Windows x64-en is
csatlakozhat előkészített helyi motorhoz. A külső Python-környezetet és
médiaeszközöket a [helyi útmutató](../development/GUIDE_HU.md) alapján
külön kell előkészíteni.

A mérnöki előzetes **Beállítások → Helyi szinkronmotor → Kapcsolatfájl létrehozása…** menüjében
válaszd ki az előkészített Pythont, a modellek és az MRX mappáját, valamint
az eszközök mappáit. Ha a négy eszköz egy mappában van, annak kiválasztása
kitölti a többi eszközmezőt is. Válassz helyet az új
`local-runtime.json` fájlnak, majd a Beállítások ablakban kattints az
**OK** gombra. Meglévő fájlhoz a **Csatlakoztatás…** is használható. Csak
saját, megbízható helyeket válassz, mert a szinkronizálás futtatja a megadott
programokat. Újraindítás után ismét csatlakoztatni kell a motort. A
**Leválasztás** nem töröl fájlokat.

Csak olyan videót használj, amelyet jogosult vagy feldolgozni. Tartsd meg az eredetit.

**Hangpróba**

A fogaskerék menüben válaszd az **Imre hangpróba** pontot. Kattints a **Hangminta készítése…** gombra, majd válassz mentési helyet a WAV-fájlnak. A **Hangminta megnyitása** gombbal meghallgathatod az eredményt. Videót ehhez nem kell kiválasztanod.

## 2. Szinkronizálás egyszerű módban

![Egyszerű mód a beépített motorú jelöltben, videó kiválasztása előtt](images/simple-hu.png)

1. A jobb felső fogaskeréknél válaszd a **Beállítások** menüt. Az angol vagy magyar felület kiválasztása a szinkron nyelvét nem változtatja meg.
2. A **Forrásvideó** sorba írd be az angol MP4 elérési útját, vagy használd a **Tallózás…** gombot. A **Mentés helye** sorban ellenőrizd a javasolt `-HU.mp4` végű útvonalat. Átírhatod, vagy a második **Tallózás…** gombbal új fájlt választhatsz. A kézzel megadott útvonal forrásváltáskor megmarad. Lektorált feliratokhoz indítás előtt használd a fogaskerék menüjét. Ezután kattints a **Videó szinkronizálása…** gombra.
3. Ha egyetlen hangsáv van angolként megjelölve, az egyszerű mód azt választja. Ha nem egyértelmű az angol sáv, vagy több lehetséges sáv van, válaszd ki a listából a forráshangsávot. Csak mono és sztereó hangsáv támogatott. A hang indulhat nulláról, vagy a képpel együtt az első másodpercen belül. A közös kezdést a program ideiglenes másolatban igazítja nullára. Az első képkocka a kezdőponttól számított egy másodpercen belül indulhat. Az egyszerű mód ellenőrzi a sávok végét és a becsült szabad tárhelyet. Ha a kép és a hang vége több mint egy másodperccel eltér, a feldolgozás hibaüzenettel leáll. Kisebb eltérésnél a tárhelybecslés a hosszabb idővonallal számol. A tárhelyadat közelítés. Várd meg a hat lépést. A leállítás a folyamatban lévő lépés után történik. A **Műszaki részletek** gombbal nyithatod és csukhatod a naplót.

A felismerés alatt az állapotsor az észlelt beszédidőből felismert időt, a fordítás után pedig a felismert időből lefordított időt mutatja. Ez időbeli lefedettség, nem minőségi vagy jelentéshűségi garancia. A Műszaki részletek naplóban az egy sikertelen felismerési próbával újraellenőrzött időszakokat „uncertain” vagy „music” jelzéssel és időponttal találod; az időkorlát miatt eredeti hangon maradó részek a feldolgozás végén jelennek meg.

Ha a feldolgozás után **Ellenőrizendő fordítási jelzések** látható, a
darabszám és az első időpont lehetséges szám-, nyelvi vagy kiejtési problémára
utal. A teljes `AVD_REVIEW` lista a Műszaki részletek végén marad. A jelzés
helyes átfogalmazást is jelezhet, és hibákat is kihagyhat. Szükség esetén
válassz javított feliratpárt az alábbiak szerint.

Az **Ellenőrizendő felismerési szakaszok** üzenet a darabszámot és az első
időpontot mutatja. A teljes `AVD_MISSED` lista a feldolgozás végén, sikertelen
felismerésnél is a Műszaki részletek alján marad. A `music` címke mellett is
lehet beszéd, ezért ellenőrizd az érintett részeket az eredetivel.
4. Kattints a **Videó megnyitása** gombra. Ha az „Eredeti hang maradt” üzenetet látod, a szám az érintett szakaszok darabszáma. Az első időpont a főablakban, a teljes lista a naplóban található az `AVD_ORIGINAL` sorokban.

Az egyszerű mód a felismert beszédszakaszok közötti szüneteket szabadon hagyja. Emiatt hosszabb mondatoknál gyakrabban maradhat meg az eredeti beszéd. A feldolgozás végén a Műszaki részletek alján megtalálod az összes érintett időszakot.

Ha a videó nem nyílik meg, ellenőrizd a hibaüzenetben látható útvonalat. Új hangpróba indításakor a korábbi minta kijelölése megszűnik.

### Lektorált feliratok használata

A videó kiválasztása után a fogaskerék menüben válaszd a **Feliratvázlatok
előkészítése…** lehetőséget. Adj meg egy privát szülőmappát és egy új mappanevet.
A program helyben angol és magyar SRT-vázlatokat, valamint két ellenőrző jelentést
készít. Ha elkészült, válaszd a **Lektori mappa megnyitása** gombot. Az előkészítéshez
a helyi beszédfelismerő és fordítómodell szükséges, és időbe telhet. Ekkor még
nem készül videó. A program meglévő mappát nem ír felül. Sikertelen mentés után
ellenőrizd a hiányos mappát, és az új próbához válassz másik nevet.

Válaszd ki a forrásvideót, majd a fogaskerék menüben a **Lektorált feliratok
kiválasztása…** lehetőséget. Először az angol, majd a magyar SRT-t add meg.
Előtte szövegszerkesztőben javítsd a fájlokat. A két felirat ugyanazokat a
beszédidőszakokat fedje le, és a választott hangsávhoz tartozzon. A program
ellenőrzi az időzítést, a videó hosszát pedig indításkor vizsgálja. Másik
videó kiválasztásakor a feliratpár kijelölése megszűnik. Az **Automatikus
feliratok használata** menüponttal visszatérhetsz az automatikus feldolgozáshoz.
A kijelölés az alkalmazás bezárásáig él.

Az eredeti hanggal összevetve javítsd a `source-en-grouped.srt` és a
`target-hu.srt` fájlt. A jelentések jelzik az ellenőrizendő időpontokat.

Ha az automatikus szinkron közben szeretnéd megőrizni a feliratokat, válaszd a
fogaskerék menüben a **Lektori fájlok mentése szinkronizáláskor…** lehetőséget,
és adj meg egy új privát mappát. A program ugyanabból a futásból menti a
feliratokat és a jelentéseket. A `narration-fallback.json` az eredeti hangon
maradt időszakokat ezredmásodpercben sorolja fel. A fájlokat a **Mentett lektori
mappa megnyitása** menüponttal érheted el. A mappa már a szinkronhang elkészülte
után létrejöhet, akkor is, ha egy későbbi lépés sikertelen. Új próbához válassz
új mappát, vagy töröld a kijelölt mentési helyet a menüben. A mentés automatikus
feliratokkal használható.
A parancssori előkészítést a [fejlesztői útmutató](../development/GUIDE_HU.md#helyi-lektori-vázlatok-előkészítése)
ismerteti. A privát feliratokat tartsd privát mappában.

### Beszédmentes bemutatók védelme

A videó kiválasztása után a **Védett időszakok szerkesztése…** menüponttal
add meg minden beszédmentes gitárbemutató kezdetét, végét és címkéjét. Használj
SRT-időbélyegeket, a bejegyzéseket üres sor válassza el. Új SRT-fájlba ments.
Meglévő fájlt a **Védett időszakok kiválasztása…** menüponttal adhatsz meg.
A kijelölés ehhez a videóhoz és munkamenethez tartozik. A **Védett időszakok
törlése** menüponttal megszüntetheted. Ha a felismert vagy lektorált beszéd
átfed egy jelölt időszakot, a feldolgozás leáll. A javított angol és magyar
feliratokban hagyd szabadon az időszakot, majd próbáld újra. A szünetben az
eredeti hang marad.

### Miért maradhat angol beszéd?

Az egyszerű mód megőrzi a beszédszakaszok közötti szüneteket. Rövidebb
megfogalmazást próbálhat ki, és legfeljebb 25%-kal gyorsíthatja a beszédet.
Ha a mondat így sem fér el, ott az eredeti hang marad. A végén a program
megmutatja ezeknek a szakaszoknak az összidejét és arányát a magyar feliratok
teljes idejéhez képest. Az arányba a feliratok közötti szünetek nem számítanak bele.
Ha egyetlen rész sem fér el, a feldolgozás leáll. A halk angol áthallás
ettől különböző jelenség, amelyet a háttérhang szétválasztása okozhat.

A zenei szótár néhány kifejezésnél a szomszédos szöveget is figyeli.
A „barrel house piano player” például „blueszongorista” lehet. A program
még nem ellenőrzi a teljes fordítás jelentését. Beszéd alatt az elkülönített
háttér 6 dB-lel halkabb, így a zene is halkulhat.

### Kézi ellenőrzés a külön fejlesztői felületen

A következő lépések a **Workflow** menüt tartalmazó külön fejlesztői felületre
vonatkoznak. A védett időszakok az egyszerű módban is beállíthatók a fentiek szerint.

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

A beállításhoz, folytatáshoz és az eredmény ellenőrzéséhez lásd a
[Hibaelhárítási útmutatót](TROUBLESHOOTING_HU.md).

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
beállításokat. Az egyszerű mód minden beszélőhöz ugyanazt a magyar hangot
használja. A kísérleti
parancssori eszköz névtelen beszélőcímkéket javasolhat lektorálásra. A zene
és az átfedő beszéd téves címkézést okozhat. Az egyszerre beszélő hangokat
az eszköz nem választja szét megbízhatóan.

## 6. További segítség

Az ismert korlátokat a [hibaelhárítási útmutató](TROUBLESHOOTING_HU.md) és a
[kiadási jegyzetek](RELEASE_NOTES_HU.md) ismertetik.

## Több beszélő (kísérleti parancssor)

Az opcionális helyi eszköz a lektorált feliratokhoz beszélőket javasolhat.
Személyazonosságot nem állapít meg. Minden javaslatot hallgass vissza, és
kézzel rendelj beszélőt az egyes feliratokhoz. A zene téves javaslatokat
okozhat. A modelleket és az opcionális függőségeket külön kell előkészíteni.
A beállítást és a teljes feldolgozás parancsát a [fejlesztői
útmutató](../development/DEVELOPER_GUIDE.md#reviewing-multiple-speakers) írja le.

Önálló narrációhoz használd a `python -m source.dub speak translated.srt fallback.onnx narration.wav --speaker-manifest speakers.json` parancsot. A JSON minden lefordított feliratblokkhoz sorrendben beszélőt rendel, a beszélőkhöz helyi hangmodellt. A relatív útvonalak a JSON mappájához viszonyítottak. A tartalék modell ilyenkor nem használatos. A teljes feldolgozásnál a forrás- és célnyelvi feliratok időhatárai egyezzenek. A többhangos narráció megáll, ha egy blokk nem fér el az engedélyezett időben.

```json
{"speakers":{"A":"voice-a.onnx","B":"voice-b.onnx"},"cues":["A","B","A"]}
```

## Megszakított munka folytatása

Egyszerű módban válaszd ki újra ugyanazt a videót és ugyanazt a még nem létező kimeneti fájlt. A program ellenőrzi a korábban elkészült lépéseket. A megszakított lépés elölről indul.

Ha a magyar narráció már elkészült, a program akkor is felhasználhatja újra, ha egyes mondatok eredeti nyelven maradtak. A hangot és a kihagyott időszakok listáját együtt ellenőrzi. Ha a korábbi ellenőrzési mappa már létezik, a jelentés mentéséhez válassz új mappanevet.

A kimenet mellett egy rejtett `.avd-` kezdetű mappában feliratok és hangfelvételek maradhatnak. Privát videóhoz válassz saját, nem megosztott mappát. Sikeres export után a program eltávolítja a felhasznált mentéseket. A régi mentések a videó vagy a modell változása után megmaradhatnak. Leállított alkalmazás mellett törölheted a már nem szükséges mentési mappát.

## Hosszú videók és fordítási jelzések

Ha a köztes WAV túl nagy lenne, oszd rövidebb részekre a videót. A határ a mintavételtől és a csatornaszámtól függ. A feliratvázlat külön is elkészíthető, ha a kisebb hangfájl elfér.

A lefedettség időt mér. A possible_reversed_switch jelzésnél hallgasd vissza, hogy a be- és kikapcsolási utasítás helyes-e. A program nem írja át a szöveget.
