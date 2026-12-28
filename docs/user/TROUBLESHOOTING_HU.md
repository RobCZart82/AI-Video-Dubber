# AI Video Dubber — Hibaelhárítás

[English guide](TROUBLESHOOTING_EN.md) · [Felhasználói kézikönyv](USER_MANUAL_HU.md)

## Nem érhető el a szinkronizálás gomb

A beépített motorú jelöltben válaszd az **AI-modellek előkészítése…**
lehetőséget, és várd meg a motor csatlakozását. Ha a gomb továbbra sem
érhető el, nézd meg az előkészítés eredményét és a Műszaki részleteket.

A mérnöki előzetesben a **Beállítások** alatt ellenőrizd a helyi motor
csatlakozását. A külső eszközök előkészítéséhez kövesd a
[helyi beállítási útmutatót](../development/DEVELOPER_GUIDE.md#session-only-connection-in-the-native-previews),
majd hozd létre a kapcsolatfájlt vagy csatlakoztasd a meglévő
local-runtime.json fájlt. Fogadd el a Beállításokat, újraindítás után pedig
csatlakoztasd ismét. Ellenőrizd a bemenetet és az új kimeneti útvonalat is.

## Sikertelen a modellek előkészítése

Nézd meg az **AI-modellek előkészítése…** részleteit, az internetkapcsolatot
és a szabad lemezterületet. A letöltés körülbelül 1 GB. A meglévő
modellfájlokat a program ellenőrzi, és nem írja felül. Sikertelen
ellenőrzésnél a [beállítási útmutató](../development/DEVELOPER_GUIDE.md)
alapján vizsgáld meg a modell helyét és a jegyzéket, mielőtt újrapróbálod.

## A program elutasítja a bemenetet vagy a kimenetet

Válassz mono vagy sztereó angol MP4-et. A hang induljon nulláról vagy a képpel együtt az első másodpercen belül (legfeljebb 1 ms eltéréssel).
Több hangsáv esetén válaszd ki a megfelelő angolt. A kép és a hang vége
legfeljebb egy másodperccel térhet el. Adj meg új kimeneti fájlnevet és
írható, elegendő szabad hellyel rendelkező mappát. Az eredeti videó megmarad.

## Leáll a feldolgozás, vagy nem folytatható

Nyisd meg a **Műszaki részleteket**, és jegyezd fel a hibás lépést és az
üzenetet. A leállítási kérés az aktuális lépés után lép életbe. Folytatáshoz
használd ugyanazt a forrást és a még nem létező kimeneti útvonalat. A kész
lépések csak egyező mentett bemenetek esetén használhatók újra. Változott
forrás vagy modell esetén a feldolgozás újraindulhat. A kimenet mellett
maradó mentések feliratot és hangot tartalmazhatnak. Tartsd őket privát
helyen, és a felesleges mappákat az alkalmazás bezárása után töröld.

## Angolul maradt vagy hiányzó beszéd

Nézd át a Műszaki részletek AVD_MISSED és AVD_ORIGINAL időpontjait. A
zenének jelölt részben is lehet beszéd. A túl hosszú magyar szöveg miatt
egyes szakaszok eredeti hangon maradhatnak. Hasonlítsd össze az eredeti
és a magyar hangsávot. Kézi feliratjavításhoz használd a
[kézikönyvben](USER_MANUAL_HU.md) ismertetett fejlesztői munkafolyamatot.
A Műszaki részletek `AVD_REVIEW` sorai ellenőrzendő fordítási jelzések,
amelyek helyes átfogalmazásra is figyelmeztethetnek.

## Megváltozik a zene vagy furcsa a hang

A szétválasztás halkíthatja vagy torzíthatja a zenét, és az új hang alatt
maradhat eredeti beszéd. Hallgasd meg az érintett részeket mindkét sávon.
Ellenőrizd a feliratok szakkifejezéseit és számait. A fejlesztői mód
ellenőrzött beszédmaszkot és háttérhangerő-beállítást is kínál. A kész
eredményt továbbra is hallgasd meg. Az egyidejű beszélőket a rendszer
nem kezeli megbízhatóan.

## Egy hosszú mondat angolul maradt

Válaszd ki a lektorált angol és magyar feliratot, majd a menüben a **Rövidített magyar felirat kiválasztása…** lehetőséget. Külön UTF-8 SRT-fájlba csak a rövidítendő magyar sorokat másold. Az időpontokat ezredmásodpercre pontosan hagyd meg, és csak a szöveget rövidítsd. Ellenőrizd a számokat, neveket és a tagadást.

A rövid változat csak akkor kerül sorra, ha a normál narráció nem fér el. Ha a rövidítés sem fér el, az eredeti hang marad. A **Rövidített felirat mellőzése** törli a kijelölést, a fájlt megtartja. Videó- vagy feliratpárváltás után válaszd ki újra.

## Hol látom, melyik mondatot olvasta fel a program?

A videó kiválasztása után nyisd meg a fogaskerék menüt, és válaszd a **Narrációs jelentés mentése szinkronizáláskor…** pontot. Adj meg új JSON-fájlnevet. A jelentés a sikeres szinkronizálás végén készül el. Meglévő fájlhoz válassz másik nevet. Videóváltáskor újra ki kell választanod a mentési helyet.

A `spoken` mező a beszédmotornak átadott szöveg. A `choice` értéke `reviewed` a kézzel rövidített, `compact` az automatikusan rövidített és `full` a teljes változatnál. Az `original_audio` az eredeti hangsáv megtartását jelzi. A jelentés privát szöveget tartalmazhat, tartsd helyben.


## Felirat szerkesztése feldolgozás közben

A futó munka a beolvasott feliratot használja. A későbbi módosításokat új indításkor veszi át. Ha az ellenőrzött szöveg vagy a védett szakaszok szövegfájlja megváltozik, a folytatás újraszámolhatja a korábbi lépéseket.
