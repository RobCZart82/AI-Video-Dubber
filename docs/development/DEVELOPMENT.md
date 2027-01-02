# AI Video Dubber — fejlesztési napló

[A béta aktuális ütemterve és elfogadási feltételei](BETA_ROADMAP_HU.md)

Élő dokumentum. A fejlesztés során minden érdemi változtatásnál rögzítsük a dátumot, a célt, a műszaki döntést és indokát, a javításokat, a teszteredményeket, a nyitott kérdéseket és a kapcsolódó PR-t. A tervezett funkciókat ne jelöljük késznek az ellenőrzés előtt.

## 2027. január 2. – AUDIT-05 · Pengetés a beszédmaszk végén (PR #257)

A #256 után a beszédjelölés 100 ms-os túlnyúlását vizsgáltuk. A szintetikus pengetés 16 és 48 kHz-en is halk maradt a 80. ms-nál. A dinamikus keverő most 100 ms-mal előbb kezdi a 60 ms-os visszaengedést, ha a narráció már elhallgatott és három egymást követő blokkban közös periódust talál. A tempókorlát és a kézi védelem változatlan.

A javítás után mindkét frekvencián az eredetivel egyezett az ellenfázisú sztereó PCM a 80. ms-tól a következő beszéd előtti 90. ms-ig. A hang előtti zaj halk maradt. Helyben 525 próbából 472 sikerült, 53 kimaradt. Nyitott a kitartott magánhangzók és a zajos akkordok meghallgatása, valamint az első 60 ms megítélése.

## 2027. január 2. – AUDIT-04 · Korábban induló eredeti beszéd

A Testing15 tapasztalatai alapján a dinamikus keverés a beszédablak kezdetéig előrehozza a halkítást, ha az első aktív magyar hang ugyanabban az ablakban, legfeljebb 200 ms késéssel indul. A hang nélküli és hosszú előszünetű ablakokra nem alkalmazza ezt a szabályt. A kézi védelem továbbra is elsőbbséget élvez.

A 160 ms késésű szintetikus próbában az első 80 ms relatív effektív szintje 98,43%-ról 15%-ra csökkent 16 és 48 kHz-en. A stabil szakasz 12,5% maradt. Mind a 31 célzott próba sikerült. A hibásan beszédnek jelölt hangszeres kezdet vizsgálata külön feladat (AUDIT-05).

## 2027. január 2. – AVD-049 és AVD-054 · Bétaütemterv és dokumentáció (PR #255)

A régi súgó és két útmutató eltért a #252 keverésétől. A dinamikus mód a teljes eredeti sáv 10–15%-át tartja meg, azonos effektív szintnél 12,5%-ot. A kézi interjúprofil, a motor és az 1,25× tempóhatár változatlan. Az [ütemterv](BETA_ROADMAP_HU.md) elkülöníti a beolvadt javításokat a még szükséges mérésektől. A #249 és #250 bejegyzése újra a januári sorrendben olvasható.

A régi állapotban a két új próba jelezte a hiányzó tervet és az eltérő értékeket. Javítás után mindkét dokumentációs próba, három dinamikus keverési teszt és a közös szintetikus próba sikerült. Nyitott az AVD-050 szakaszonkénti jelentése, majd az okbesorolás, a helyi modellpróba, a vakpróba és a fizikai telepítések ellenőrzése.

## 2027. január 2. – Kihagyott narráció és dinamikus háttér (PR #254)

A szintetikus DX7 és Volca FM2 próbában az egy másodperces középső mondathoz 1,40× tempó kellett volna. Az 1,25× korlát helyesen megakadályozta a narrációt, de a keverő maszkjából eltűnt az időablak. A mondat közepén a jel 8000 helyett csak 5504 volt (68,8%). A dinamikus keverő most megkapja a kihagyott ablakot is, így a meglévő 100 ms-os visszaállítást használja. A különválasztott háttér exportmaszkja továbbra is kihagyja ezt az ablakot.

A próba a beszédmotort helyettesítő PCM-mintákkal ellenőrzi a kiejtést, a felirat megőrzését és a keverést. Azonos jelszinteknél a narráció alatt 12,5%, a kihagyás közepén és a védett hangszeres szakaszon 100% maradt mindkét csatornán. Helyben 519 próbából 466 sikerült, 53 kimaradt, 0 hibázott. A valódi Whisper–OPUS–Piper lánc önálló eredménye és az átmenetek meghallgatása még nyitott.

## 2027. január 2. – Szintetizátorok magyar kiejtése (PR #253)

A DX7 és a Volca FM2 ismert toldalékos alakjai csak a narrációban kapnak magyar olvasatot. Az önálló FM2 többértelmű, ezért változatlan marad. A feliratok, fájlnevek és azonosítók megőrzését szintetikus példák ellenőrzik.

A javítás előtt hét kiejtési példa hibázott. A már kezelt neveket a lektorálási lista kihagyja, az ismeretlen típusok felismerését ezentúl a DX9 ellenőrzi. A teljes helyi futásban 518 próbából 465 sikerült, 53 kimaradt, 0 hibázott. Nyitott kérdés a valódi Piper-hang természetessége és a rövid időablakok lefedettsége az 1,25× korlát mellett.

## 2027. január 2. – Testing14 háttérkeverési célértékek (PR #252)

A Testing14 meghallgatási tapasztalata alapján a dinamikus eredeti hangsáv 10–15% között maradjon a magyar narráció alatt. A vezérlés középértéke 12,5%, és a sztereó csatornák közös gainje továbbra is megőrzi az eredeti teljes sávot a narrációs ablakokon kívül. A kimaradt narráció és a védett hangszeres szünetek logikája nem változott.

A regressziós próbák a 10%, 12,5% és 15% arányt, a sztereó ellenfázisú csatornákat, az átmeneteket és az exportált hangsávot ellenőrzik. A teljes helyi csomag 514 tesztjéből 461 sikerült, 53 kimaradt. A beolvasztás után a Core tests és a Native preview is sikerült. A valódi videós meghallgatás továbbra is helyi, privát munkafolyamat.

## 2027. január 2. – AUDIT-03B · Felcserélt tartományhatárok ([#251](https://github.com/RobCZart82/AI-Video-Dubber/pull/251))

A #250 utáni főági ellenőrzések sikerültek. Az integrációs próbában a „40 Hz-től 20 Hz-ig” és a „40-ről 20-ra” fordított tartomány jelzés nélkül maradt. Az állapotüzenet a korábban felismert esetben is elhagyta az eltérés okát. Most az angol from … to szerkezet számpárját hasonlítjuk össze a magyar ragokkal jelölt határokkal. A mondat más részén áthelyezett százalék önmagában nem vált ki sorrendhibát. A feldolgozás továbbítja az `order_mismatch` jelzést, a lektori ablak megnevezi a hibát. A szöveg és az 1,25× tempóhatár változatlan.

Öt hiányos jelzés és egy téves riasztás után mind a 31 fordítási teszt sikerült. A helyi csomagban 451 sikeres próba mellett 63 kimaradt. A PySide6 hiánya miatt a kibővített ablaktesztet a CI-ben kell ellenőrizni. A számmal ki nem írt határok és a szabad szórend továbbra is lektori kérdések.

A #252–254 megvalósította a Testing14 szintbeállítását, két típusnév kiejtését és a közös szintetikus próbát. A helyi modellmérés és a fizikai telepítési próba továbbra is nyitott.

## 2027. január 2. – AUDIT-03: sorrendérzékeny szám- és mértékegység-ellenőrzés (PR #250)

Az auditban a „Raise from 20 Hz to 40 Hz” → „Emeld 40 Hz-ről 20 Hz-re” fordítás azonos számkészlet miatt nem kapott figyelmeztetést. A fordításellenőrző most az azonos kifejezések sorrendjét is összeveti, és `order_mismatch` jelzést ad, ha a tartomány két végpontja felcserélődik. A javítás csak lektori figyelmeztetés, automatikusan nem írja át a fordítást, és a tempókorlátot nem módosítja.

**Regressziós próba:** új teszt ellenőrzi a Hz-tartomány megfordítását; a célzott fordítási tesztek mellett a PR beolvadt, a főági ellenőrzések sikerültek. **Nyitott kérdés:** összetett mondatoknál a végleges jelentés továbbra is emberi lektorálást igényel.

## 2027. január 2. – AUDIT-02: eredeti beszéd visszaállítása fallback-intervallumban (PR #249)

Az AUDIT-02 reprodukciója megmutatta, hogy amikor a magyar narráció egy részére a tempókorlát miatt fallback történik, a dinamikus háttérkeverő ugyan megkapta a forrásfeliratot, de a kimaradt intervallumok maszkját csak a leválasztott háttér exportlépésénél használta. Emiatt az eredeti angol beszéd a fallback-szakaszban is duckolva maradhatott. A javítás a fallbackből előállított remaining.srt maszkot mind a dinamikus háttérkeverés, mind az export lépésének átadja; a tempókorlát nem változott, és az eredeti hangsáv továbbra is megmarad.

**Regressziós próba:** a pipeline teszt most ellenőrzi, hogy a dinamikus keverő --speech-mask fájlja csak a magyarul lefedett (Újra.) cue-t tartalmazza, a fallbackolt (Szia.) cue-t nem. A #249 beolvadt. A #254 módosította ezt a megoldást. A dinamikus maszkban a kihagyott mondat időablaka megmarad `[original]` jelöléssel, a szeparált export maszkjából továbbra is kimarad. Mindkét #254 utáni főági ellenőrzés sikerült.

**Nyitott kérdés:** valódi Whisper–OPUS–Piper modellfutás és meghallgatás továbbra is külön, helyi médiaanyaggal szükséges.

## 2027. január 2. – AUDIT-01, időbélyeghiány az MP4 hangjában (PR #248)

Az ötmásodperces, szintetikus AAC-próbán egy másodpercnyi csomag eltávolítása után a metaadat 5 másodpercet mutatott. A régi 48 kHz-es dekódolás 4,011 másodpercre húzta össze az idősort. A felismert beszéd és a háttér így elcsúszhatott a képhez képest.

A dekódolás az időbélyegek szerint tesz csendet a hiány helyére. A felismerés, a dinamikus és a hagyományos háttér, a szeparáció bemenete, a beszélőazonosítás és a szünetek mérése közös dekódolót használ. A vakpróba kivágásai ugyanazt a szűrőt kapják. Ismert időtartamnál 50 ms vagy egy 1024 mintás keret közül a nagyobb eltérésig engedünk végkitöltést. Nagyobb eltérésnél a feldolgozás leáll. Az eredeti hangsáv másolása változatlan.

A 16 és 48 kHz-es dekódolás egyaránt 5,013 másodpercet adott a végkitöltéssel. A rés közepén csend, utána a megfelelő időpontban jel volt. A rövidebb képhatár, a késői narráció, a hibás hossz és a résből induló vakpróba külön tesztet kapott. A teljes helyi sorban 448 siker, 63 kihagyás és nulla hiba volt.

A #248 Linux-próbáján FFmpeg 8.0.1 mellett négy ellenőrzés jelzett hangot a várt csendben. A teszt most a kódolás után dobja el az AAC-csomagokat, és ffprobe segítségével a dekódolás előtt igazolja a rés helyét. A csend, a visszatérő hang és az időtartam követelménye változatlan. Helyben FFmpeg 7.1 mellett mind az öt célzott próba sikerült, a teljes sorban ismét 448 siker és 63 kihagyás volt.

Nyitott a többféle rögzítővel készült MP4-ek próbája. A hiányzó beszédet a javítás nem tudja visszaállítani. Az időtartam ellenőrzése a dekódolás után történik, a metaadat önmagában erre nem elég.

## 2027. január 2. – Béta előtti kódaudit és javítási sorrend

A #247 utáni audit három reprodukálható hibát jelzett. Elsőként a kihagyó MP4-időbélyegek miatt összecsúszó hangot javítjuk (AUDIT-01). Utána az eltérően tagolt feliratok között eredeti nyelven maradó beszéd visszaállítása következik (AUDIT-02), majd a felcserélt számértékek jelzése (AUDIT-03). Minden javításhoz külön regressziós próba tartozik. A végén közös integrációs ellenőrzés és helyi Whisper–OPUS–Piper próba szükséges. A telepítőpróba és a meghallgatás külön kiadási feltétel.

## 2027. január 2. – A feliratok vége és az üres időblokkok (PR #247)

A Testing10 mindkét külső feliratában voltak üres időblokkok. Az egyik fájlban csak üres blokk nyúlt túl a képen, a másikban az utolsó mondat is. A [fit-subtitles parancs](GUIDE_HU.md#külső-srt-javítása-a-videó-végén) új másolatot ír. A teljesen kívülre eső szöveget és a hibás idősort elutasítja. A lektorált bemenetek nem változnak automatikusan.

A közös végpontot az időben igazított kép és a kiválasztott hangsáv közül a korábbi adja. Az automatikus felismeréshez csak eddig készül hangminta, így a dekóder végkitöltése sem hosszabbítja meg a feliratot. A kép, az eredeti hangsáv, a keverés és az 1,25-szörös tempókorlát változatlan.

Helyben mind a 465 szöveges blokk tartalma és kezdete megmaradt. A két fájlból 13 és 26 üres blokk maradt ki. Egyetlen szöveges záróidő változott, 1760 ms-mal. Hét új regressziós próba védi a javítást. A teljes helyi futásban 443 siker, 63 kihagyás és nulla hiba volt. Privát média és átirat nem került a tárolóba.

Nyitott a javított másolat grafikus előnézete, a rövidített utolsó mondat meghallgatása és a hangszeres szünetek automatikus védelme. Az üres feliratblokk önmagában nem bizonyítja, hogy a szünetben nincs beszéd.

## 2027. január 2. – AVD-039, pengetés és fázisfordítás a gitárleckékben (PR #246)

A Testing10 és Testing13 lektorálásakor a pengetőből csákány, a húrból karakterlánc lett. A saját helyi fordító a pengetőt választásnak vagy csipesznek is fordította. A hangszedő fázisának megfordítását az angol felismerő az arc megfordításaként adta tovább.

A gitáros szótárban a pengetés mozdulata, a húr megnevezése és a tremolókar angol neve alapján javítjuk a magyar alakokat. A hangszedőre utaló fázisfordítást már fordítás előtt pontosítjuk. A kézi fordítás elsőbbsége és a tempókorlát változatlan. A vegyes témájú videók miatt a bányászatot, a választást, a programozást és a kisteherautót külön ellenpéldák védik.

A javítás előtt hét hibát reprodukáltunk. A teljes helyi tesztsorban 436 siker, 63 kihagyás és nulla hiba volt. A négy videóból kulcsszó szerint kiválasztott 38 egység közül 14-ben változott a helyi OPUS-MT kimenete. Hét pengetős, három üres húros, két tremolókaros és két fázisfordításos részletben javult a célkifejezés. Ez célzott összehasonlítás, teljes mondatokra vagy új videókra nem ad minőségi arányt.

A három félrehallott fázisfordításból kettőnél szerepelt hangszedő ugyanabban az egységben. A harmadikhoz a szomszédos mondat is kellene. Nyitott a félrehallott pengetőnév, a mondathatáron átívelő utalások, a felirat végének ellenőrzése és a rövid hangszeres példák automatikus védelme. A kézi referencia időzítése és keverése nem bizonyítja az önálló működést. Magánfelvétel, felirat és átirat nem került a tárolóba.

## 2027. január 1. – AVD-039, hangládák a gitáros jelútban (PR #245)

A Testing11 lektorálásakor a hangláda helyére taxi, sapka vagy rés került. Az angol felismerő a láda rövid nevét is eltévesztheti. Csak helyi jelúti támponttal és gitáros szövegben javítjuk a magyar alakokat. A tempókorlát változatlan.

A kézzel lektorált referencia 115 szakasza gyorsítás nélkül elfért. Az aktív beszéd alatti eredeti jelszint mediánja 12,5% volt. A kézi időzítés és a rövid szünetek külön kezelése miatt ez önmagában nem igazolja az automatikus változat minőségét.

A hét új pozitív próba a javítás előtt hibázott. Utána mind a 17 szótárteszt sikerült, beleértve a hétköznapi ellenpéldákat. A teljes helyi tesztsorban 433 siker és 63 kihagyás volt. A 63 korábbi felirategységen újrafuttatott szótár hét érintett egységből hatban javította a láda nevét. Egy önálló ládacsere-mondatból hiányzott az erősítőre utaló támpont, így kézi javítás maradt szükséges. A mérés csak a szóhasználatra vonatkozik.

Nyitott az effektmenük, a panoráma és a felhős keresés felismerése, valamint a zenei bemutatók határainak automatikus meghatározása és a meghallgatás. Privát média és átirat helyben maradt.

## 2027. január 1. – AVD-039, gitáros szaknyelv a Testing12 után (PR #244)

A négy lektorált videóban a felismerő összetévesztette a nyaki hangszedőt egy étellel. A fordító a potmétereket edényként, a hangkitartást létfenntartásként, a húrleszorítót húrfaként értelmezte. A kézi javítás célja az volt, hogy a hangszín, a hangerő és a lecsengés közötti különbség is megmaradjon.

A gitáros szótár csak helyi angol támponttal javítja az alkatrészeket, a hangkitartást és a Player sorozat egyes alakjait. Egytekercses hangszedő említésekor már fordítás előtt javítjuk a „snack pickup” felismerési hibát. A kézi fordítás elsőbbsége és a tempókorlát változatlan.

Nyolc hibás próbaesetet reprodukáltunk. A teljes helyi tesztsorban 431 siker, 63 kihagyás és nulla hiba volt. A [helyi összehasonlítás](TRANSLATION_EVAL.md) 30 kiválasztott részletből 20-ban mutatott eltérést. Ez nem minőségi százalék. A nyaki hangszedő egy hosszabb mondatban továbbra is tévesen többes számban szerepel. Privát hang, kép és átirat nem került a tárolóba.

Nyitott a márkanevek és a típusnevek feloldása, a számok és a hozzájuk tartozó mennyiségek együttes ellenőrzése, valamint a zenei részekre nyúló átiratok újrafelismerése. Az önálló szinkron minőségét külön meghallgatással kell ellenőrizni.

## 2027. január 1. – AVD-045/046, rövid szünetek a magyar beszédben (PR #243)

A Testing9 három lektorált változatát a felhasználó meghallgatta és jóváhagyta. Ezekben az aktív narráció alatt az eredeti jel mért mediánja 12,1–12,7% volt. A kézi keverésben bevált 28%-os szüneti plafont a [dinamikus keverő](AUDIO_PRESERVATION.md) csak folyamatos eredeti beszéd és két aktív narrációs rész között alkalmazza. A két másodperces határ óvatos első beállítás. A hosszabb szünetekben önálló forráshang is lehet.

Szintetikus sztereó próbában az egy és két másodperces szünetben 91,1%, illetve 100% volt a korábbi csúcs, most mindkettő 28%. A 26 célzott próba sikerült, beleértve a kézi védelmet, a lefordítatlan beszédet, a pengetést és az FFmpeg-exportot. A teljes helyi tesztsorban 427 siker, 63 kihagyás és nulla hiba volt.

Nyitott az automatikus változat vakpróbája új anyagokon, különösen a két másodperc körüli szüneteknél. A referencia kézi szöveg- és időzítésjavítást is kapott. A névkiejtést és a túl korán végződő mondatokat külön kell értékelni. Privát média és átirat nem került a tárolóba.

## 2026. december 30. – AVD-044/045, tartós hangok gyors visszakeverése (PR #242)

A beszéd után lassan visszatérő háttér a halk zajminták egymáshoz viszonyított szintjét is megváltoztathatta. A [keverő](AUDIO_PRESERVATION.md) ezért a két beszédidősor közös szünetében periodikus hangot keres. Találatkor a szünet elejétől gyorsabban visszaadja a sztereó eredetit. A beszéd alatti 10–20%-os szabály és a kézi védelem változatlan.

A javítás előtt a lecsengő pengetés és három különböző szintű búgás próbája hibázott. Hat új szintetikus teszttel helyben 424 siker, 63 kihagyás és nulla hiba volt. A helyi Fender-próbán a meglévő angol átirattal és a lektorált magyar narrációval, kézi védelem nélkül tíz vizsgálható szünetből négyben találtunk periodikus hangot. A neon és a három búgásminta belső mérési ablakában a kódolás előtti PCM egyezett az eredetivel. A narráció medián előnye 14,39 dB maradt.

Nyitott a következő videókon végzett vakpróba, a maszkból kimaradt beszéd téves felismerése, a közvetlenül induló pengetés első 60 ms-a és a nem periodikus bemutatók kezelése. A négy találat egyetlen felvételből származik. Magánfelvétel, átirat és egyedi időpont nem került a tárolóba.

## 2026. december 30. – AVD-045/046, dinamikus háttér az automatikus szinkronban (PR #241)

Az Eddie V2 esetében elfogadott 25% a Fender V2-ben túl hangosnak bizonyult. A Fender V3 változó csillapítása kedvezőbb visszajelzést kapott. Az új alapbeállítás ezért a narrációhoz és az eredetihez egyaránt igazodik. A cél 15%, a határok 10 és 20%. A [keverési leírás](AUDIO_PRESERVATION.md) tartalmazza az időállandókat. A [korábbi MRX út](GUIDE_HU.md) kapcsolóval választható. A kézi export és a tempókorlát változatlan.

A helyi Fender-próba ugyanazon narrációval, 400 ms-os ablakokban, −28 dBFS fölötti magyar és −32 dBFS fölötti eredeti jelnél készült. A magyar hang medián előnye 6,96-ról 14,39 dB-re nőtt. A 10 dB alatti ablakok aránya 78,8%-ról 9,0%-ra csökkent. A négy kézzel védett bemutató PCM-je egyezett az eredetivel. A mérést a kódolás előtt végeztük. Csak az összesítés került ide.

Az azonos szintű próba először túlzott csillapítást jelzett a mondatszéli csend miatt. A két sávot most azonos aktív időpontokban mérjük. A helyi futásban 418 próba sikerült, 63 kimaradt. A regresszió kiterjed a sztereó jelre, az átmenetekre, a védelemre, a régi módra és a kész AAC arányára. Nyitott az automatikus hangszerfelismerés, a grafikus finomhangolás és az új anyagokon végzett vakpróba. A mérésből a természetesség nem dönthető el.

## 2026. december 30. – AVD-041–043, beszédhatárok az interjúban (PR #240)

A [keverő](AUDIO_PRESERVATION.md) csatornánkénti effektív értéket mér, két egymást követő blokkot kér a belépéshez, majd alacsonyabb küszöbbel követi a szóvéget. Csak teljes blokkok igazolhatják az angol ablak átfedését. Külön visszaállítás védi a magyar hang nélküli megszólalást.

Az első öt új próba a javítás előtt hibázott. A javítás után mind a hét új eset sikerült. 48 kHz-en az 5009 és 5010 ms-os kezdésnél egyaránt 100% volt a korábbi háttér. A következő, lefordítatlan mondat fél másodpercénél 29,32% helyett 100%-ot mértünk. Az egyetlen kattanást tartalmazó narrációt az export elutasította. A teljes helyi futásban 412 siker, 63 kihagyás és nulla hiba volt.

A küszöbök és a gyors átmenetek természetessége új felvételeken meghallgatást igényel. A tisztán hangszeres belépéshez továbbra is az AVD-044–045 szükséges. A tempókorlát és az alapértelmezett export változatlan.

## 2026. december 30. – Interjúkeverési audit és javítási sorrend

A #239 után egyetlen impulzus tíz másodpercnyi eredeti hangot halkíthatott le. Az 5001 ms-nál végződő maszknál a narráció kezdetének 5009-ről 5010 ms-ra tolása a korábbi háttérszintet 37%-ról 100%-ra változtatta. Egy közvetlenül következő, fordítás nélkül maradt mondat első fél másodperce után is csak 29,32% maradt az eredetiből.

Elsőként az aktivitásérzékelést (AVD-041), az átfedésvizsgálatot (AVD-042) és a lefordítatlan beszéd védelmét (AVD-043) javítjuk. Ezután a hangszerbelépés felismerése (AVD-044), az adaptív visszakeverés (AVD-045), az automatikus folyamat (AVD-046), a grafikus felület (AVD-047) és új videók vakpróbája (AVD-048) következik.

## 2026. december 30. – Interjúkeverés a parancssori exportban (PR #239)

Az Eddie V2 első önállóan tesztelhető lépéseként a [kísérleti interjúmód](GUIDE_HU.md) a külön magyar WAV hangját követi. A beszéd idején 20–30% között választható az eredeti sztereó jel szintje. A felirat önmagában pontatlanul jelezte a magyar mondat végét, ezért az angol maszk csak az átfedő eredeti beszéd visszatérését korlátozza. Az alapértelmezett keverés, a grafikus felület és a tempókorlát változatlan.

Hat új szintetikus próba készült. A sztereó arány, a jobb oldali narráció, a megszakított visszaállás, a tört blokk, a hibás bemenetek és a tényleges MP4-export ellenőrzése sikerült. A dekódolt magyar sávban a két teszthang mért aránya a 0,25 ± 0,04 tartományba esett. A külön eredeti hangsáv kódolt adatai megegyeztek. Helyben 405 siker, 63 kihagyás és nulla hiba volt.

Nyitott a gitárbelépés felismerése, a gyors visszakeverés, a védett szakaszok kezelése és a vakpróba új videókon. A kísérlethez privát média nem került a tárolóba.

## 2026. december 30. – Testing4, Eddie V2 mint interjúreferencia (PR #238)

A felhasználó az újrakevert, lektorált interjút elfogadta. Az [önálló szinkron célja](BETA_ENGINE_HU.md) ennek a természetességét, érthetőségét és háttérarányát megközelíteni új videókon is. A Testing7 továbbra is összehasonlítási alap. A privát anyagok helyben maradnak.

A kézzel támogatott, 55 perc 21 másodperces próbában mind az 580 szakaszhoz készült hang. 41 felirat szövege változott, 113 szakaszban külön felolvasási alakot használtunk. A két csoport átfed. A legnagyobb tempószorzó 1,197 volt. A [keverési próba](AUDIO_PRESERVATION.md) után a magyar sáv hangossága −17,9 LUFS, valódi csúcsa −2,1 dBTP volt. A teljes dekódolás sikerült, a kép és a külön angol hangsáv kódolt adatai megegyeztek az eredetivel.

A változás a tervet és az értékelési módszert rögzíti. A helyi regresszióban a szinkronlabor, a zenei kiejtés és a vakpróba 21 tesztje sikerült. Ezek a meglévő működést ellenőrzik. Nyitott kérdés, hogy kézi időpontok és előre összeállított névlista nélkül megmarad-e az első pengetés, természetes-e a kiejtés, és mennyi utómunka kell az [új mintákon](AUDIO_REVIEW_TEMPLATE.md).

## 2026. december 29. – Helyi szinkronkísérletek mentése (PR #237)

A Testing3, Testing6–8 és a december 18-i összehasonlítás újrahasználható részei [külön fejlesztői példába](DUBBING_LAB_HU.md) kerültek. Az egyedi időpontok és magánfelvételek helyben maradtak. A külön kiejtési szöveg, a javított szavak időzítése, a háttér halkítása és a két változat hosszának összevetése így a béta működésének módosítása nélkül vizsgálható.

Nyolc új szintetikus próba sikerült, köztük a kétcsatornás háttér és az eredeti kép és hang megőrzése. A teljes helyi futásban 399 siker, 63 kihagyás és nulla hiba volt. Nyitott az automatikus időablak-választás és a meghallgatásos összevetés. A kísérleti értékek nem váltak gyári beállítássá.

## 2026. december 29. – AVD-026, a telepített béta kimeneti hangja (PR #236)

A helyes nyelvi címke és az eredeti sávok egyezése mellett is átmehetett néma, csonka vagy az angol sávot megismétlő magyar kimenet. A telepített alkalmazás videópróbájában most mindkét hangsávot végigdekódoljuk. A rövid beszédmintán legfeljebb 250 ms hosszkülönbséget engedünk a kódolási eltérések miatt. Két teljes, legalább 100-as effektív értékű 100 ms-os blokkot kérünk 16 bites PCM-ben, így egyetlen kattanás kevés. Az azonos dekódolt hangot elutasítjuk.

A néma, félhosszú és másolt sáv a javítás előtt átment, utána mindhárom fennakadt. A különböző teszthangokat tartalmazó videó végig sikeres volt. Helyben 391 teszt sikerült, 63 kimaradt. A küszöbök csak a próbára vonatkoznak. Háttérzaj, újrakódolt angol beszéd vagy hibás fordítás továbbra is átmehet. Nyitott a valódi macOS-es videópróba, a tiszta gépes teszt és a meghallgatás.

## 2026. december 29. – AVD-025, személynevek a magyar narrációban (PR #235)

A helyi gitáros próbákban a Knopfler név kiejtését kézzel kellett javítani. A teljes név és a vezetéknév külön is előfordul. Az önálló Mark többértelmű, ezért azt hagyjuk változatlanul.

A beszédmotor a „Mark Knopfler” nevet „Márk Nopfler” alakban kapja, a megjelenített felirat változatlan. Az ismert ragokat megtartjuk. Az ismeretlen neveket továbbra is jelezzük. Helyben visszahallgattuk az eredeti és a módosított szintetikus Imre-mondatot, valamint két ragos példát. A módosítás előtt hat teszteset hibázott, utána mind a 13 célzott teszt sikerült. A teljes helyi futásban 390 siker, 63 kihagyás, 0 hiba volt.

A Testing3 további nyitott kérdése, hogy az eredeti beszéd végét hogyan lehet a magyar felirattól függetlenül finomítani. A túl korai visszakeverésnél angol szóvég hallatszik, a túl későinél elvész az első pengetés. Külön hangpróba szükséges.

## 2026. december 29. – Testing6 és Testing7, fejlesztésre váró pontok (PR #234)

A felhasználó a Testing7 két lektorált szinkronját közel tökéletesnek értékelte. Ez a [motorfejlesztés](BETA_ENGINE_HU.md) hallható minőségi célja. A #233-as motor kézi szöveg-, időzítés-, kiejtés- és keverésjavítással mind a 36 + 96 szakaszt megtartotta. A legnagyobb gyorsítás videónként 1,11× és 1,18× volt. Az 1,25× korlát marad. Nyitott kérdés, mennyi kézi javítás hagyható el azonos minőség mellett.

A következő összehasonlító próbákban külön ellenőrizzük az alábbiakat.

- **AVD-030/031 – Beszéd zene közben.** Az ablakos átirat négy közbeszólást kihagyott, a folyamatos az éneket is beszédnek vette. A lektor kapjon időpontos eltéréslistát. Mind a négy megszólalás kerüljön elő, az ének maradjon eredeti.
- **AVD-025/039 – Nevek és szaknyelv.** A felirat őrizze meg a nevek és dalcímek írásmódját. A beszédhez külön kiejtést és magyar ragos mondatot is próbáljunk. Gitáros szövegben ellenőrizzük a bund, a húrszám és az akkord jelentését.
- **AVD-038 – Gitár a narráció alatt.** A Testing6 visszajelzése alapján a beszéd közben induló gitár túl halk volt. Csak az átfedésben próbáljunk enyhébb csillapítást. Meghallgatáskor külön értékeljük az első pengetést, a lecsengést és az áthallatszó angol beszédet.
- **AVD-033/034 – Ritmus.** Az ütemszámolásnál és a kétszer ismételt 5–4–6–4 húrsorrendnél mérjük az egyes számok kezdetét a pengetéshez képest. A teljes mondat időtartama elfedheti az elcsúszást.
- **AVD-040 – Párbeszéd.** A kérdezőt ugyanazon hang emelésével és gyorsításával különítettük el. Rövid, átfedő válaszokon próbáljunk két önálló hangot, külön állítható időzítéssel.

A privát minták helyben maradnak. A következő próbán rögzítsük a kézi beavatkozások számát és típusát is.

## 2026. december 28. – AVD-022 részpróba és AVD-027 beszédmotor-felület (PR #233)

A 3600 két másodperces ablakból álló [mérés](PIPELINE_BENCHMARK.md) megmutatta, hogy minden figyelmeztetés újra végigkereste a rövidítéseket. Az időrendben ellenőrzött ablakok végpontjai között most binárisan keresünk. Három helyi futás mediánja 834 ms-ról 302 ms-ra csökkent. 7200 jelzés és 3600 jelentéssor maradt. Száz további, változó elhelyezésű mintán az összes üzenet sorrendje és tartalma megegyezett.

A Piper külön adapterben marad, munkánként újrahasználható hanggal. A közös kimenet 48 kHz-es, monó, előjeles 16 bites PCM. Az időzítés, a rövidítési próbák és az 1,25× korlát a közös feldolgozóban maradnak. 107 célzott helyi teszt sikerült, köztük helyettesítő motorral a rövidített újrapróbálás és a hibás mintahossz elutasítása.

Nyitott a teljes videós idő- és memóriamérés, a második motor és a vakpróba. A feliratmérésből nem következtetünk a teljes szinkron sebességére vagy hangminőségére.

## 2026. december 28. – Első béta előtti motorfejlesztési ciklus

A [jóváhagyott ütemterv](BETA_ENGINE_HU.md) külön kezeli az első béta feltételeit és a 0.2.0, 0.3.0, 1.0.0 céljait. Az AVD-022 méréssel és az AVD-027 motorhatárral indulunk. A Piper Imre megmarad. Az új magyar hangról vakpróba és licencvizsgálat után döntünk. Kiadás nem indul.

## 2026. december 28. – AVD-019–021 · Javítások (PR #232)

- AVD-019. Az ellenőrzött, feliratonként feloldott modellútvonalakból készül a folytatási kulcs és a szintézis ideiglenes kiosztása. A megszakításos A → B → A próbán egyetlen A render készült, a folytatás ezt használta. Valódi többhangú meghallgatás még szükséges.
- AVD-020. A rövidítés számértékeit soronként a teljes magyar változathoz is hasonlítjuk. A 12 és 2 dB cseréje két jelzést adott, a változatlan kontroll egyet sem. A szándékos átrendezést lektor dönti el.
- AVD-021. Ha a jelentés neve export közben foglalttá válik, ugyanabban a mappában a név.recovered.json fájlba mentünk újraszintetizálás nélkül. Ha ez is foglalt, mindkét korábbi fájl érintetlen marad. A felület külön jelzi a jelentéshibát, a videó sikeres marad. Írhatatlan mappánál nincs automatikus mentés máshová.

48 pipeline- és 17 képernyő nélküli Qt-teszt sikerült helyben. A platformpróbák és az AVD-022–026 feladatai nyitottak.

## 2026. december 28. – Audit és javítási sorrend (5bf993a)

A szintetikus audit három hibát igazolt. A javítások induláskor nyitottak.

1. AVD-019. A kiosztás átírásakor a folytatás másik beszélő hangját veheti át. A gyorsítótár és a szintézis ugyanazt az ellenőrzött kiosztást használja. Próba megszakítással és A → B → A váltással.
2. AVD-020. Két rövidítés felcserélt 12 és 2 dB értékei egyetlen angol sor alatt észrevétlenek maradnak. A teljes magyar sorhoz is mérjük az eltérést, csak figyelmeztetéssel.
3. AVD-021. Az export alatt foglalttá váló jelentésnév miatt a kész videó is hibásnak látszik. A videó és a jelentés állapotát külön jelezzük, felülírás nélkül, új szintézis nélküli mentési lehetőséggel.

További vizsgálatok, nem igazolt hibák, tervezett sorrendben

- AVD-022. Hosszú videó teljesítményének mérése.
- AVD-024. Magyar beszéd érthetősége és természetessége meghallgatással.
- AVD-025. Műszaki kiejtési szótár bővítése a minták alapján.
- AVD-023. A mentett jelentés grafikus áttekintése.
- AVD-026. Tiszta Windows- és macOS-telepítési próba.

## 2026. december 28. – Feliratok és narrációs jelentés (fix/subtitle-snapshots)

A folytatáshoz az ellenőrzött szövegekből képezzük a kulcsot, így a szerkesztő későbbi mentése nem kapcsolhat régi hangot új szöveghez. A jelentés időrendben halad, és újra felhasználja a több soron átívelő forrásfeliratot. Két új regressziós próba ellenőrzi a mentés időzítését és a szomszédos időhatárokat. A futási eredmények a PR ellenőrzéseinél követhetők. Valós hosszú videós időmérés még szükséges.

## 2026. december 27. – AVD-018 · Jelentésmentés egyszerű módban (PR #230)

A #229 parancssori jelentését a fogaskerék menüből is lehet kérni. A privát szöveg miatt a mentés alapból ki van kapcsolva, videóváltáskor töröljük a cél kiválasztását. A meglévő fájlokat a kiválasztáskor és az indításkor ellenőrizzük, a feldolgozó kizárólag új fájlt nyit. A menü angol és magyar nyelvű.

114 helyi próba sikerült, köztük 17 képernyő nélküli Qt-teszt. Az új próba lefedi a fájlnév kiegészítését, a megszakított választást, a törlést, a forrásváltást, az időközben létrejött fájl védelmét és az indítási argumentumot. Nyitott a natív fájlválasztó kézi próbája és a felolvasott szöveg összevetése a hanggal.

## 2026. december 27. – AVD-015–018 · Narráció lektorálása (PR #229)

- AVD-015. Az időben illeszkedő rövidítéseket a teljes magyar szövegbe helyettesítve ellenőrizzük. A reviewed_short jelölés a választható változatra figyelmeztet, nem írja át a lektor munkáját. A 12 dB helyett 2 dB vagy 12 Hz próbája jelzést adott.
- AVD-016. A „must not” és „nem tilos” páros külön figyelmeztetést kap. Az összetett mondatok továbbra is kézi ellenőrzést igényelnek.
- AVD-017. A halkítás és hangosítás ellentétes irányát azonos szabályzónál jelezzük. A szabad átfogalmazások felismerése továbbra is korlátozott.
- AVD-018. Az egyhangú pipeline opcionális --narration-report lektor.json kapcsolója új helyi fájlban tárolja a forrást, a fordítást, a beszédmotornak átadott szöveget, a választás típusát, a tempót és a hosszakat 48 kHz-es mintákban. Eredeti hangnál a kihagyás okát menti. A jelentés privát, ne kerüljön a tárolóba. A fájl nem bizonyítja a kiejtés helyességét.

97 célzott helyi teszt sikerült (pipeline, translation_review, narration_tempo), köztük szimulált beszédgenerálás és jelentésmentés. A tempókorlát 1,25× maradt. Nyitott a valódi beszéd meghallgatása és a grafikus jelentésexport.

## 2026. december 27. – Rövidített magyar felirat az egyszerű módban

A #227 után a lektorált feliratpárhoz külön rövidített SRT választható. A kiválasztás és az indítás ellenőrzi a magyar időablakokat. A feldolgozó a beolvasott szöveg másolatát használja és annak tartalmát figyelembe veszi folytatáskor. A fájl kiválasztása önmagában nem cseréli le az elférő mondatokat. Többhangú munkánál az opció nem használható.

Helyben 72 teszt sikerült, a 16 Qt-teszt PySide6 hiányában kimaradt. A megszakításos próba ellenőrizte a változatlan narráció újrafelhasználását és módosítás után az újraszintetizálást. A két nyelvű hibaelhárításban szerepel az új menüpont.

## 2026. december 27. – Kézzel jóváhagyott rövid narráció időzítése

A #226 után a parancssori --reviewed-short mód is ugyanazt a tempóillesztést használja. Ha a szűrő a korlát alatti gyorsításnál túlfut, egyszer újrapróbáljuk a rövid változat eredeti mintáiból, újabb beszédgenerálás nélkül. Néma vagy hosszú eredménynél megmarad az eredeti hangsáv az adott időszakban. Az egyszerű mód továbbra sem olvas be külön rövidített feliratot.

98 célzott teszt sikerült. Valódi FFmpeg és szimulált Piper mellett a 9000 mintás elsődleges hang helyett a 6912 mintás alternatíva 1,236× gyorsítással 5819, majd 1,25× mellett 5601 mintát adott az 5760 mintás ablakban. A jelentés a sikeres tempót és az alternatíva eredeti hosszát rögzítette. Valódi beszéddel az érthetőséget külön kell vizsgálni.

## 2026. december 25. – Rövid narrációk időzítési túlfutása

A #225 után a védett szünetekkel futó adaptív narráció egy újabb próbát kap, ha az első tempószűrés a beállított korlát alatt is túl hosszú hangot ad. A második próbához az eredeti, gyorsítás előtti mintákat használjuk. A korlát és a szünetek változatlanok. Néma vagy hosszú eredménynél a meglévő tartalék megoldások következnek.

97 célzott teszt sikerült. Helyi FFmpeg-próba 48 kHz-es, 220 Hz-es szinuszjellel, szimulált Piper-kimenettel: a 6912 mintás jel 1,236× tempónál 5819 mintát adott az 5760 mintás ablakra, 1,25× mellett 5601 mintával elfért. A regressziós teszt a pontos határt, egyetlen minta túllépését, a néma eredményt és a következő mondat kezdését is ellenőrzi. Valós magyar beszéden a megmentett mondatok arányát és érthetőségét még mérni kell.

## 2026. december 24. – Hangszedőválasztás és hangerő a magyar szinkronban

A #224 után a gitáros oktatóvideók rövid utasításait vizsgáltuk. A zenei szövegkörnyezetben használt műszaki szótár külön kezeli a nyaki, középső és hídi hangszedő kiválasztását, a hangerőt és az erősítést. Az egyszerű utasításoknál a possible_wrong_pickup_position figyelmeztetés jelzi, ha másik hangszedő szerepel a magyar feliratban. A kézi fordítás elsőbbsége megmarad.

117 célzott helyi teszt sikerült. Az új próbák a három hangszedő mind a kilenc forrás–cél párosítását, két angol szórendet, a tagadást, a kérdéseket, a számszerű utasításokat és a kézi felülbírálást is ellenőrzik. A szabályok szöveges ellenőrzése nem méri a narráció természetességét vagy az időablakba illeszkedést.

## 2026. december 24. – Simább átmenet a beszédablakok határán

A #223 beolvasztása után az eredeti és a leválasztott háttér közötti lineáris átmenetet köbös görbére cseréltük. A 35 ms-os alapidő és a háttér csillapítása változatlan. Az átmenet két végén kisebb, középen nagyobb a meredekség. Az azonos jelek egységnyi összsúllyal keverednek a külön csillapítás előtt.

100 célzott teszt sikerült. Az 1 kHz-es, 30 000 egységnyi állandó szintkülönbségű próbán az első lépés 857 helyett 72 PCM-egység. A 48 kHz-es sztereó próbában az 1 ms-os szünet mind a 48 mintapárja változatlan maradt. Ez a korlátozó és az AAC-kódolás előtti eredmény. A valódi gitárlecsengés és a maradék angol beszéd hallás utáni összevetése nyitott.

## 2026. december 24. – Ismétlődő beszédrészletek felismerése

A #222 után a rövid, változatlanul ismételt hangrészleteknél elhagyható a Whisper újraindítása. Egy feldolgozáson belül legfeljebb 32, elsőre sikeresen felismert, legfeljebb 12 másodperces részletet tartunk memóriában. Csak azonos PCM esetén használjuk fel a szöveget, az időzítés mindig az új ablaké. A zenei és bizonytalan jelzések újrapróbálása változatlan. A naplóban a felhasznált korábbi szöveget a reused=true és attempts=0 értékek jelzik.

90 célzott teszt sikerült. A szimulált felismerő három ablakra kétszer indult, egyetlen eltérő minta is új hívást eredményezett. A teszt ellenőrzi a lefedettséget, a régi bejegyzések kiszorítását és a feldolgozások elkülönítését is. Valódi videón az időnyereség még nincs mérve.

## 2026. december 23. – Folytatás eredeti nyelven maradt szakaszokkal

A [#220](https://github.com/RobCZart82/AI-Video-Dubber/pull/220) mind az öt ellenőrzése sikerült, a javítások a főágra kerültek. A következő változtatás az egyszerű mód megszakított munkáit gyorsítja. A kész egyszólamú narrációt a részletes jelentéssel együtt mentjük akkor is, ha egyes mondatok nem fértek el. Folytatáskor a friss futással azonos kód építi fel a hangmaszkot, a kihagyási jelzéseket és a menthető jelentést. Sérült mentésnél továbbra is újra elkészül a narráció.

A 43 helyi feldolgozási és mentési teszt sikerült. Az új szimulált exporthiba után két futásban összesen egy beszédgenerálás és egy háttérleválasztás történt. A két maszk egyezett, az eredeti hang mindkét alkalommal 1000/2000 ms maradt. Valódi hosszú videón a gyorsulást még nem mértük. Frissült a fejlesztői útmutató és mindkét kézikönyv.

## 2026. december 23. – Az 08a4a96 auditjának első javítási köre

**0.1.10-dev, audit/windows-media-quality.** A cél a Windowsos beolvasás és a kiadás előtti ellenőrzések megbízhatósága. Az ffprobe JSON-ját bájtként olvassuk. Az Árvíztűrő 🎸 című MP4 CP1250 kódlappal, kikapcsolt Python UTF-8 módban is helyesen olvasható. A RIFF méretkorlátot formátumonként ellenőrizzük, hogy a hosszú anyagoknál a kisebb feliratvázlat továbbra is elkészülhessen.

Exportkor ellenőrizzük az egyetlen tényleges képsávot és a két hang alapértelmezett jelzőjét. A három másodperces jelpróba megőrizte az eredeti PCM-et a maszkon kívül. A rövid, fordított be/ki utasítások mindkét auditpéldája időbélyeges figyelmeztetést kapott. A kézi fordítási kulcs megőrzi a kérdőjelet és a szám előtti kettőspontot. A jelzés nem általános jelentésvizsgálat.

A Windows-útvonalak, a tesztfájl sorvége és az FFmpeg 9 mintakészítése javítva. Rögzített LF a kézikönyv szöveges bemenetein. Mindkét nyelvű kézikönyv, PDF, kiadási jegyzet és a fejlesztői útmutató frissült.

**Ellenőrzés.** Windows, Python 3.13.3, FFmpeg 9.0.2, Qt offscreen, az audit ideiglenesmappa-kezelésével. 425 tesztből 417 sikeres, 7 kihagyott, 1 sikertelen. A DesktopTests.test_export QProcess pipe hibát jelzett, a közvetlen export sikerült. Mindkét PDF ellenőrzése sikeres. Nyitott a fizikai Windows-próba, a teljes modelllánc, a hallgatási teszt, a párhuzamos folytatás és a háttérben végzett médiafelmérés. Helyi fejlesztői ág, PR még nincs.

## Hol tartunk 2026. december 20-án?

**0.1.10-dev · fejlesztői előzetes.** Az Apple Silicon és Windows x64 előzetes külön előkészített motorhoz csatlakozhat. Az opcionális kiadási jelölt a feldolgozót és a médiaeszközöket is tartalmazza; a modelleket első indításkor kell előkészíteni. A natív CI telepítési és indítási próbákat futtat. A teljes videós folyamat fizikai Windows gépen és a független meghallgatás még nyitott. A nyilvános béta időpontja nyitott.

A [0.1.8-dev auditja](https://github.com/RobCZart82/AI-Video-Dubber/tree/07723cbc8636acfb6bdbbff4e2d105613800b8e7) során 172 helyi teszt sikerült. A 14 másodperces Testing3-próbában az eredeti kép és az angol hangfolyam SHA-256 értéke egyezett, a magyar sáv lett az alapértelmezett. A megszakítás utáni folytatás is működött. A hosszú videók, a hallható áthallás és a teljes Windows-folyamat külön ellenőrzést igényelnek.

A [#81-es változtatás](https://github.com/RobCZart82/AI-Video-Dubber/pull/81) a 0.1.9-dev részeként megőrzi a zenei és műszaki szimbólumokat a kézi fordítási kulcsokban és az ellenőrzési jelzésekben, valamint pontosítja az egyszerű mód visszajelzését. A főág ezt a változatot tartalmazza. A tiszta telepítés, a teljes hosszú videós futás, a kézi meghallgatás és a Windows-folyamat továbbra is külön ellenőrzést igényel.

A [#84-es változtatás](https://github.com/RobCZart82/AI-Video-Dubber/pull/84) az AVD-008 részeként a folytatási mentést a Python, a Piper/Torch/Transformers csomagok és a helyi FFmpeg/Whisper/Piper eszközök verziójához köti. A PR zöld Core, macOS és Windows ellenőrzésekkel beolvadt a főágba. Célzott regressziós próba igazolja, hogy környezet-, bemenet- vagy hangsávváltáskor új feldolgozás indul, míg változatlan környezetben megmarad a folytatás.

A [#85-ös változtatás](https://github.com/RobCZart82/AI-Video-Dubber/pull/85) az AVD-001 első részét valósítja meg: megőrzi a VAD-ablakokat a folytatási mentésben, egyszer újrapróbálja az üres felismerést, és külön időbeli lefedettséget mutat felismert/észlelt, majd lefordított/felismert bontásban. A hiányzó ablakokat zenei vagy bizonytalan címkével és időponttal naplózza. A Core tesztek, valamint a macOS és Windows előnézet ellenőrzései zöldek, a PR beolvadt. Teljes valós anyagos meghallgatás és a hiányzó beszéd mérési mintája még szükséges.

A [#86-os változtatás](https://github.com/RobCZart82/AI-Video-Dubber/pull/86) az AVD-005 sikeres–sikertelen–sikeres hangpróba-sorozatát ellenőrzi. A hiba utáni állapot nem nyitja meg a régi mintát, az újabb siker pedig a friss WAV-ra állítja a gombot. A regressziós próba Core, macOS és Windows CI-n zöld lett; a PR beolvadt.

A [#87-es változtatás](https://github.com/RobCZart82/AI-Video-Dubber/pull/87) kézi beszédjelölés és a VAD kimenete összehasonlítására ad parancssori mérést: időbeli visszahívás, pontosság, F1, kihagyott és többlet időpontok. A PR minden CI-ellenőrzéssel zölden beolvadt; a privát hangmintán végzett mérés és meghallgatás még hátra van.

A [#88-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/88) a kiadási leltárhoz hozzáadja a helyi FFmpeg-, ffprobe- és Whisper-futtatható fájlok jelenlétét, verziókimenetét, méretét és SHA-256 ujjlenyomatát. A dokumentáció és célzott teszt is frissült; a Core, macOS és Windows CI-ellenőrzések zöldek, a PR beolvadt.

A [#89-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/89) az FFmpeg leltári adatát a `-buildconf` kimenetével bővíti, és külön jelzi a `--enable-nonfree` beállítást. Ezzel a kiadási útmutató kizárási feltétele ellenőrizhető; a Core, macOS és Windows CI zöld lett, a PR beolvadt.

A [#90-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/90) egységesítette a felhasználói felület, a telepítőcsomagok és a kézikönyvek verziójelzését a 0.1.10-dev állapottal. A névjegy verziószámára regressziós ellenőrzés készült; a Core, macOS és Windows CI zöld lett, a PR beolvadt.

A [#91-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/91) az előellenőrzésben összeveti a kijelölt hangsáv és a videó hosszát: egy másodpercnél nagyobb eltérésnél érthető hibával leáll, kisebb eltérésnél pedig a hosszabb sávval számol a tárhelybecslés. Az FFprobe hiányos stream-metaadata esetén a fájl hosszára támaszkodik. A Core, macOS és Windows CI zöld lett, a PR beolvadt.

A [#92-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/92) grafikus felületi regressziókkal ellenőrizte, hogy az alkalmazás mindkét sáv-sorrendben az egyetlen angol címkéjű hangsávot választja, hiányzó nyelvcímkéknél pedig a felhasználó által választott abszolút stream indexet adja tovább. Az első Core-futás a feldolgozás állapotában bezárt tesztablak figyelmeztető párbeszédénél akadt el; a teszt lezárás előtt tiszta állapotba állítja az ablakot. A javított Core, macOS és Windows CI zöld lett, a PR beolvadt.

A [#93-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/93) szintetikus, két hangsávos MP4-en ellenőrizte, hogy a megadott abszolút stream indexhez tartozó dekódolt PCM jut el a Whisper parancshoz. A két hangsáv PCM-je eltérő; a Core, macOS és Windows CI zöld lett, a PR beolvadt.

A [#94-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/94) az előellenőrzés hiányos FFprobe-metaadatainak visszaesési és hibaeseteit ellenőrizte: fájlszintű, majd képsáv-hossz használata, hiányzó hossz és érvénytelen stream index. A függőségi leltár keltezése is frissült; a Core, macOS és Windows CI zöld lett, a PR beolvadt.

A [#95-ös PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/95) valós FFmpeg/FFprobe által előállított két hangsávos MP4-en ellenőrizte a kijelölt stream indexet, csatornaszámot, nyelvcímkéket, hosszt és szabadhely-becslést. Az első Core-futásban a teszt a törölt ideiglenes fájl méretét kérte le; ezt javítottuk, majd a Core, macOS és Windows CI zöld lett és a PR beolvadt.

A [#96-os PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/96) csak ezt a naplóbejegyzést igazította a #95 végleges eredményéhez; Core, macOS és Windows CI-n zöld lett és beolvadt.

2026-12-17 — A [#98-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/98) a magyar és angol felhasználói kézikönyvben dokumentálja az előellenőrzés egy másodperces hangsáv–videó hossztűrését, a nagyobb eltérésnél történő leállást és a hosszabb sávon alapuló tárhelybecslést. A becslés közelítő jellegét is jelzi; Core, macOS és Windows CI zöld, beolvasztva.

2026-12-17 — A [#99-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/99) a kiadási leltárban rögzíti a telepített Python-csomagok licenc- és NOTICE-fájljainak jelenlétét, méretét és SHA-256 értékét. Hat célzott teszt sikerült; a helyi leltár hét csomagot és hét fájlt talált, leltárhibát nem jelzett. Core, macOS és Windows CI zöld, beolvasztva. Ez a vizsgált környezet bizonyítéka, nem azonosítja az installer tartalmát, és nem igazolja a terjesztési jogokat.

2026-12-17 — A kiadási leltár hibaállapotot ad az ismeretlen vagy üres Python-csomag licencmetaadatokra. A [#100-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/100) célzott próbával és dokumentációval rögzíti, hogy a hiányos metaadat ne maradjon észrevétlen; a metaadat megléte önmagában nem terjesztési engedély. Hét célzott teszt sikerült, a Core, macOS és Windows CI zöld, beolvasztva. A helyi leltár 7 csomagból 1-nél, a setuptools-nél `UNKNOWN` licencadatot talált, ezért 1-es kilépési kódot ad; ezt kiadás előtt kézzel kell tisztázni.

2026-12-17 — A kiadási leltár `--bundle` kapcsolója egy kibontott telepítő-előkészítő mappa fájljairól relatív útvonalas méret- és SHA-256 jegyzéket készít. Kilenc célzott teszt sikerült; a Core, macOS és Windows CI zöld, beolvasztva. A [#101-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/101) dokumentálja, hogy ez a staging tartalmát azonosítja, de önmagában nem igazolja a telepített alkalmazást vagy a licenceket; natív `.pkg`/`.exe` csomagokat előbb ki kell bontani.

2026-12-17 — A függőségi leltár Imre-hivatkozásai a változó `main` helyett az eszközmanifestben rögzített `7e394cbe8861b97c4b4bccbae60f2ce57dcd916f` modellkártyára mutatnak. A [#102-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/102) CI-ellenőrzései zöldek, beolvadt; megőrzi a pontosan felülvizsgálandó állítást. A súlyok terjeszthetősége továbbra sem igazolt.

2026-12-17 — A [#103-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/103) a #98–#102 PR-ok naplóbejegyzéseihez hozzáadja a beolvasztás és a zöld CI eredményét, a helyi ellenőrzéseket és a nyitott kiadási korlátokat.

2026-12-17 — A kiadási kapuk táblázata elválasztja a beolvasztott kódot és CI-bizonyítékot a még nyitott valós videós, natív telepítési, licenc- és kézikönyv-ellenőrzésektől. A [#104-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/104) Core, macOS és Windows CI-n zöld lett és beolvadt; nem jelöli késznek a kiadást.

2026-12-17 — A Windows x64 előnézeti csomag is tartalmazza a helyi motorkapcsolathoz szükséges worker forrásokat; a motorleltár és az ffprobe-kiválasztás `.exe` végű eszközöket kezel. Mindkét kézikönyv és a fejlesztői útmutató pontosítja a külön előkészített Windows-motor csatlakozását. Három helyi motorpróba sikerült; a nyolc Qt-felületpróba Qt hiányában kimaradt. A [#105-ös PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/105) Core, macOS és Windows CI-n zöld lett és beolvadt; valós Windows videós folyamat még nincs igazolva.

2026-12-17 — A magyar repository-áttekintő és technikai útmutató is leírja a Windows x64 előzetes új helyimotor-kapcsolatát és annak `.exe` útvonalait. A [#106-os PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/106) Core, macOS és Windows CI-n zöld lett és beolvadt; a fizikai Windows-integrációs próba nyitott.

2026-12-17 — A [#107-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/107) kiegészíti a #104–#106 naplóbejegyzéseit a zöld CI és a beolvasztás tényleges eredményével.

2026-12-17 — Helyi motor nélkül az előzetesben látható az **AI-modellek előkészítése…** gomb; csatlakozáskor eltűnik. Így a rögzített modellcsomag és MRX forrás az eredeti helyükről, ellenőrzéssel letölthető. Három helyi motorpróba sikerült, a nyolc felületpróba Qt hiányában kimaradt. Az első Core CI a régi, rejtett gombot váró előnézeti teszt miatt piros lett; a teszt az új láthatósági állapotot ellenőrzi. A [#108-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/108) mindkét kézikönyvet és a fejlesztői útmutatót frissíti; a Python-környezet és médiaeszközök telepítése továbbra is külső lépés.

2026-12-17 — A Windows `local-runtime.json` teljes sémáját és egy másolható példát hozzáadtuk a magyar és angol technikai útmutatóhoz. A [#109-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/109) különválasztja a modellen belüli előkészítő gombot a külső Python-környezet és eszközök telepítésétől; a fizikai Windows-próba továbbra is nyitott.

2026-12-17 — A natív előzetes build kibontott alkalmazásleltárt készít, a macOS PKG és Windows EXE mellé SHA-256 fájl kerül. A [#110-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/110) ezeket az előnézeti bizonyítékokat a CI-artifactokban teszi elérhetővé; nem igazolja a komponensek licenceit vagy a terjesztési jogokat.

2026-12-17 — A macOS natív CI most a becsomagolt PKG-t is telepíti, ellenőrzi a telepítő nyugtáját és a telepített alkalmazás indítását, majd eltávolítja a próbatelepítést. A Windows telepítés utáni indítási próbája már korábban bekerült. A [#111-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/111) Core, macOS és Windows CI-ellenőrzései zöldek, beolvasztható; ez továbbra sem helyettesíti a tiszta fizikai gépen végzett videós próbát.

2026-12-17 — A Windows natív CI a telepítés és indítás után csendes eltávolítást futtat, majd ellenőrzi, hogy az alkalmazás futtatható fájlja eltűnt. Ezzel az előnézeti telepítő eltávolítási útvonala is automatikusan ellenőrizhető; a teljes motor fizikai gépes telepítése, frissítése és offline újrafuttatása továbbra is nyitott. A [#112-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/112) Core, macOS és Windows CI-ellenőrzései zöldek, beolvasztható.

2026-12-17 — Egy helyi, 7,5 perces gitáros oktatóvideón kézzel felülvizsgált CLI-próba készült; a bemenetet és a kimenetet nem másoltuk a repository-ba. Az ASR 41/44 VAD-ablakot adott vissza, a három kihagyott ablakot zenének jelölte. A javított beszédmaszk és magyar szöveg időzítési ellenőrzése 100%-os lefedést és 0 ms-on kívüli célszöveget adott. A hangszeres szünetek védve maradtak, beszéd alatt MRX háttér −6 dB-lel szólt; a kimeneti H.264 képsáv és eredeti AAC hangsáv SHA-256 értéke egyezett a bemenettel. Ez kézi CLI-folyamat, nem Simple Mode vagy tiszta telepítés igazolása. A teljes meghallgatás még hátravan; beszéd alatti szeparációs műtermék és rövid, kimaradt angol beszéd lehetséges. A dokumentációs változtatást a [#113-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/113) tartalmazza; az ellenőrzések futnak.

2026-12-17 — A P0 minőségi kapukhoz reprodukálható mérési rend készült: jogtisztán használható minták, vak A/B meghallgatás, kritikus fordítási hibák külön rögzítése és a teljes futás hardver-, modell-, idő- és tárhelyadatainak naplózása. A cél, hogy a CI-eredmény ne legyen összetévesztve a hallható minőség vagy a tiszta gépes folyamat bizonyítékával. A fejlécben elavult platformállapotot is frissítettük: már mindkét előzetes helyi motort csatlakoztat, de a telepítőn kívüli függőségek és a Windows fizikai gépes videópróba nyitottak. A dokumentációs változtatás a [#114-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/114) részeként, minden CI-ellenőrzéssel zölden beolvadt az `1ec7545` commitban.

2026-12-17 — A referenciaalapú hangminőség-mérő külön eredményt ad a bal és jobb csatornára is, így az összesített érték nem rejti el az egyik oldal torzulását. A fejlesztői útmutató és a hangmegőrzési terv a mezők jelentését és korlátait is leírja. A sztereó tesztadat javítása után mind az 5 hangminőség-teszt és a Python-fordítás sikerült, a whitespace-ellenőrzés tiszta. A [#115-ös PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/115) Core, macOS és Windows CI-ellenőrzései zöldek, beolvadt az `7475ec8` commitban. Valós, ismert sávú referencia és kézi meghallgatás továbbra is szükséges.

2026-12-17 — A referenciaalapú hangminőség-mérő opcionális tiszta beszédsávval külön becsüli, hogy a kevert bemenet beszédkomponenséből mennyi vetül a háttérbecslésre; a teljes háttérhiba továbbra is külön marad. A mutató csatornánként is megjelenik, kizárólag mintapontosan igazított, kontrollált sávokon értelmezhető, és nem mér beszédérthetőséget. Hét célzott teszt sikerült Python 3.9.6 alatt; a CLI súgója és fordítása, valamint a whitespace-ellenőrzés rendben. Valós forrás-szétválasztott mintán és kézi meghallgatással még ellenőrizendő. A [#116-os PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/116) mindhárom CI-ellenőrzéssel zölden beolvadt az `1ac6c90` commitban.

2026-12-17 — A kiadási kapuk táblázata jelzi az új offline hangmérő képességeit és azt a korlátot, hogy valós, szétválasztott referenciaanyagon még nincs eredmény. Így a kód eszközének megléte nem számít minőségi igazolásnak. Dokumentációs pontosítás; programteszt nem szükséges, `git diff --check` sikeres. A [#117-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/117) minden CI-ellenőrzéssel zölden beolvadt az `1861c36` commitban.

2026-12-17 — A hangminőség-mérő a felülvizsgált SRT-beszédablakokhoz külön, csatornánkénti beszédmaradék-vetületet is ad. Ez segít, hogy egy rövid rossz szakaszt ne fedjen el a teljes videó átlaga. Az ablakméréshez pontosan igazított beszédreferencia szükséges; ez továbbra sem hallásminőségi vagy érthetőségi mérce. A kezdeti CLI-próba a tesztben hiányzó útvonalattribútumot jelezte; javítás után 10 célzott teszt, fordítás, CLI-súgó és `git diff --check` sikeres Python 3.9.6 alatt. Valós hangmintás vizsgálat nyitott. A [#118-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/118) minden CI-ellenőrzéssel zölden beolvadt a `0893b20` commitban.

2026-12-17 — Készült egy kitölthető, vak A/B hangértékelő lap az első béta minőségi próbáihoz. Rögzíti a jogtisztaságot, mintát és futási környezetet, az A/B sorrend elrejtését, az időponttal jelölt hallásészleléseket, a kritikus fordítási hibákat és a megmaradt korlátokat. A súlyos hibát külön kezeli, nem átlagolja el; a privát hang és kitöltött lap a repository-n kívül marad. Dokumentációs változtatás; `git diff --check` sikeres, programteszt nem alkalmazható. Valós értékelés még nem készült. A [#119-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/119) minden CI-ellenőrzéssel zölden beolvadt az `f98083c` commitban.

2026-12-17 — A vak A/B értékelőlap bekerült a főágba. A kiadási hangminőségi kapu továbbra is nyitott: szükséges legalább egy jogtisztán használható, felülvizsgált valós mintán elvégzett és időpontokkal dokumentált emberi értékelés; a kiértékelőlap önmagában nem minőségi bizonyíték. Eddig ilyen értékelés nem készült, a magánmédia nem került a repository-ba. A [#120-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/120) minden ellenőrzése zölden beolvadt a `3ff7801` commitban; a naplóállapotot a [#121-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/121) frissítette, amely zöld CI-vel beolvadt az `e2119a9` commitban.

2026-12-18 — Elkészült a tiszta platformtelepítési és teljes videós folyamat kitölthető értékelőlapja. Külön követi az installert, helyi motort, modelleket, offline futást, teljes videót, hibautakat, frissítést és eltávolítást, miközben kizárja a privát média és helyi útvonalak repository-ba másolását. A lap folyamatellenőrző eszköz, nem futási bizonyíték; valódi macOS és Windows teszt még nincs rögzítve. A [#122-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/122) minden ellenőrzése zöld lett és beolvadt a `b6250a1` commitban.

2026-12-18 — Áttekintettük a javasolt tervet: a valós hangminőségi A/B, a hosszú videók erőforrásmérése, a fordítási vakértékelés és a tiszta platformpróba már szerepel a P0 tervben és az értékelőlapokban. Új, hasznos kiegészítésként a béta utáni tervbe került a feldolgozási idő és memóriaigény előzetes becslésének vizsgálata, kizárólag mért, platform- és modellfüggő adatok alapján; ez nem P0 kiadási feltétel, és bizonytalan becslésnél nem ígérünk számszerű értéket. A #122 naplósorának elavult PR-állapotát is javítottuk. A dokumentációs változtatás alkalmazástesztet nem igényelt; a [#123-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/123) minden ellenőrzése zöld lett és beolvadt az `ec32b97` commitban. Ennek naplófrissítése a [#124-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/124) minden ellenőrzésének zöld eredményével beolvadt a `0b3092f` commitban. A [#125-ös PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/125) minden CI-ellenőrzése zöld lett és beolvadt a `78aa8f6` commitban; a napló frissítése a [#126-os PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/126) minden ellenőrzésének zöld eredményével beolvadt a `ddbbe1d` commitban. A merge-ről szóló naplófrissítést a [#127-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/127) tartalmazza.

2026-12-18 — A #127 PR zöld CI-vel beolvadt az `a4d6e38` commitban. A teljes videós P0 próbához opcionális parancssori erőforrásmérő készült: a valódi pipeline futásidejét és lépéseit, a folyamatfa mintavételezett RSS-ét és a kimeneti kötet szabad helyét JSON-ba írja. Hiba és megszakítás esetén is megőrzi az állapotot; meglévő jelentést nem ír felül. Hét célzott teszt és a súgó sikerült macOS-en, a folyamatfa méréséhez a helyi folyamatlistához való hozzáférés kellett. A mintavétel kihagyhat csúcsokat, a megosztott memória többször számíthat, a kötetet más folyamatok is használhatják. Valós teljes videós vagy Windows-próba és emberi hangértékelés még nem történt ezzel az eszközzel.

Az erőforrásmérő és a hozzá tartozó próba, valamint útmutató a [#128-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/128) része.

2026-12-18 — A [#128-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/128) zöld CI-vel beolvadt az `5e2f882` commitban. Az új mérő egy helyi, korábban megadott videón a feldolgozás előtt hibát jelzett, mert az első képkocka 40 ms-nál indult, a hang pedig nullánál. A [#129-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/129) előellenőrzése most legfeljebb egy másodperces képkocka-kezdést enged, a hang továbbra is nulláról indul. A sávok végét hasonlítja össze, az export időtartama figyelembe veszi a kép kezdetét. Negyven kapcsolódó teszt sikerült, köztük a késleltetett képet tartalmazó valódi FFmpeg export és az eredeti kép/hang bitazonossága. A kézikönyvek is frissültek.

Az ismételt teljes, automatikus helyi futás 191,214 s alatt elkészült egy 451,8 s-os videón. A mintavételezett folyamatfa RSS-összeg csúcsa 1 767 948 288 bájt volt, egy folyamatolvasási hibával. A kötet szabad helyének mintavételezett csökkenése 503 963 648 bájt volt, más folyamatok írásai is számíthatnak. A kép és az eredeti angol hangsáv kódolt adata egyezett, a sztereó magyar sáv lett az alapértelmezett. A felismert/észlelt idő 91,1%, a lefordított/felismert idő 100%; három észlelt ablak zene címkét kapott, 15 időszak eredeti hangon maradt. Ezek ellenőrzendő részek. A fordítás jelentése, a hang hallható minősége és a Windows-folyamat továbbra nincs igazolva. A média és a részletes helyi napló nem került a repository-ba.

A kész magyar AAC sáv FFmpeg EBU R128 mérése −16,0 LUFS integrált hangosságot és +0,1 dBFS valódi csúcsszintet jelzett. A kódolás utáni csúcs alapján a kimeneti tartalék további vizsgálatot igényel. A mérés egyetlen anyagra vonatkozik.

2026-12-18 — A #129 PR zöld CI-vel beolvadt a `29291e9` commitban. A végső keverés mintaszintű csúcshatárát 0,95-ről 0,85-re állítottuk, hogy az AAC kódolásnak maradjon tartaléka. Ez a magas zenei csúcsokat beszédmentes részen is érintheti, ezért meghallgatás szükséges. A valódi AAC exporton végzett regressziós próba a régi beállítással hibát jelzett, az újjal sikerült. A 25 kapcsolódó próba zöld lett.

Ugyanazon helyi videó teljes újrafutása 185,779 s alatt elkészült. A magyar AAC sáv mért hangossága −16,1 LUFS, valódi csúcsa −1,0 dBFS lett a korábbi +0,1 dBFS után. Az eredeti kép és hang kódolt adata ismét egyezett. A szöveges átnézés szakterminológiai hibákat talált, például a hangnem, a hammer-on, a shuffle és a kettősfogás fordításában. A 15 eredeti hangon maradt rész és a felismert szöveg is ellenőrzendő. A hang hallható minősége és a fordítás teljes jelentéshűsége továbbra nincs igazolva.

A csúcshatár módosítása és a mérési eredmény a [#130-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/130) része.

A szótár javítása és a szöveges próba a [#131-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/131) része.

2026-12-18 — A #130 PR zöld CI-vel beolvadt az `e3d4934` commitban. A helyi videó szöveges átnézése után a gitáros szótár felismeri és javítja néhány jellegzetes félrefordítását a hangnemnek, hammer-onnak, kettősfogásnak, bundnak és shuffle ritmusnak. A javítás a forráskifejezéshez és a gitáros környezethez kötött. Huszonöt kapcsolódó próba sikerült, a valódi átiraton a fordítást megismételtük. Az átirat hibái, a mondatok teljes jelentéshűsége és a hallható minőség továbbra is ellenőrzendők.

2026-12-18 — A #131 PR zöld CI-vel beolvadt az `a56eda9` commitban. A [#132-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/132) helyi parancssori feldolgozása és mérője opcionálisan lektorált angol és magyar SRT-párt fogad. A két fájl időbeli lefedésének pontosan egyeznie kell, a beszédablakoknak a kiválasztott hangsávon belül kell maradniuk. A gépi átírás és fordítás kimarad, az időzítésvizsgálat, narráció, szeparáció és export megmarad. A módosított feliratok érvénytelenítik a folytatási mentést. Az útmutató bemutatja a feliratok előkészítését és használatát.

235 helyi tesztből 212 sikerült, 23 Qt/asztali függőség hiányában kimaradt. A Python-fordítás és a whitespace-ellenőrzés sikerült. Egy 451,8 s-os helyi gitáros videó lektorált változata 137,334 s alatt elkészült, eredeti hangra visszaeső ablak nélkül. A kép és az eredeti hangsáv kódolt adata egyezett, a sztereó magyar AAC lett az alapértelmezett. Az EBU R128 mérés −16,1 LUFS hangosságot és −1,1 dBFS valódi csúcsot jelzett. Húsz, feliratok közötti részletben a dekódolt magyar és eredeti hang korrelációja 0,9982–0,9999, szintkülönbsége −0,35 és −0,01 dB közé esett. A mintavétel nem igazolja a teljes hangminőséget vagy a beszéd alatti hangszer megőrzését. A fordítás, a beszédhatárok, a hangzás kézi meghallgatása és a Windows-folyamat továbbra is ellenőrzendő. A privát média és felirat a repository-n kívül maradt.

2026-12-18 — A #132 PR minden Core, macOS és Windows ellenőrzéssel zölden beolvadt a `cd311d1` commitban. A [#133-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/133) fordításellenőrzője időablakonként jelzi a lehetséges hiányzó vagy hozzáadott tagadást. Az angol összevonásokat, a gyakori magyar tagadó alakokat és néhány nem tagadó szerkezetet külön kezeli. A jelzés kézi felülvizsgálatra szolgál, a feliratokat és a kilépési állapotot nem módosítja.

A célzott próbák ellenőrzik a két irányt, a tagmondatok elkülönítését és a parancssori működést. A teljes helyi futás 238 tesztjéből 215 sikerült, 23 Qt/asztali függőség hiányában kimaradt. A Python-fordítás és a whitespace-ellenőrzés sikerült. A korábbi helyi gitáros mintán egy megerősítő „nem?” kérdőcímkét külön kezeltünk. A „nincs hosszú körmöm” jelentését a „rövid a körmöm” átfogalmazás miatt továbbra is tévesen jelezheti. A kézi jelentésellenőrzés és a hangminőség meghallgatása nyitott.

2026-12-18 — A #133 PR minden Core, macOS és Windows ellenőrzéssel zölden beolvadt a `0b8fe53` commitban. A [#134-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/134) egyszerű módja megőrzi a sikertelen beszédfelismerési ablakok jelzéseit a gördülő naplótól függetlenül. Befejezéskor vagy hibánál az állapotsor megmutatja a darabszámot és az első időpontot, a teljes `AVD_MISSED` lista a műszaki részletek végére kerül. A `music` címke mellett is lehet beszéd, ezért az érintett részek ellenőrizendők. Mindkét kézikönyv és a fejlesztői útmutató frissült.

A helyi Qt-környezettel mind a 240 teszt sikerült, köztük 510 felismerési figyelmeztetés, naplóforgatás, eredeti hangra visszaesés és sikertelen feldolgozás próbája. A Python-fordítás és a whitespace-ellenőrzés sikerült. A valódi videók felismerési pontossága és a hang hallható minősége továbbra is kézi ellenőrzést igényel.

2026-12-18 — A #134 PR minden Core, macOS és Windows ellenőrzéssel zölden beolvadt a `9b58a3f` commitban. Elkészült az angol és magyar kézikönyv külön, előzetes PDF-je. A Markdown-forrásból készülő PDF-ek a tiszta Simple Mode ablak nyelvenkénti képernyőképét, kattintható hivatkozásokat, oldalszámot és a beágyazott betűkészlet licencértesítését tartalmazzák. A forráslenyomat ellenőrzése a CI része. A kézikönyvek és a főoldalak hivatkozásai frissültek. A módosítások a [#135-ös PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/135) részei.

A helyi Qt-ablakokat és mindkét PDF minden oldalát renderelve átnéztük. A 242 helyi tesztből 241 sikerült, egy folyamatfelsorolást igénylő próba a környezet korlátja miatt kimaradt. A PDF-ek ismételt előállítása és az elavult forrás felismerése is ellenőrzött. A képernyőképek üres fejlesztői nézetből készültek; natív telepítési képek, teljes platformos útmutató, kiadási jegyzetek és végső kézikönyv-felülvizsgálat még szükségesek. Nyilvános kiadás nem történt.

2026-12-18 — A #135 PR minden Core, macOS és Windows ellenőrzéssel zölden beolvadt a `b2c95e5` commitban. Elkészült az angol és magyar béta kiadási jegyzet tervezete és a külön hibaelhárítási útmutató. Az útmutató a motor csatlakoztatását, a modell-előkészítést, a bemenetet, a megszakítást és folytatást, valamint a hiányzó beszéd és a zenei részek ellenőrzését tárgyalja. A kézikönyvek és a PDF-ek hivatkozásai frissültek. A módosítások a [#136-os PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/136) részei.

A kiadási jegyzetek a tervezett verziót és a jelenlegi korlátokat jelzik. A végleges csomagneveket, ellenőrzőösszegeket és platformeredményeket publikálás előtt kell egyeztetni. A teljes Windows-videófolyamat fizikai próbája és a végső kézikönyv-felülvizsgálat továbbra is nyitott.

2026-12-18 — A #136 PR minden Core, macOS és Windows ellenőrzéssel zölden beolvadt az `e016ca6` commitban. Elkészült a Git-commitból ismételhető forrás-ZIP és SHA-256 kísérőfájl előállítása. A csomag belső jegyzéke a commitot és a fájlok méretét, módját, hash-ét rögzíti. A kiadási mód egyező címkét követel; a helyi, nem verziózott modellek és médiafájlok nem kerülnek a csomagba. A módosítások a [#137-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/137) részei. A CI egy próbaarchívumot is előállít és ellenőriz.

A célzott próbák az ismételhetőséget, címkeegyezést, felülírás megakadályozását és sérült tartalom felismerését ellenőrzik. A forráscsomag nem tartalmazza a külső modelleket és nem igazolja azok terjesztési jogát. A végleges csomagokat a tényleges kiadási címkéről kell elkészíteni és ellenőrizni.

2026-12-18 — A #137 PR minden Core, macOS és Windows ellenőrzéssel zölden beolvadt az `5726b0b` commitban. Az előzetes Beállítások ablakába vezetett kapcsolatfájl-létrehozás került. A felhasználó kiválaszthatja a Python futtatható fájlt, a modell- és MRX-mappát, valamint a négy eszköz mappáit. Közös eszközmappa esetén a többi mező automatikusan kitöltődik. A program ellenőrzi az útvonalakat, meglévő fájlt nem ír felül, a kapcsolat pedig a Beállítások elfogadásakor lép életbe. Az útmutatók és a PDF-ek frissültek. A módosítások a [#138-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/138) részei.

A 254 helyi tesztből 253 sikerült, egy folyamatfelsorolást igénylő próba kimaradt. A célzott próbák ellenőrzik a létrehozást, a hiányos útvonalakat, a felülírás elutasítását és a Beállítások megszakítását. Mindkét PDF minden oldalát renderelve átnéztük. A külső Python-környezetet és médiaeszközöket továbbra is külön kell előkészíteni. A tiszta gépes és teljes Windows-videópróba továbbra is nyitott.

2026-12-18 — A #138 PR minden Core, macOS és Windows ellenőrzéssel zölden beolvadt a `9dc324c` commitban. A fordítási ellenőrzés szám-, nyelvi és kiejtési jelzései időponttal megjelennek a feldolgozás naplójában. Az egyszerű mód a befejezéskor vagy hibánál mutatja a jelzések számát és első időpontját, a teljes `AVD_REVIEW` listát a gördülő napló után is megőrzi. Lektorált feliratpárnál is működik. A jelzés kézi ellenőrzést segít, helyes átfogalmazást is jelezhet, hibát is kihagyhat. A módosítások a [#139-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/139) részei. A 257 helyi tesztből 256 sikerült, egy folyamatfelsorolást igénylő próba kimaradt. A két PDF minden oldalát renderelve átnéztük.

Egy helyi, 7,5 perces gitáros oktatóvideó automatikus feldolgozása 191,625 s alatt sikerült. A felismert/észlelt idő 172,070/188,780 s (91,1%), három ablak zeneként jelölődött, 15 szakasz eredeti hangon maradt. A szöveges átnézés neveket, hangnemet, húrelnevezést és gitártechnikát érintő hibákat talált. A külön lektorált feliratpárral, néhány kifejezés javítása után az új render 138,191 s alatt készült el, egy 1,120 s-os szakasz maradt eredeti hangon. Mindkét exportban egyezett az eredeti kép és a kiválasztott eredeti hangsáv kódolt adata. A lektorált magyar sáv mérése −16,2 LUFS hangosságot és −0,9 dBFS valódi csúcsot adott.

A lektorált változat 26 kiválasztott beszédközi mintájában az újramintavételezett hang korrelációja 0,99768–0,99989, szintkülönbsége −0,38 és −0,02 dB közé esett. Ez a mintavétel nem igazolja a beszéd alatti hangszer megőrzését. A futás Python 3.9.6 helyi környezetben történt, a dokumentált 3.11/3.12-es környezet külön ellenőrzendő. A folyamatfelsorolás nem működött, ezért a teljes folyamatfa memóriaigénye nem igazolt. A teljes hanganyag emberi meghallgatása és a fizikai Windows-próba nyitott. A videók, feliratok és részletes mérések helyben maradtak.

2026-12-18 — A #139 PR minden Core, macOS és Windows ellenőrzéssel zölden beolvadt az `8482c33` commitban. Elkészült az eredeti és a magyar hangsáv beszédközi összehasonlító parancsa. Ellenőrzött SRT alapján, a beszédablakok széleit kihagyva, ablakonként és csatornánként közöl korrelációt, szintváltozást és teljes skálájú mintaszámot. A két útmutatóban szerepel a használata. A változtatások a [#140-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/140) részei.

A 263 helyi tesztből 262 sikerült, egy folyamatfelsorolást igénylő próba kimaradt. A helyi lektorált gitáros videón a mérés 65 ablakban 0,999612 összesített korrelációt, −0,056 dB szintváltozást és nulla teljes skálájú magyar mintát jelzett. Az ablakonkénti korreláció 0,99768–0,99991 volt. A mérés csak a kiválasztott beszédközi részekre vonatkozik. A beszéd alatti hangszer, a fordítás és a hang hallható minősége teljes emberi ellenőrzést igényel. A privát média és a részletes jelentés nem került a repository-ba.

2026-12-18 — A #140 PR minden Core, macOS és Windows ellenőrzéssel zölden beolvadt a `3410759` commitban. A teljes pipeline parancssori futása most opcionális `--protected-srt` fájllal jelölt, beszédmentes bemutatókat is kezel. Az angol és magyar feliratot a narráció előtt ellenőrzi, ütközésnél megáll. Az export ellenőrzi a jelölt időszakokban a narráció csendjét. A jelölőfájl része a folytatási ellenőrzésnek. A kézikönyvekben szerepel a használat. A módosítások a [#141-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/141) részei.

A 267 helyi tesztből 266 sikerült, egy folyamatfelsorolást igénylő próba kimaradt. A célzott próbák az időbeli ütközést, a fájl időhatárát, az exportkapcsolót és a jelölés változásakor a gyorsítótár érvénytelenítését ellenőrzik. A funkció kézi jelölést igényel. A beszéddel egyidejű hangszerhang megőrzése továbbra is szétválasztási és meghallgatási feladat.

2026-12-18 — A #141 PR minden Core, macOS és Windows ellenőrzéssel zölden beolvadt a `20eb054` commitban. Az Imre hangmodell kiadási bizonyítékait pontosítottuk. A [Piper kereskedelmi felhasználási jegyzéke](https://github.com/OHF-Voice/piper1-gpl/blob/a63ece9252910cea8c75013feb075c7d56097a77/docs/COMMERCIAL_USE.md) az Imre medium modellt az RDH alapú, CC0 adatállományú csoportban sorolja fel. A projektben rögzített modellkártya valóban RDH alapot nevez meg, a kártya, ONNX és konfiguráció helyi mérete és SHA-256 értéke egyezett a jegyzékkel. A hivatkozás rögzített Piper-commitra mutat.

A Piper a képzési adatokról közöl tájékoztatást, a modell súlyaira nem ad saját licencet. A ténylegesen terjesztendő fájlok feltételeinek és a csomag tartalmának felülvizsgálata továbbra is nyitott. A modell nincs a nyilvános forráscsomagban. A dokumentációs változtatások a [#142-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/142) részei.

2026-12-18 — A #142 PR minden Core, macOS és Windows ellenőrzéssel zölden beolvadt a `36f8151` commitban. Elkészült az opcionális, helyben futó beszélőszegmentálás és a feliratokhoz tartozó lektori jelentés. A címkék névtelenek, a program átfedést, beszélőváltást és alacsony lefedettséget jelölhet. A hang-hozzárendeléshez minden feliratnál kézzel kell megadni a beszélőt. A lektorált manifest a teljes pipeline-nak átadható, a kiválasztott modellek és konfigurációk a folytatási ellenőrzés részei. A többhangos futás szigorú időzítést használ, túl hosszú szakasznál megáll. A két útmutató frissült. A változtatások a [#143-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/143) részei.

A 275 helyi tesztből 273 sikerült. A folyamatfelsorolási próba és a külön modellfüggő próba alapból kimaradt. Az utóbbit külön, sherpa-onnx 2.0.4 és NumPy 1.26.4 környezetben a hivatalos négyszereplős mintán lefuttattuk. A rögzített négyes beállítás négy címkét adott, az automatikus becslés alapértéken ötöt, 0,7-es küszöbnél négyet. A címkeszám egyezése önmagában nem igazolja a beszélőhatárokat. A [minta](https://github.com/k2-fsa/sherpa-onnx/releases/tag/speaker-segmentation-models) helyi SHA-256 értéke `bedf036caed208386c67b4ef4b11f83d74dd0d420b102163a1c33cd09cde7010`. A kipróbált modellek hash-e az útmutatóban szerepel.

Egy helyi, zenés gitáros videón az automatikus becslés 19 csoportot talált. A 40 lektorált feliratból 25-höz tett egyértelmű javaslatot, 15 ellenőrzendő maradt. Ez a felvétel jól mutatja a túlzott szétválasztás kockázatát. Egy 9,5 s-os technikai próbában kézzel kijelölt két szerephez két külön magyar Piper-modellt rendeltünk. A teljes export elkészült, az eredeti angol és az alapértelmezett magyar hangsáv megjelent. A szerepek mesterségesek, a próba az integrációt igazolja. A valós többbeszélős minőség, az átfedő beszéd és a Simple Mode automatikus használata továbbra is nyitott. A média és a modellek nem kerültek a repository-ba.

2026-12-18 — A #143 PR minden Core, macOS és Windows ellenőrzéssel zölden beolvadt a `264082e` commitban. Az angol és magyar felhasználói kézikönyv most bemutatja az opcionális beszélőjavaslatot, a kézi lektorálást és a többhangos parancssori feldolgozás korlátait. Az egyszerű mód továbbra is egy hangot használ. Mindkét előzetes PDF újragenerálva. A módosítások a [#144-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/144) részei.

A PDF-frissességi ellenőrzés és a `git diff --check` sikerült. Mindkét hatoldalas PDF-et képként is átnéztük. A helyi gitáros próbán a lektorált beszédidőkön kívüli hang elnémítása 19-ről 10-re csökkentette a beszélőcsoportok számát, a feliratjavaslatok azonban nem javultak egyértelműen. Ez kísérlet maradt, a feldolgozásba nem került be. Valós többbeszélős minőségértékelés és automatikus egyszerű mód továbbra is nyitott.

2026-12-18 — A #144 PR minden Core, macOS és Windows ellenőrzéssel zölden beolvadt az `e8548ad` commitban. Az egyszerű mód most angolul és magyarul is jelzi, hogy minden beszélő ugyanazt a magyar hangot kapja. A csatlakoztatott natív előzetesben is látható a korlát. Frissültek a képernyőképek és a két előzetes PDF. A módosítások a [#145-ös PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/145) részei.

A 276 helyi tesztből 274 sikerült, a folyamatfelsorolási és az opcionális modellpróba alapból kimaradt. A kétnyelvű feliratot a fejlesztői és a csatlakoztatott előzetes ablakán is ellenőriztük. A PDF-frissességi ellenőrzés és a `git diff --check` sikerült, a képernyőképeket és a PDF-ek érintett oldalait renderelve átnéztük. A több beszélő automatikus kezelése az egyszerű módban továbbra sincs engedélyezve.

2026-12-18 — A #145 PR minden Core, macOS és Windows ellenőrzéssel zölden beolvadt a `9c1c4ea` commitban. Egy frissen feloldott Python 3.11-es környezetben a PyTorch 2.16.0 és a Transformers 4.57.3 az OPUS régi modellfájlját nem tudta betölteni. A valódi fordítási próbát 2.16.0-val sikertelenül, 2.8.0-val sikeresen megismételtük. A `requirements.txt` most 2.8.0-ra rögzíti a PyTorchot. Opcionális, offline modellpróba és futtatási útmutató készült a későbbi verzióváltások ellenőrzésére. A módosítások a [#146-os PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/146) részei.

A rögzített verzióval egy 451,8 s-os helyi oktatóvideó automatikus feldolgozása 181,597 s alatt elkészült. A folyamatfa mintavételezett RSS-összegének csúcsa 1 784 365 056 bájt volt, folyamat- és lemezolvasási hiba nélkül. A kép és az eredeti angol hangsáv kódolt adatának SHA-256 értéke egyezett, a magyar hangsáv alapértelmezett lett. A teljes tesztkészlet 277 próbájából 276 sikerült, a külön modellfüggő beszélőpróba kimaradt; az OPUS-próba lefutott. A Python-fordítás, a csomagfüggőségek ellenőrzése, a PDF-frissesség és a `git diff --check` sikerült.

Ez egy meglévő Apple Silicon gépen létrehozott elkülönített Python-környezet mérése. Az RSS-érték mintavételezett összeg, a hallható minőség külön meghallgatást igényel. A tiszta telepítős és a fizikai Windows-videópróba továbbra is nyitott.

2026-12-18 — A #146 PR minden Core, macOS és Windows ellenőrzéssel zölden beolvadt az `ef45d08` commitban. Elkészült az opcionális helyi A/B hallgatási csomag készítője. Két változatból és az eredeti referenciából azonos időablakú WAV-részleteket, értékelő CSV-t és külön válaszkulcsot készít. A sorrend részletenként véletlen, a hangsávindexeket meg kell adni. A meglévő fájlokat nem írja felül. A használat az [A/B értékelőlapon](AUDIO_REVIEW_TEMPLATE.md) olvasható. A módosítások a [#147-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/147) részei.

A 282 helyi tesztből 281 sikerült, a külön modellfüggő beszélőpróba kimaradt. Az öt új próba valódi FFmpeg-kivágást, időzítést, sávválasztást és hibás bemenetet is vizsgált. Egy helyi videó két időablakából automatikus és lektorált változattal elkészült a hallgatási csomag. Ez feltáró összehasonlítás, mert a változatok több szempontból eltérnek. Emberi meghallgatás és független értékelés még szükséges. A Python-fordítás, a PDF-frissesség és a `git diff --check` sikerült.

2026-12-18 — A #147 PR minden Core, macOS és Windows ellenőrzéssel zölden beolvadt a `77ea37c` commitban. Az automatikus feldolgozás most a beszédfelismerés előtt betölti a helyi fordítómodellt, és egy rövid mondatot is lefordít. A próba és a tényleges fordítás közös modellbetöltést használ. Hibás vagy inkompatibilis környezetben a feldolgozás már az elején megáll. A lektorált feliratpár kihagyja ezt a lépést. A próba külön is futtatható. A módosítások a [#148-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/148) részei.

A helyi videón a 2.16.0 PyTorch-verzióval a próba az első feldolgozási lépés előtt hibát jelzett. A 2.8.0-val a teljes 451,8 s-os videó elkészült 183,726 s alatt. A mintavételezett folyamatfa-RSS csúcsa 1 785 004 032 bájt volt, olvasási hiba nélkül. A modellpróba ideje a teljes mérés része. A 286 helyi tesztből 285 sikerült, a külön modellfüggő beszélőpróba kimaradt; a valódi OPUS-próba lefutott. A Python-fordítás, a PDF-frissesség és a `git diff --check` sikerült.

Az előzetes próba csak a fordítómodell működését igazolja. A fordítás és a hang hallható minősége, valamint a tiszta telepítős és a fizikai Windows-próba továbbra is külön ellenőrzést igényel.

2026-12-18 — A #148 PR minden Core, macOS és Windows ellenőrzéssel zölden beolvadt az `1a60fa9` commitban. A natív előzetes indítója most az új fordítási próbát is továbbítja a megfelelő munkafolyamatnak. A csomagolt alkalmazás füsttesztje az új parancs súgóját is ellenőrzi, és külön próba vizsgálja az ismeretlen parancs elutasítását. A módosítások a [#149-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/149) részei.

A 288 helyi tesztből 287 sikerült, a külön modellfüggő beszélőpróba kimaradt. A helyi indítópróba ellenőrzi a továbbítást. A Python-fordítás, a PDF-frissesség és a `git diff --check` sikerült. A teljes modellfuttatáshoz továbbra is a külön előkészített helyi motor szükséges. A natív telepítők ellenőrzését a PR macOS és Windows CI-feladatai végzik.

2026-12-18 — A #149 PR minden Core, macOS és Windows ellenőrzéssel zölden beolvadt a `3ed571e` commitban. Elkészült az opcionális helyi natív feldolgozócsomag építője. A csomag saját Python-futtatót, fordítási és beszédszintézis-függőségeket tartalmaz, és a pipeline munkafolyamatait továbbítja. Az építő a kimenetet csak sikeres indítópróbák után helyezi át. A modellpróbák opcionálisan valódi OPUS- és Imre-modellel futnak. A folytatás az összefűzött futásazonosítóban a natív program hash-ét és a lényeges csomagverziókat is figyelembe veszi. A módosítások a [#150-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/150) részei.

Apple Silicon gépen a kész, körülbelül 563 MB-os csomaggal a valódi fordítás és hangpróba sikerült. Egy 451,8 s-os videó teljes feldolgozása, majd külön próbában a megszakítás és az átirat-ellenőrzőpontból folytatás is sikerült. Az exportban az eredeti angol és az alapértelmezett magyar hangsáv megvan. A 292 helyi tesztből 291 sikerült, a külön modellfüggő beszélőpróba kimaradt. A Python-fordítás, a PDF-frissesség és a `git diff --check` sikerült.

A PR külön macOS és Windows natív csomagépítési modellpróbát is futtat. A médiaeszközök és a modellek továbbra is külön szükségesek. Teljes telepítő, tiszta gépes videópróba és a csomag terjesztési feltételeinek végleges ellenőrzése még nyitott.

2026-12-18 — A #150 PR minden ellenőrzéssel zölden beolvadt a `43ddd0b` commitban. Az opcionális natív előnézeti build most a feldolgozót és a négy médiaeszközt is befogadhatja. A felület a szükséges modellek előkészítése után automatikusan csatlakozik a csomagolt motorhoz. A hiányos csomagot jelzi, a hibás modell-előkészítés után nem engedi a feldolgozást. Az alapértelmezett előnézet továbbra is külön motort használ. Az építési lépések a [technikai útmutatóban](DEVELOPER_GUIDE.md#optional-native-preview-with-a-bundled-worker) olvashatók. A módosítások a [#151-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/151) részei.

Apple Silicon gépen a valódi eszközökkel épített alkalmazás indítópróbái, a beépített motor és mind a négy médiaeszköz indítása sikerült. A csomagból futtatott 451,8 s-os videó elkészült, a forráskép és az eredeti angol hangsáv csomagszintű hash-e egyezett. A beépített modell-előkészítő meglévő fájlokon offline ellenőrzést végzett. A CI mindkét célplatformon valódi munkafolyamat-modelleket és külön, helyettesítő médiaeszközökkel a csomagszerkezetet ellenőrzi. Az eredmény hallásminősége, a teljes telepítő tiszta gépes próbája és a terjesztési feltételek végleges felülvizsgálata továbbra is nyitott.

A 298 helyi tesztből 297 sikerült, a külön modellfüggő beszélőpróba kimaradt. A Python-fordítás, a PDF-frissesség és a `git diff --check` sikerült.

2026-12-18 — A #151 PR mind az öt ellenőrzéssel zölden beolvadt az `eca3a52` commitban. A natív előnézet telepítési próbája külön, újrafelhasználható macOS- és Windows-szkriptekbe került. Az opcionálisan beágyazott motorral épített előnézet telepítése után a csomagolt motor és a médiaeszközök indítását is ellenőrizzük. A teszt meglévő előnézeti telepítésnél leáll. A módosítások a [#152-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/152) részei.

Apple Silicon gépen a valódi motorral és médiaeszközökkel épített PKG elkészült. A kibontott csomagból a felület és a beágyazott motor indítópróbája sikerült. A tényleges rendszerszintű telepítést a CI tiszta futtatója ellenőrzi. A CI beágyazott csomagjában a médiaeszközök tesztpéldányok, így ez a próba a telepítést és az indítást igazolja. A fizikai Windows-videópróba, a hallgatás és a terjesztési feltételek felülvizsgálata nyitott.

2026-12-18 — A #152 PR mind az öt ellenőrzéssel zölden beolvadt a `4567509` commitban. A natív előnézet most megadott buildverziót jeleníthet meg. A telepítőépítő az elkészült alkalmazás verzióadatait használja. A macOS csomagnyugta a numerikus részt, a Windows telepítő a teljes verziót rögzíti. A telepítési próbák az alkalmazás verzióját és a telepítő verzióadatait is ellenőrzik. A módosítások a [#153-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/153) részei.

Apple Silicon gépen a `0.1.0-beta.1` jelölésű előnézet és PKG elkészült. A kibontott alkalmazás helyes verzióval indult, eltérő elvárt verzióval a próba hibát jelzett. A csomagnyugta verziója `0.1.0`. A 302 helyi tesztből 301 sikerült, a külön modellfüggő beszélőpróba kimaradt. A Python-fordítás, a PDF-frissesség és a `git diff --check` sikerült. A verziójelölés nem hoz létre kiadási címkét, a teljes kiadási és minőségi ellenőrzés továbbra is nyitott.

2026-12-18 — A #153 PR mind az öt ellenőrzéssel zölden beolvadt a `7dc29d0` commitban. Elkészült az opcionális kiadási jelölt építése natív feldolgozóval és médiaeszközökkel. A jelölt saját telepítőazonosítót és verziózott csomagnevet kap. A macOS alkalmazás verzióadatait és az ellenőrzőösszegeket az építő ellenőrzi vagy előállítja. A felület jelzi a kiadási jelöltet és az egyhangos működést. A lépések a [technikai útmutatóban](DEVELOPER_GUIDE.md#native-release-candidate) találhatók. A módosítások a [#154-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/154) részei.

Apple Silicon gépen valódi eszközökkel elkészült a `0.1.0-beta.1` jelölt. A natív alkalmazás verziója `0.1.0`, a csomag azonosítója és a SHA-256 fájl ellenőrzése sikerült. A kibontott csomag felület- és motorpróbája sikerült. A CI a két platform telepítőjét helyettesítő médiaeszközökkel teszteli. A tényleges Windows-videófeldolgozás, a független hallgatás, a terjesztési feltételek és a végleges címkézett forráscsomag ellenőrzése továbbra is nyitott. Kiadás nem lett közzétéve.

A 304 helyi tesztből 303 sikerült, a külön modellfüggő beszélőpróba kimaradt. A Python-fordítás, a PDF-frissesség, a shellszkriptek szintaxisa és a `git diff --check` sikerült.

2026-12-18 — A #154 PR mind az öt ellenőrzéssel zölden beolvadt a `69dcc4d` commitban. A két macOS-futtató első próbája lépések nélkül leállt. Az újraindított próbák sikerültek. A natív telepítők építési adatlapja most a helyi Git-commitot és a munkakönyvtár állapotát is rögzíti. A helyi kiadási összeállító a címkézett forrásarchívumot, a két telepítő adatlapját és ellenőrzőösszegét egyezteti. A két PDF-et és a jegyzeteket a megadott fájlokból másolja. A kimenethez összesített ellenőrzőösszeg és jegyzék készül. A módosítások a [#155-ös PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/155) részei.

Az ideiglenes Git-repóval végzett próbák ellenőrzik a teljes összeállítást, a módosított telepítőt, az eltérő commitot, a nem tiszta forrást és a hiányos kézikönyvet. A 309 helyi tesztből 308 sikerült, a külön modellfüggő beszélőpróba kimaradt. A CI a két natív telepítő adatlapját is ellenőrzi. Az adatlap nem igazolja önállóan az építő személyét vagy a kézikönyvek tartalmi minőségét. A fizikai Windows-videópróba, a független hallgatás, a terjesztési felülvizsgálat és a végleges címkézett csomag továbbra is nyitott.

2026-12-18 — Elkészültek a kétnyelvű, verziózott kiadási jelölt kézikönyvek előállításának lépései. A kézikönyvek és a hibaelhárítás külön ismertetik a beépített motort és a mérnöki előzetest. A képernyőképek a modell-előkészítés előtti jelölt nézetből készültek. A jelölt PDF-ek a megadott verzióhoz tartozó címkére hivatkoznak, külön mappába kerülnek, meglévő példányt nem írnak felül. A változtatások a [#156-os PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/156) részei.

A 310 helyi tesztből 308 sikerült. A folyamatfelsorolási és az opcionális modellfüggő beszélőpróba kimaradt. A PDF-ek frissességi ellenőrzése, a verziózott példányok előállítása és ellenőrzése, a Python-fordítás és a `git diff --check` sikerült. A jelölt PDF-ek első oldalait és a képernyőképeket vizuálisan átnéztük. Az Apple Silicon jelölt alkalmazásával a meglévő modellek offline ellenőrzése és egy valódi Imre WAV-minta készítése is sikerült. A végleges, platformonkénti telepítési útmutató, a független hangértékelés, a fizikai Windows-videópróba, a terjesztési feltételek felülvizsgálata és a tényleges kiadási címke még nyitott. Kiadás nem lett közzétéve.

2026-12-18 — A #156 PR mind az öt ellenőrzéssel zölden beolvadt az `f8855e0` commitban. A macOS munkafolyamat első futása lépések nélkül megszakadt, az újrafuttatás sikerült. A fordítási minőség vizsgálatához új, húszmondatos szintetikus próbaszöveg készült. A vaklap külön kulcsfájlba írható. Az emberi pontszámok összesítője a jelentést módosító súlyos hibákat kategóriánként és mondatazonosítónként is jelzi. A használat a [fordítási próbák leírásában](TRANSLATION_EVAL.md) olvasható. A változtatások a [#157-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/157) részei.

A 314 helyi tesztből 312 sikerült, a folyamatfelsorolási és a külön modellfüggő beszélőpróba kimaradt. A Python-fordítás, a PDF-frissesség és a `git diff --check` sikerült. A helyi OPUS szótáras és szótár nélküli kimenete mind a húsz mondatban azonos volt. Külön, AI-segített szöveges lektorálással új összehasonlító változat és vaklap is készült. A lapok és a külön kulcsok a repository-n kívül maradtak. Független pontozás és valós videós meghallgatás még nem történt. A próbaszöveg új, szintetikus anyag, a későbbi szabályhangoláshoz új mintakészlet kell.

2026-12-18 — A #157 PR mind az öt ellenőrzéssel zölden beolvadt a `ba6aaf6` commitban. A kiadási jelölt építése most ellenőrzi, hogy a natív munkafolyamat ugyanabból a tiszta forráscommitból készült-e. A munkafolyamat és a médiaeszközök könyvtárainak lenyomata a telepítő adatlapjára kerül. Az eltérő vagy hiányzó munkafolyamat-adatlap megállítja a jelölt építését. A használat a [fejlesztői útmutatóban](DEVELOPER_GUIDE.md#native-release-candidate) található. A változtatások a [#158-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/158) részei.

A 317 helyi tesztből 315 sikerült, két opcionális próba kimaradt. A Python-fordítás, a PDF-frissesség és a `git diff --check` sikerült. A valódi macOS munkafolyamat és médiaeszközök lenyomatkészítése sikerült. A teljes platformellenőrzés és a terjesztési felülvizsgálat továbbra is szükséges.

A helyi `f306c7c` próbaállapotból Apple Silicon gépen valódi modellekkel és médiaeszközökkel elkészült a jelölt munkafolyamat, alkalmazás és PKG. A telepítő adatlapja és a kibontott csomag indítópróbája sikerült. A kibontott munkafolyamat egy 451,8 s-os helyi videót automatikusan és lektorált feliratpárral is feldolgozott. Mindkét exportban egyezett az eredeti kép és angol hangsáv kódolt adata, a magyar sáv lett az alapértelmezett. A lektorált változat mérése −16,1 LUFS hangosságot és −0,9 dBFS valódi csúcsot adott. Egy szakasz az eredeti hangon maradt, nyolc fordítási jelzés kézi ellenőrzést igényel. A próba nem tiszta gépen és nem fizikai Windows gépen történt. A független meghallgatás, a tényleges terjesztési feltételek és a címkézett kiadás ellenőrzése nyitott. A média és a részletes napló helyben maradt, kiadás nem lett közzétéve.

2026-12-18 — A #159 PR mind az öt ellenőrzéssel zölden beolvadt az `1df1fbb` commitban. A Windows CI telepített motorral, valódi médiaeszközökkel és egy rövid, generált képű beszédmintával sikeresen végigfuttatta a videót, a kódolt forrássávok és a nyelvi jelölések ellenőrzésével.

Az új elsőindítási próba üres modellmappából indítja a telepített Simple Mode felületét, elfogadja a modell-előkészítést, majd a felületről indítja a feldolgozást. A beépített motor a modell-előkészítés naplóját is továbbítja a felületnek. A teszt ellenőrzi a kész állapotot, az eredeti kódolt sávokat és a magyar alapértelmezést. A módosítások a [#160-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/160) részei.

Apple Silicon gépen a csomagolt alkalmazás az új modellmappába letöltötte a modelleket, majd a teljes felületi folyamat 74,9 s alatt sikerült. A kép és az eredeti hang kódolt adata egyezett. A korábbi, már alkalmazásba csomagolt munkafolyamat újracsomagolásával végzett próba hiányzó fájlhivatkozások miatt hibát jelzett; a megfelelő önálló munkafolyamatból épített alkalmazással a próba sikerült. A 323 helyi tesztből 321 sikerült, két opcionális próba kimaradt. A Python-fordítás, a PDF-frissesség és a `git diff --check` sikerült. A rövid teszt nem igazolja a hangszeres hangminőséget vagy a fizikai Windows-telepítést.

2026-12-18 — A #158 PR mind az öt ellenőrzéssel zölden beolvadt a `39b2ee1` commitban. A Windows CI most valódi Whisper- és FFmpeg-eszközökkel készít jelöltet, telepíti, majd a telepített motorral teljes videófeldolgozást futtat. A rövid tesztvideó rögzített upstream beszédmintából és generált képből készül. A próba ellenőrzi az eredeti kódolt kép és hang egyezését, a két nyelvet és a magyar sáv alapértelmezését. A macOS CI továbbra is helyettesítő eszközökkel ellenőrzi a csomagolást. A módosítások a [#159-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/159) részei.

Apple Silicon gépen a #158 kibontott jelölt motorjával ugyanez a rövid, mesterséges videó sikeresen feldolgozható volt, a sáv- és kódoltadat-ellenőrzések is sikerültek. A 320 helyi tesztből 318 sikerült, két opcionális próba kimaradt. A Python-fordítás, a PDF-frissesség és a `git diff --check` sikerült. A Windows CI eredményét a PR ellenőrzései mutatják. A teszt nem vizsgál gitárhangot vagy hallható minőséget, és nem igazol fizikai Windows-telepítést. Az eszközök terjesztési felülvizsgálata továbbra is szükséges.

2026-12-18 — Hosszú, gitáros oktatóvideó helyi lektori próbája ([#161](https://github.com/RobCZart82/AI-Video-Dubber/pull/161))

A #158 feldolgozójával egy 1151,5 másodperces anyagon készült helyi angol–magyar próba. Az angol átiratot és a magyar fordítást külön átnéztük, a hangszeres szakkifejezéseket és neveket javítottuk. A lektorált feliratpár 183 időzített egysége azonos időablakokat használt. A narráció első próbájában 18 összevont egység maradt az eredeti hangon. Rövidített magyar mondatokkal három további ablakot külön újraszintetizáltunk, majd a teljes hangot ismét exportáltuk.

A végső MP4-ben a magyar sztereó sáv az alapértelmezett, az angol sáv kapcsolható. Az eredeti képsáv és az angol hang kódolt adata ellenőrzőösszeg alapján egyezett. A magyar sáv mért hangossága −17,0 LUFS, valódi csúcsa −1,0 dBFS. A beszédablakokon kívüli, határátmenetektől 100 ms-ra levágott 30 résben (15,744 s) az eredeti és a magyar sáv összesített hullámforma-korrelációja 0,999852, szintkülönbsége −0,014 dB volt. Az exporthoz nem maradt kihagyottnak jelölt narrációs ablak. A próba kézi szövegjavítást és külön hang-összeállítást igényelt, így a teljesen automatikus Simple Mode azonos minőségét nem igazolja. A zenei áthallás, a kiejtés és a természetesség független meghallgatása továbbra is nyitott. A forrásanyag, a feliratok és a kész videó helyben maradtak.

2026-12-18 — Eredeti hangon maradó narrációs ablakok lektori riportja ([#162](https://github.com/RobCZart82/AI-Video-Dubber/pull/162))

A fordításellenőrző opcionálisan beolvassa a külön narrációs futás
`--fallback-report` fájlját. Minden eredeti hangon maradó ablakhoz
felsorolja az átfedő angol és magyar feliratokat teljes időbélyeggel.
Az üres találat is látható, a hibás intervallumlista egyértelmű hibát ad.
A két feliratot nem módosítja. A használat a
[fejlesztői útmutatóban](DEVELOPER_GUIDE.md#translation-timing-review) olvasható.

Négy új teszt ellenőrzi a részleges és érintkező ablakokat, a hiányzó
feliratot, a hibás bemenetet és az opcionális parancssori riportot. A helyi
próbában a korábbi naplóból visszaállított 18 ablak mindkét feliratban
találatot adott. A teljes tesztkészlet 327 tesztből 324 sikeres és 3
kihagyott eredményt adott. A riport nem igazolja a fordítás jelentéshűségét
vagy a hangminőséget. A valós feliratok és riportok helyben maradtak.

2026-12-18 — Hangszeres fordítási jelzések és márkanév ([#163](https://github.com/RobCZart82/AI-Video-Dubber/pull/163))

A #162 PR mind az öt ellenőrzéssel zölden beolvadt a
`bf537d6` commitban. Egy hosszú anyag teljes automatikus helyi futása
elkészült, a forrásfelismerés időbeli lefedettsége 99,3%, a felismert
szöveg fordításának időbeli lefedettsége 100% volt. A narráció 34
ablaka összesen 247,3 másodpercig az eredeti hangon maradt. Mind a 34
ablakhoz párosítható volt az angol és magyar felirat. Az időzítés a
fordítás jelentéshűségét nem igazolja.

A gitáros szótár a forrás alapján javítja a Fender név szó szerinti
„lökhárító” fordítását, ha a szövegben nincs kifejezett autós környezet.
A lektorjelentés jelzi a hang, a felső nyereg és a nyakhomorúság néhány
félrefordítását, valamint a le nem fordított angol többes alakokat.
A helyi modell újrafuttatásakor az időzítés megegyezett a korábbival.
A Fenderre vonatkozó jelzések száma 16-ról 3-ra csökkent a két
kimenet összevetésében. A teljes narrációt ezzel a módosítással még nem
futtattuk újra. A 330 helyi tesztből 327 sikerült, 3 kimaradt. A Python-
fordítás, a PDF-frissesség és a `git diff --check` sikerült.

A jelzések célzottak és kézi ellenőrzést igényelnek. A valós feliratok
helyben maradtak, a teljes automatikus fordítás minősége továbbra is nyitott.

2026-12-18 — Squier márkanév a gitáros fordításban ([#164](https://github.com/RobCZart82/AI-Video-Dubber/pull/164))

A #163 PR mind az öt ellenőrzéssel zölden beolvadt a `3f31ed6` commitban.
Egy hosszú, helyi gitáros próba felirataiban az angol átiratban szereplő
`Squire` több helyen köznévként jelent meg magyarul. A szótár most néhány
ilyen alakot javít, ha ugyanabban az egységben gitáros kontextus is van.
A személynévként felismerhető esetekre és a valódi köznévre külön teszt készült.
A lektori jelentés a megmaradt, ismert alakokra figyelmeztet.

A meglévő helyi feliratpáron a szabályokat újra ellenőriztük. A teljes
hangsávot nem szintetizáltuk újra. A 332 helyi tesztből 329 sikerült,
3 kimaradt. A Python-fordítás, a PDF-frissesség és a `git diff --check`
sikerült. A javítás nem igazolja a teljes fordítás jelentéshűségét.

2026-12-18 — Helyi lektori vázlatok előkészítése ([#165](https://github.com/RobCZart82/AI-Video-Dubber/pull/165))

A #164 PR mind az öt ellenőrzéssel zölden beolvadt a `822d4c2` commitban.
A `source.pipeline --prepare-review-dir` a tényleges automatikus átiratot,
magyar fordítást, fordítási jelentést és átirat-ellenőrző jelentést új helyi
mappába menti. A hangképzés és videóexport kimarad. A meglévő mappát nem
írja felül. A rövidített folyamat tárhelybecslése nem számol a szeparációval.
A `--resume` megszakítás után újrahasználhatja a kész szakaszokat.

Egy rövid valós videón a helyi Whisper, VAD és OPUS modellel mind a négy
fájl elkészült, a feliratpárt a lektorált folyamat elfogadta. Az új tesztek
az ütköző beállításokat, a meglévő mappát, a hibás futást, a hiányos időzítés
jelentését és a folytatást is ellenőrzik. A 337 helyi tesztből 334 sikerült,
3 kimaradt. A Python-fordítás, a PDF-frissesség és a `git diff --check`
sikerült. A vázlatok kézi ellenőrzése és a hangminőség próbája továbbra szükséges.

2026-12-18 — Egyeztetett angol lektori vázlat ([#166](https://github.com/RobCZart82/AI-Video-Dubber/pull/166))

A #165 PR mind az öt ellenőrzéssel zölden beolvadt a `d7445a5` commitban.
A hosszú helyi próba nyers angol felirata 316, a magyar fordítás 183 blokkot
tartalmazott. A lektori csomag most az eredeti mellett a fordításkor használt
csoportosítással készült angol SRT-t is elmenti. A jelentés külön jelzi a
blokkok időzítésének egyezését. Beszélőváltásnál mindkét feliratot kézzel kell
ellenőrizni és együtt javítani.

A helyi próba 183 egyező angol és magyar blokkot adott, a feliratpárt a
lektorált folyamat elfogadta. A 338 helyi tesztből 335 sikerült, 3 kimaradt.
A Python-fordítás, a PDF-frissesség és a `git diff --check` sikerült.
A feliratok helyben maradtak. Az időzítési egyezés a beszélők azonosságát és
a fordítás jelentését nem igazolja.

2026-12-18 — Lektorált feliratpár az egyszerű felületen ([#167](https://github.com/RobCZart82/AI-Video-Dubber/pull/167))

A #166 PR az újrafuttatott macOS-ellenőrzéssel együtt mind az öt zöld
eredménnyel beolvadt a `6e45d8a` commitban. Az egyszerű mód fogaskerék
menüjében most kiválasztható az angol és magyar SRT. A program ellenőrzi
az időbeli lefedést, indításkor újraolvassa a fájlokat, a videóváltás pedig
üríti a kijelölést. A menüből vissza lehet térni az automatikus feldolgozáshoz.
A kiválasztás az alkalmazás bezárásáig él.

A két kézikönyv és PDF frissült. Rövid helyi videón a felületről indított
folyamat valódi modellekkel elkészült. A kép és az eredeti angol hangsáv
kódolt adata egyezett, a magyar hangsáv lett az alapértelmezett. A 340 helyi
tesztből 337 sikerült, 3 kimaradt. A Python-fordítás, a PDF-frissesség és a
`git diff --check` sikerült. A próba az illesztést ellenőrzi, a fordítás és
a hang minősége külön meghallgatást igényel.

2026-12-18 — Feliratvázlatok előkészítése az egyszerű felületen ([#168](https://github.com/RobCZart82/AI-Video-Dubber/pull/168))

A #167 PR mind az öt ellenőrzéssel zölden beolvadt a `9b0ac9f` commitban.
Az egyszerű mód fogaskerék menüje új, privát mappába készítheti el az angol
és magyar feliratvázlatokat és a két ellenőrző jelentést. A folyamat a kiválasztott
hangsávot használja, a következő lépéshatáron leállítható. A mappa megnyitható,
majd a javított pár visszaválasztható a szinkronhoz. Meglévő mappát a program nem
ír felül. A felületi előkészítés minden alkalommal új futást indít.

A 342 helyi tesztből 339 sikerült, 3 kimaradt. Rövid helyi videón a felületről,
valódi modellekkel mind az öt vázlatfájl elkészült. Mindkét kézikönyv és PDF,
valamint a fejlesztői útmutatók frissültek. A vázlatok pontossága és a hang
minősége kézi ellenőrzést igényel.

2026-12-18 — Védett bemutatók az egyszerű módban ([#169](https://github.com/RobCZart82/AI-Video-Dubber/pull/169))

A #168 PR mind az öt ellenőrzéssel zölden beolvadt a `477935c` commitban.
Az egyszerű mód most helyi SRT-ből választhat vagy új fájlba szerkeszthet
beszédmentes bemutatókat. A kijelölés videóváltáskor törlődik. A lektorált
feliratpár és a védett időszakok átfedését a felület indítás előtt ellenőrzi.
Automatikus felismerésnél az átfedés a narráció előtt leállítja a folyamatot;
az érintett feliratokat kézzel kell javítani. A beállítás a vázlatkészítést nem módosítja.

A 345 helyi tesztből 342 sikerült, 3 kimaradt. Rövid videón a felületről,
valódi modellekkel a lektorált és védett feldolgozás is elkészült. Mindkét
kézikönyv, PDF és fejlesztői útmutató frissült.

Egy hosszabb helyi oktatóvideóhoz további 13 felirat javítása után új
magyar hangsáv készült. Az eredeti kép és angol hangsáv kódolt adata egyezett,
a magyar sáv lett az alapértelmezett. A mért hangosság −17,0 LUFS, a valódi
csúcs −1,0 dBFS. Harminc kiválasztott beszédközi ablak összesített
korrelációja 0,999853 volt. A mérés beszéd alatti hangszerhangot és hallható
minőséget nem igazol; független meghallgatás továbbra is szükséges.
A videó és a feliratok helyben maradtak.

2026-12-18 — macOS ARM64 kiadási jelölt ellenőrzése ([#170](https://github.com/RobCZart82/AI-Video-Dubber/pull/170))

A #169 PR mind az öt ellenőrzéssel zölden beolvadt a `387eca1` commitban.
Ebből a tiszta főági állapotból helyben elkészült a `0.1.0-beta.1` macOS
ARM64 jelölt munkafolyamat, alkalmazás és PKG. Az ellenőrzőösszeg egyezett.
A csomag kibontott alkalmazásának indító- és motorpróbája sikerült. A kibontott
munkafolyamat valódi helyi modellekkel egy rövid videón lektorált, védett
szinkront és feliratvázlatokat is készített. A csomag és a részletes próbaanyag
helyben maradt.

A próba csomagkibontás és helyi feldolgozás volt. Tiszta gépes telepítés,
fizikai Windows-próba és független meghallgatás továbbra sem igazolt. A
kiadási leltár kézi terjesztési felülvizsgálatot jelez. Kiadási címke és
nyilvános kiadás nem készült.

2026-12-18 — Windows-jelölt kézi letöltése ([#171](https://github.com/RobCZart82/AI-Video-Dubber/pull/171))

A #170 PR az elindult három ellenőrzéssel zölden beolvadt az `0589792`
commitban. A Native worker smoke kézi indításakor külön beállítással
megőrizhető a valódi Windows-jelölt, az ellenőrzőösszeg, az építési adatlap és
a leltár. Az alapbeállítás nem tölt fel csomagot. Az engedélyezett feltöltés
hét napig elérhető lehet a repository olvasóinak, ezért előbb a tényleges
összetevők terjesztési feltételeit kell áttekinteni. A macOS CI-mintaeszközös
csomagját nem tölti fel. A kézi feltöltést még nem futtattuk.

2026-12-19 — AI-modellek helyének dokumentálása ([#172](https://github.com/RobCZart82/AI-Video-Dubber/pull/172))

A magyar és angol kézikönyv megadja a beépített változat macOS és Windows
felhasználói adatkönyvtárát, a megnyitás módját, valamint az `assets` és `mrx`
mappák szerepét. A macOS útvonalat a felhasználó sikeres előkészítésről küldött
képei és a helyi mappaszerkezet is alátámasztja. A Windows útvonal a csomagolt
program neve és a Qt helyválasztása alapján várható, fizikai gépen még nem
ellenőrzött. A két PDF-et újrageneráltuk. A teljes videós folyamatot és a
független meghallgatást a képek nem igazolják.

2026-12-19 — Telepített macOS-jelölt hosszú videós próbája ([#173](https://github.com/RobCZart82/AI-Video-Dubber/pull/173))

A felhasználó által telepített Apple Silicon jelöltben az alkalmazás, a
feldolgozó és az FFmpeg futtatható állománya egyezett a helyi
`0.1.0-beta.1` csomag megfelelő fájljaival. macOS 26.7.4 alatt a telepített
motor a helyben előkészített modellekkel egy 19,2 perces, felhasználótól kapott
videót parancssorból mind a hat szakaszon végigfeldolgozott. A folyamat 0
kilépési kóddal, 547,0 másodperc alatt ért véget. Az öt másodpercenként mintázott
kimeneti mappa csúcsa 1,35 GB, az operációs rendszer által jelentett legnagyobb
gyermekfolyamat-RSS 1,77 GB volt. Ez nem a párhuzamos folyamatok összesített
memóriacsúcsa.

A kép és az eredeti hangsáv kódolt adata egyezett a forrással. A sztereó
magyar sáv alapértelmezett lett, −16,1 LUFS integrált hangossággal és −1,0 dBFS
valódi csúccsal. A beszédfelismerés időbeli lefedettsége 99,3%, a fordításé
100,0% volt. A program 34 időszakot összesen 242,72 másodpercig eredeti hangon
hagyott, és 91 kézi ellenőrzést segítő jelzést adott. A jelzések önmagukban
nem igazolt fordítási hibák. A teljes anyag független meghallgatása és a
fordítás lektorálása szükséges. A videó és a napló helyben maradt, a minta
terjesztési jogát nem vizsgáltuk.

Ez a telepített motor parancssori próbája. A felület teljes videós menete,
tiszta gépes telepítés, offline újrafuttatás, frissítés és eltávolítás továbbra
is ellenőrizendő. A fizikai Windows-próba és a terjesztési felülvizsgálat nyitott.

2026-12-19 — Az automatikus szinkron lektori fájljainak megőrzése ([#174](https://github.com/RobCZart82/AI-Video-Dubber/pull/174))

A PR mind az öt GitHub-ellenőrzéssel zölden beolvadt a `2a6a55f` commitban.
A hosszú macOS-próbán 34 időszak maradt eredeti hangon. Az egyszerű mód
fogaskerék menüjében most külön kérhető az adott futás angol és magyar
feliratainak, ellenőrző jelentéseinek és az eredeti hangon maradt időszakoknak
a mentése. A parancssori megfelelő a `--save-review-dir`. A létrejött
`narration-fallback.json` a fordításellenőrző `--narration-fallbacks` kapcsolójával
használható. A mentéshez új mappa kell, és egy későbbi feldolgozási hiba után is
megmaradhat.

A helyi 90 másodperces próbán a szinkron és a mentés elkészült, három eredeti
hangú időszakkal. A mentett feliratpár visszaolvasásával új szinkron is készült.
A teljes tesztkészlet 349 próbából 346 sikeres és 3 kihagyott eredményt adott.
A hangpróba felületi tesztjét elkülönített beállításokkal futtatjuk, így a helyi
felhasználói modellútvonal nem nyit meg mentési párbeszédablakot. A két kézikönyv
és PDF frissült. A próbaanyag helyben maradt. Független meghallgatás, fizikai
Windows-próba és terjesztési felülvizsgálat továbbra is szükséges.

2026-12-19 — Kiadási jegyzetek és CI-próbák pontosítása ([#175](https://github.com/RobCZart82/AI-Video-Dubber/pull/175))

Az angol és magyar jegyzettervezet most jelzi az automatikus szinkron
lektori fájljainak mentését. A csomagolási próba leírása külön kezeli a
Windows valós médiaeszközös videópróbáját és a macOS helyettesítő eszközös
elrendezési próbáját. A jegyzetek továbbra is tervezetek. A helyi útmutatótesztek
és a PDF-ek ellenőrzése sikerült. A fizikai Windows-próba és a független
meghallgatás továbbra is nyitott.

2026-12-19 — Közös MP4-kezdőpont kezelése ([#176](https://github.com/RobCZart82/AI-Video-Dubber/pull/176))

A 22,5 perces helyi mintán a kép 41,000 ms-nál, a hang 40,998 ms-nál
indult. A korábbi ellenőrzés ezt elutasította. Az első másodpercen belüli
közös kezdést legfeljebb 1 ms eltérésnél ideiglenes másolatban igazítjuk
nullára, majd ellenőrizzük a sávokat. A tárhelybecslés számol a másolattal.
A külön induló, késleltetett hang továbbra sem támogatott.
A mintán mindkét kezdőpont nulla lett, az eredeti fájl érintetlen maradt.
Az 50 célzott teszt és a két PDF ellenőrzése sikerült. A teljes szinkron
meghallgatása és a fizikai Windows-próba nyitott.

### 2026-12-19 — Testing7 · Tiszta újratelepítés utáni macOS-próba

A [#177-es tesztjegyzőkönyv](https://github.com/RobCZart82/AI-Video-Dubber/pull/177) szerint a felületről indított feldolgozás és a két hangsávos export sikerült.
A szinkron minőségének elfogadása nyitott. Az ismételt tiszta telepítés és próba
az alábbi fejlesztések és ellenőrzések lezárása után következik.

**Környezet és menet.** Apple Silicon, macOS, helyi `0.1.0-beta.1` jelölt,
`81e5f73` ([#176](https://github.com/RobCZart82/AI-Video-Dubber/pull/176)).
Az AppCleaner használata után az ellenőrzött helyeken a korábbi alkalmazások,
modellmappa, beállítások és telepítési nyugták már nem voltak jelen.
A felhasználó ugyanazon a Macen újratelepítette a programot, majd az egyszerű
módban automatikus angol → magyar szinkront készített egy kb. 5 perc 21 másodperces
gitáros oktatóvideóból. A minta helyi azonosítója Testing7 / jobbkéztechnika.
A képernyőkép és a médiafájlok helyben maradnak.

| Vizsgálat | Megfigyelés |
|---|---|
| Közös kezdőpont | A kép 16,000 ms-nál, a hang 16,009 ms-nál indult. A kimenetben mindkettő nulláról indul. A korábbi elutasítás ezen a mintán megszűnt. |
| Kép és eredeti hang | A H.264 kép és az eredeti AAC hang kódolt adatainak SHA-256 értéke sávonként egyezett. A magyar AAC az alapértelmezett, az angol választható. |
| Időzítés | A kimeneti kép hossza 320,587 s, az angol hangé 320,691 s, a magyaré 320,686 s. A hallható illeszkedést még ellenőrizni kell. |
| Felületi összesítés | 17 eredeti hangon maradt szakasz (első 00:00:01), 1 ellenőrizendő felismerés (00:01:27), 5 fordítási jelzés (első 00:00:01). |
| Gyorsítás | A képen látható Whisper-futás CPU/BLAS hátteret jelzett. A GPU-használat és a futásidő külön mérendő. |

A jelzések száma nem igazolja ugyanennyi fordítási hiba vagy kimaradt mondat
meglétét. A tesztmappában nem találtunk mentett `narration-fallback.json` fájlt,
ezért a 17 szakasz összideje és pontos oka ebből a futásból nem ismert.

#### Teendők az újratelepítés előtt

- [ ] Ugyanezen a bemeneten, mentett lektori fájlokkal készítsünk összehasonlítási alapot.
  Az új mérés adatait külön rögzítsük. Az eredeti hangon maradó részeknél különítsük
  el a beszédet a gitárbemutatótól, mérjük a darabszámot és az összidőt.
- [ ] Javítsuk a túl hosszú magyar mondatok időzítését és jelentéshű rövidítését.
  Csökkenjen az angolul maradó beszéd mondatvégek levágása, túlzott gyorsítás
  és a gitárbemutatókra nyúló narráció nélkül.
- [ ] Hallgassuk vissza a 00:01:27 körüli részt, ellenőrizzük az öt fordítási
  jelzést, a gitáros szakkifejezéseket és a magyar szöveg természetességét.
  A megerősített hibákhoz készüljön javítás és regressziós próba.
- [ ] Az [A/B értékelőlapon](AUDIO_REVIEW_TEMPLATE.md) időpontokkal rögzítsük
  az angol beszéd áthallását, a gitárhangok megőrzését és az átmeneteket.
  A feltárt hibákat javítsuk, majd ugyanazon részleteken mérjük vissza.
- [ ] Vizsgáljuk meg a csomagolt Whisper Apple Silicon gyorsítását.
  Azonos modellel és bemenettel mérjük a CPU és az elérhető Metal-változat
  futásidejét és felismerési eltéréseit. Rögzítsük a döntést és a korlátokat.

#### Következő tiszta telepítés és ismételt próba

A fenti feladatok lezárása és a javítások zöld ellenőrzésekkel történő
beolvasztása után építsünk új jelöltet. A korábbi eredményt őrizzük meg.
A [platformpróba](PLATFORM_REVIEW_TEMPLATE.md) szerint távolítsuk el a régi
alkalmazást, ellenőrizzük a beállítások és modellek helyét, majd telepítsünk
újra és készítsük elő a modelleket. Az eredeti Testing7 videót ugyanezzel
a hangsávval, új kimeneti névvel és bekapcsolt lektori mentéssel futtassuk
a felületről. Ismételjük meg offline is. Rögzítsük a verziót, a commitot,
a futásidőt, az erőforrásigényt, a sávellenőrzést, a jelzéseket, az eredeti
hangon maradt beszéd idejét és a meghallgatás eredményét. A korábbi próbával
összevetve külön döntsünk a működés és a hangminőség elfogadásáról.

### 2026-12-19 — Kiadás előtti audit a Testing7 és Testing8 alapján

A [részletes audit](AUDIT-2026-12-19.md) ([#178](https://github.com/RobCZart82/AI-Video-Dubber/pull/178)) rögzíti a Testing8 eredeti hangon
maradt idejét, két reprodukált rövidítési hibát, a felületi visszajelzés és
a tárhelybecslés korlátait. A 348 helyi teszt mellett a két opcionális próba
külön sikerült. A javítások, a meghallgatás és az ismételt tiszta telepítés
nyitottak. Ez a változtatás csak dokumentációt érint.

### 2026-12-19 — A saját és a külső audit összevetése ([#179](https://github.com/RobCZart82/AI-Video-Dubber/pull/179))

Az [összevont audit és fejlesztési sorrend](AUDIT-2026-12-19.md) tartalmazza
az ellenőrzött külső és saját megállapításokat. A hiányzó vagy `N/A` videóhossz
és az `N/A` hanghossz szimulált metaadatokkal késői exporthibát okozott.
Első teendő az egységes időtartam-kezelés. A Testing7 új alapmérése után
következnek a narrációs és minőségi javítások, majd a tiszta telepítési próba.
A 349 helyi teszt és a külön modellpróba sikerült. A fejléc dátumát javítottuk.
Az exporthiba, a független meghallgatás, a fizikai Windows-próba és a
terjesztési felülvizsgálat nyitott.

### 2026-12-19 — Az időtartam egységes kezelése exportkor ([#180](https://github.com/RobCZart82/AI-Video-Dubber/pull/180))

Az előellenőrzés és az export közös függvénnyel számolja a sávhosszakat.
Hiányzó vagy `N/A` értéknél a konténer ideje használható. A kép kezdőeltérését
a konténer hosszához nem adjuk hozzá újra. A videósáv és a hangsáv két-két
szimulált metaadathibájával valódi FFmpeg-export készült, mindegyikben két
hangsávval. A 350 helyi tesztből 348 sikerült, két opcionális modellpróba kimaradt.
A hibás metaadatokat generált mintán helyettesítettük. A valós érintett fájlok
gyakoriságát és a hangminőséget ez a próba nem méri.

### 2026-12-19 — Testing7 új alapmérés ([#180](https://github.com/RobCZart82/AI-Video-Dubber/pull/180))

A telepített motor futtatható fájlja egyezett a kibontott `81e5f73` jelöltével.
A jobbkéztechnikát bemutató eredeti videó parancssori ismétlése lektori mentéssel
elkészült. A felismert 114,450 másodpercnyi időablakot a fordítás teljesen
lefedte, de 18 szakaszban összesen 34,490 másodperc maradt eredeti hangon
(30,14%). A korábbi felületi próba 17 szakaszának összideje továbbra is
ismeretlen. Az eltérés okát ismételt szintézissel kell vizsgálni.
Öt fordítási jelzés érkezett. A 00:01:27,280–00:01:27,760 ablak zenei
besorolását hallás alapján ellenőrizni kell. A 29. csoport 1,238× jelzett
tempó mellett is kiesett, ezért a gyorsítás utáni tényleges hanghosszt is
mérjük. A privát részletes napló és a feliratok helyben maradtak.

### 2026-12-19 — Tagadás megőrzése és folytatási mentések ([#181](https://github.com/RobCZart82/AI-Video-Dubber/pull/181))

A magyar rövidítő az előtte álló tagadószók esetén a mondathatárig
meghagyja az érintett fordulatot. Mindkét auditpélda változatlan maradt.
A későbbi tagadás és az új mondat külön próbát kapott. A szabály óvatos,
így egyes mondatok hosszabbak maradhatnak. A jelentéshűség és az időkeret
valós hangmintás ellenőrzése nyitott.

A folytatáshoz az FFmpeg és FFprobe verzióját a működő `-version` kapcsolóval
kérjük le. A kimenet UTF-8 dekódolása helyettesíti a hibás bájtokat.
A mentés saját ideiglenes könyvtárat használ. A normál visszaállítási kísérlet
után a jelölőfájl takarítása sikerült, a korábbi ideiglenes fájl érintetlen maradt.
A módosult azonosító miatt korábbi mentésből újraszámításra lehet szükség.
A 353 helyi próbából 351 sikerült, két opcionális modellpróba kimaradt.
Fizikai magyar Windows-környezetben még szükséges az ellenőrzés.

A további auditpontok közül vizsgálandó a rövid hangablakok középső
keverési aránya, a mintánál rövidebb időközök kezelése, a vakpróba
hiányos időadatai, az időkorlát és a negatív számok CSV-megjelenítése.
A szimmetrikus átmenetből hallható kattanást nem igazoltunk. A WAV-célfájlt
a takarítás már nyilvántartja. A CSV előtti tabulátort és kocsivisszát a
meglévő ellenőrzés figyelembe veszi.

### 2026-12-19 — A régi átirat és a csonka hangblokkok kizárása ([#182](https://github.com/RobCZart82/AI-Video-Dubber/pull/182))

A v5 javaslat 12.1 és 13.2 pontját ellenőriztük. A rövid ablak TXT-je
korábban megmaradhatott, amikor egy hosszú ablak üres SRT-je után a Whisper
újrapróbálkozása nem írt új TXT-t. A két ablakra azonos mondat kerülhetett.
Most minden kísérlet előtt a ténylegesen várt fájlt töröljük az ideiglenes
mappából. Hiányzó eredménynél a feldolgozás jelzi az ablakot és a próbálkozást.
Az üres fájl továbbra is a felismerés újrapróbálási szabályát követi.

A felismertetés és az MRX közös ellenőrzéssel utasítja el a hiányos PCM-blokkot.
A 13.1 szerinti 16 kHz-es mono, 16 bites ellenőrzést a beszéddetektor már végzi.
A régi átirat és a csonka beszédablak tesztje a módosítás előtt elbukott.
A javítás után a sztereó blokk próbájával együtt 356 tesztből 355 sikerült,
egy opcionális próba kimaradt. A Whisper kimenethiányát szimuláltuk, a hiba
valós gyakoriságát és a hangminőség változását nem mértük.

### 2026-12-19 — Időablakok ellenőrzése a közös kezdőpont igazítása után ([#183](https://github.com/RobCZart82/AI-Video-Dubber/pull/183))

A #182 beolvadt az öt sikeres ellenőrzés után. A Testing7 igazított
bemenetéből valódi Whisperrel 34 ablakból 33 kapott átiratot. Az angol
SRT bájtra egyezett az alapméréssel.

A v5 lista 6.3 pontjához a program az igazított hang végéhez is ellenőrzi
a már beolvasott lektorált feliratokat és a védett bemutatókat. A két
szimulált határesetben a hangsáv 3000 helyett 2999 ms hosszú lett.
A program mindkét esetben a feldolgozási lépések előtt leállt, kimenet nélkül.
357 helyi tesztből 355 sikerült, két opcionális modellpróba kimaradt.
Valós hangon az eltérés gyakoriságát nem mértük.

### 2026-12-19 — Az eredeti hangon maradt szakaszok összideje ([#184](https://github.com/RobCZart82/AI-Video-Dubber/pull/184))

Sikeres export után az egyszerű mód a darabszám és első időpont mellett
az eredeti hangon hagyott szakaszok összidejét és a magyar feliratozott
időhöz viszonyított arányát is jelzi. A nevező a magyar feliratok időtartamának
összege, a köztük lévő szünetek nélkül. Ez az időarány a narrációból kimaradt
ablakokat méri. A ténylegesen hallható angol beszéd hossza, az áthallás és
a fel nem ismert beszéd külön vizsgálandó.

A tesztek ellenőrzik az időösszeget, a darabokban érkező jelzést, a két
nyelvet, a hosszú naplót és az új feladat előtti törlést. A 357 helyi
próbából 355 sikerült, két opcionális modellpróba kimaradt. A két kézikönyv
és PDF frissült, a PDF-ellenőrzés sikerült. A változás a hangot nem módosítja.

### 2026-12-19 — Túl hosszú összevont narráció külön újrapróbálása ([#185](https://github.com/RobCZart82/AI-Video-Dubber/pull/185))

A szünetvédett automatikus narráció az időkeretből kilógó összevont csoportot
egyszer újrapróbálja az eredeti felirategységekre bontva. Csak az egyenként
sem illeszthető időszakok maradnak eredeti hangon. A tempóhatár és az eredeti
időablakok változatlanok. A regressziós próba a visszanyert mondat kezdését
és a kimaradt első rész csendjét is ellenőrzi. 358 helyi próbából 356 sikerült,
két opcionális modellpróba kimaradt.

A mentett feliratokkal és a fejlesztői Imre modellel végzett narrációs
próbán a Testing8 14 sikertelen csoportjából 8 felirategység, összesen
30 másodpercnyi időablak fért be külön. Az adott futásban 117 szakasz,
691 másodperc maradt eredeti hangon. A Testing7 során nem volt bontás,
19 szakasz, 39,07 másodperc maradt ki. A szintézis futásonként változhat.
A 30 másodperc az azonos futásban megmentett ablakok összege, a korábbi
méréshez képesti javulás külön vizsgálandó. Teljes export és meghallgatás
még szükséges. A privát feliratok és hangok helyben maradtak.

## Következő mérföldkövek

A 0.1.9-es módosítások elkészültek, a későbbi szakaszok nyitottak. A verziók a munka tervezett sorrendjét jelölik. A javítás mellé kerüljön a hibát előidéző próba, majd a naplóba az eredmény és a kapcsolódó PR. A felület változásait mindkét kézikönyvben kövessük.

### Egyszerű kezelés és tartalomérzékeny időzítés

**2026-12-19 · Fejlesztési koncepció · [#188](https://github.com/RobCZart82/AI-Video-Dubber/pull/188)**

Az első nyilvános kiadásban az egyszerű munkamenet élvez elsőbbséget a
videóstúdió jellegű szerkesztővel szemben. A felhasználó kiválasztja a videót
és a mentés helyét, majd elindítja a szinkront. Az időzítést és a hangvédelmet
a motor tervezze meg automatikusan. A főablakban elég az eredmény és az
ellenőrzendő időpontok. A részletes indoklás a lektori jelentésbe kerüljön.
A kézi szerkesztés későbbi, opcionális lehetőség.

**Példa.** Húsz másodperc angol magyarázat után tíz másodpercnyi halk
háttérzaj következik, majd gitárbemutató indul. Ha az első öt másodperc
biztonságosan használható, a 25 másodperces magyar magyarázat természetes
tempóban elfér. A háttér végig hallható marad, a gitár az eredeti időpontban
szólal meg. A beszéd hiánya önmagában még nem igazolja, hogy a szünet szabad.

1. Először a csendeket mérjük fel. A kézzel védett részek, más beszélők,
   ének, halk pengetések, lecsengések, fontos hanghatások és a gyakorlásra
   hagyott szünetek maradjanak szabadon a magyar beszédtől. Bizonytalanság
   vagy sikertelen elemzés esetén maradjon a jelenlegi szünetvédelem.
2. A teljes magyar szöveg tényleges felmondási idejéből induljunk ki.
   Előbb a következő szünetet használjuk, majd szükség esetén kezdjünk
   korábban, ha a képi magyarázat ezt megengedi. A szomszédos mondatok
   ugyanazt az időt csak egyszer használhatják fel. Csak ezután jöjjön enyhe
   gyorsítás, jelentéshű tömörítés, végül eredeti hang és lektori jelzés.
3. Helyben futó AI-val vizsgáljuk meg a háttérzaj és a védendő hangok
   elkülönítését. A teljes videó időtervét ellenőrizzük újra export előtt.
   Modellválasztás előtt mérjük a téves besorolásokat és az erőforrásigényt,
   ellenőrizzük az offline működést és a terjesztési feltételeket.

**Elfogadási próba.** A Testing7 és Testing8 azonos részletein hasonlítsuk
össze a jelenlegi és a tervezett időzítést. A lektori jelentés rögzítse az
eredeti és az új időhatárokat, a döntés indokát, a gyorsítást, a rövidítéseket
és az eredeti hangon maradt szakaszok összidejét. A kézzel megjelölt védett
részekre egyetlen új narráció sem lóghat rá. Független vakpróbán ellenőrizzük
a gitár lecsengését, a beszéd természetességét, a jelentést és a képhez
igazodást. Ez a bejegyzés terv, a motor működése változatlan. A napló és az
ütemterv összhangját ellenőriztük, a hangpróbák még hátravannak.

### 0.1.9-dev – Javítások és ellenőrzési feltételek

| Tétel | Teendő és elfogadási feltétel |
|---|---|
| AVD-003 · magas · kódszinten kész | A [#81-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/81) teszteli a zenei és műszaki jelek megőrzését a kézi fordítási kulcsban és tartalmi ellenőrzésben, köztük a „Play C#.” / „Play C.”, 5% / 5, 1/2 / 1 2, ≥ / ≤ és 10+3 / 10-3 párokat. Kézi, új témájú vakpróba továbbra is szükséges. |
| AVD-005 · közepes · kódszinten kész | A [#86-os PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/86) automatizált próbája lefuttatja a sikeres, sikertelen, majd újra sikeres hangmintát; hiba után a régi WAV nem választható ki, a következő siker az új fájlt nyitja meg. A Core, macOS és Windows ellenőrzés zöld. |
| AVD-006 · közepes · kódszinten kész | Az eltűnt kimenet, az operációs rendszer elutasító válasza és a sikeres megnyitás eseteit a `tests/test_simple.py` ellenőrzi; kézi macOS/Windows próba még szükséges. |
| AVD-007 · közepes · kódszinten kész | Az egyszerű mód `--protect-gaps` kapcsolóval nem engedi a narrációt a szünetekbe. Az időzítési tesztek és mindkét kézikönyv ezt a korlátot követi; valós hangszerbemutatón kézi meghallgatás még szükséges. |

### 0.1.10-dev – A forráshang kiválasztása és a munka folytatása

1. **AVD-004 · magas · automatizáltan ellenőrizve, valós platformmintán még nyitott.** Az egyszerű mód a modellek és mentések ellenőrzése előtt vizsgálja az MP4 kép- és kiválasztott hangsávját, kezdőidőpontját, mono/sztereó csatornaszámát és becsült szabadhely-igényét. Hang nélküli, többcsatornás vagy nem nulláról induló hangnál megáll. A kép első képkockája az első másodpercen belül indulhat. A kép és a hang végpontjának egy másodpercnél nagyobb eltérése hibát ad; kisebb eltérésnél a tárhelybecslés a hosszabb idővonallal számol. Hiányos stream-metaadatnál a fájl, majd a videósáv hossza a visszaesés. A mockolt esetek és a [#95-ös valós FFmpeg/FFprobe próbafájl](https://github.com/RobCZart82/AI-Video-Dubber/pull/95) ellenőrzi a lefedett ágakat. A becslés közelítés, nem garantált felső korlát. Valós, hosszú videón és mindkét platformon kézi hibaüzenet-próba még szükséges. A többcsatornás munkapéldány sztereóra keverése későbbi lehetőség.
2. **AVD-002 · magas · automatikusan ellenőrizve, valós platformmintán még nyitott.** Az egyszerű mód az egyetlen angol címkéjű mono/sztereó sávot választja, egyébként pedig felajánlja a támogatott sávokat. A kiválasztott abszolút stream indexet az átirat, a szeparáció, a háttérmegőrzés és az export is használja; a folytatási mentés az indexhez kötött. A [#92-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/92) mindkét sáv-sorrendet és a hiányzó címkéknél kért felhasználói választást ellenőrzi. A #93-as regresszió ugyanazon bemenetből bitazonos PCM-et vár a Whisper-feldolgozás előtt. A teljes, valós bemeneten végzett feldolgozás és a kép/eredeti hangsáv bitazonosságának ellenőrzése mindkét platformon még szükséges. Az összes további sáv megtartása külön bővítés.
3. **AVD-008 · közepes · kódszinten kész.** A folytatás azonosítója tartalmazza a kiválasztott sávot, a feldolgozási beállításokat, valamint a Python, FFmpeg, Whisper, Piper, Torch és Transformers verzióját. Sáv- vagy motorváltáskor ne töltsünk vissza elavult részeredményt. Változatlan környezetben működjön a folytatás és a siker utáni takarítás. A [#84-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/84) célzott folytatási próbái, a Core tesztek és a macOS/Windows előnézet zöldek; kézi hosszú videós próba továbbra is szükséges.

### 0.1.11-dev – A kimaradt beszéd kimutatása

**AVD-001 · magas · implementálva, valós mintán ellenőrizendő.** A VAD-ablakok a folytatási mentésbe kerülnek. Az üres felismerés egy ismételt próbát kap; a felismert/észlelt és lefordított/felismert időarány külön jelenik meg. A zenei és bizonytalan ablakok, valamint az időkorlát miatt eredeti hangon maradó szakaszok időbélyeggel naplózódnak. A [#85-ös PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/85) és a [#87-es PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/87) beolvadtak zöld CI-vel. A kézi annotációs mérőeszköz elérhető; valós mintán futtatás és meghallgatás még hiányzik.

**Elfogadási próba.** Három egyenként 900 ms-os ablakból a középső üres. A felismerési lefedettség 1800/2700 ms, a fordításé lehet 1800/1800 ms. A hiány időpontja és oka a felületen és a naplóban újraindítás után is visszakereshető. A VAD által fel sem ismert beszédet külön, kézzel jelölt mintán mérjük.

### 0.1.12–0.2.0 – Hangminőség, fordítás és telepítés

| Szakasz | Feladat | Elfogadási próba |
|---|---|---|
| 0.1.12 | [Háttérhang és áthallás](AUDIO_PRESERVATION.md) | Az AVD-001 jelentésével különítsük el a kihagyott beszédet az MRX után megmaradó hangtól. Azonos részleteken hasonlítsuk össze a jelenlegi −6 dB és 35 ms beállítást az adaptív változattal. Jegyezzük fel az angol szóvégeket, a zene halkulását és a hangszerhangok sérülését. |
| 0.1.13 | Összefüggő fordítás és helyi AI-lektor próbája | A korábbi teljes mintamondatokat különítsük el az általános szabályoktól. Folytassuk a [modellmérést](TRANSLATION_EVAL.md) Windows x64-en és M1-en. Vakpróbán ellenőrizzük az új anyagokat, a beszélőváltást, a töredékek összekapcsolását és a kézi javítások megőrzését. Lektorhiba esetén maradjon a fordítás figyelmeztetéssel. |
| 0.1.14 | [Tartalomérzékeny időzítés](#egyszerű-kezelés-és-tartalomérzékeny-időzítés) és exportellenőrzés | Először próbáljuk ki a biztonságos időbővítést. Rövidítés előtt és után ellenőrizzük a tagadást, számokat, árakat, egységeket, neveket, kihagyásokat és hozzáadott állításokat. Időponttal jelöljük az eltéréseket. Mérjük a hangerőt, csúcsszintet és időbeli elcsúszást, majd hallgassuk meg a problémás részeket. |
| 0.2.0 | Teljes egyszerű mód macOS és Windows alatt | Tiszta telepítésből, dokumentált modellbeállítással és rögzített platformfüggőségekkel induljon új, offline feldolgozás rövid oktatóvideón, a 14:24-es és az 55:21-es interjún. Mérjük a futásidőt, csúcsmemóriát és tárhelyet. Ellenőrizzük a megszakítást, a hangsávváltást, a kép és az eredeti hang egyezését, valamint a magyar beszéd természetességét. |

A telepítés előkészítése a hangminőségi munkával párhuzamosan indulhat. Rögzítsük a modellek verzióját, licencét és ellenőrzőösszegét. Nyilvános terjesztés előtt komponensenként ellenőrizzük a [terjesztési feltételeket](DEPENDENCIES.md). A gyors automatikus tesztek mellett külön futtassunk valós modellekkel végzett próbát mindkét platformon.

### A nyelvi próba menete

1. A Knopfler-részlet maradjon ismert hibákat ellenőrző minta. A döntéshez külön, a szabályok írásakor nem használt interjú, műszaki oktatóanyag és hétköznapi beszélgetés is kell.
2. Azonos átiratból, azonos hanggal készüljön minden változat. Külön jegyezzük fel a felismerési, fordítási, kiejtési és időzítési hibákat. A teljes átiratból tervezett témavázlat és névjegyzék segítse a következetes szóhasználatot.
3. A hallgató jelölje meg, melyik változat természetesebb, majd az angol eredetivel is ellenőrizze a jelentést. A jelentést megfordító hibát akkor is rögzítsük, ha a mondat szépen hangzik.
4. A naplóba a verzió, mintaazonosító, időpont, tapasztalat és döntés kerüljön. A privát média és a géphez kötött konfiguráció maradjon a repository-n kívül.

## Korábbi állapot – 2026. december 13.

**0.1.6 – első mérés.** Elkészült a [helyi fordítómodellek összehasonlítása](TRANSLATION_EVAL.md). A Windows-próba és a független vakértékelés még nyitott.

**Alkalmazás 0.1.5-dev · Fejlesztői előzetes.** A következő cél a természetes, jelentéshű magyar beszéd. A nyilvános béta időpontja nyitott. A korábbi dátumozott bejegyzések az akkori állapotot őrzik.

| Beolvasztott változás | Ellenőrzött eredmény | Még ellenőrizendő |
|---|---|---|
| [#64](https://github.com/RobCZart82/AI-Video-Dubber/pull/64) · 0.1.3 | A napló összecsukásakor helyreáll a normál ablak magassága. Mindkét nyelven automatizált méretpróba készült. | Ismételt kézi próba macOS és Windows alatt. |
| [#65](https://github.com/RobCZart82/AI-Video-Dubber/pull/65) · 0.1.4 | A 14:24-es interjú új narrációja és exportja elkészült. A kép és az első hangsáv változatlan maradt. | Tiszta telepítésből induló teljes futás. A próbában korábbi átiratot, fordítást és hátteret használtunk. |
| [#66](https://github.com/RobCZart82/AI-Video-Dubber/pull/66) · 0.1.5 | A 43 másodperces összehasonlítás hat beszédablaka elfért. 145 helyi teszt és hat GitHub-ellenőrzés sikerült. | Meghallgatás, új témák, teljes hosszúságú fordítás. Az 55:21-es interjúból eddig csak résztesztek készültek. |

**Döntés.** A megfelelő időzítés önmagában nem igazolja a fordítás minőségét. A 0.1.4-es videó hangját a felhasználó jónak találta, de a mondatok töredezettek voltak. A „hordóházi zongorajátékos” helyett ebben a szövegben a „blueszongorista” természetesebb. A 0.1.5 szótári szabályokkal javít néhány esetet. Az OPUS-MT továbbra is az elsődleges fordító. Általános AI-lektor még nincs.

## Projektcél

Ingyenes, GPL-3.0-or-later licencű, helyben futó, nyílt forrású videószinkronizáló alkalmazás Windows és macOS rendszerekre. Elsődleges felhasználás: idegen nyelvű oktatóvideók és hangszerészeti, hangtechnikai bemutatók magyar szinkronja. Hosszú távú végcél: nemzetközi, többnyelvű videószinkronizálás, amely a világ különböző nyelveit beszélő felhasználók számára is hasznos; nem korlátozódik a magyar célnyelvre.

## Felhasználói dokumentáció — kiadási követelmény

2026-12-09: a fő README legyen egyszerű, hétköznapi felhasználóknak szóló, a többi RobCZart repository letisztult felépítésével összhangban. Külön angol és magyar főoldal; a részletes telepítési, parancssori és fejlesztői leírás külön dokumentumban marad. A két külön felhasználói kézikönyv előzetese elkészült: [angol](../user/USER_MANUAL_EN.md), [magyar](../user/USER_MANUAL_HU.md). A végleges, képernyőképes, közérthető telepítési és használati útmutató az első nyilvános telepítős kiadás előtti P0 cél; mindkét nyelven a ténylegesen tesztelt funkciókat, hibaelhárítást, hangsávváltást és háttérhang-megőrzést ismertesse. A felület képernyőképei és a szerzői SVG-arculat a tényleges integráció után kerüljenek a főoldalra.

## Fejlesztési napló

### 2026-12-09 — Repository rendezése
- A felhasználói kézikönyvek a `docs/user/`, a technikai dokumentáció és a napló a `docs/development/` mappába kerültek. A gyökérben a fő README, licenc, futtatási belépési pontok és konfiguráció maradnak.
- A tesztek a `tests/` csomagba kerültek; a megszokott `python -m unittest -v` parancs megmarad. Az `archive/` csak megőrzendő elavult anyagoknak szolgál, aktív kódot nem tartalmaz.
- A dokumentumok relatív hivatkozásait az új útvonalakhoz igazítjuk; a futtatási parancsok továbbra is a repository gyökeréből értendők.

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

### 2026-12-09 — második valós teszt: Fender Noiseless, tanulságok és regressziós terv
- Helyi Mac M1, 8:14,28 hosszúságú 1080p/30 fps oktatóvideó; Whisper.cpp base.en, OPUS-MT, Piper Imre, MRX (CPU, 8 s blokk, 1 s kontextus), FFmpeg. Kísérleti szkriptekkel, nem a teljes kiadási GUI-val. Két kimenet: nyers automatikus és nyelvileg felülvizsgált magyar szinkron, mindkettőben eredeti angol hangsáv.
- Mért adatok: Whisper 32,93 s, 177 ASR cue → 83 mondatközeli fordítási egység; MRX végigfeldolgozta a 494,3 s sztereó hangot. A maszkon kívül 26,44 s eredeti háttér-PCM változatlan volt a keverés előtti ellenőrzésben; ez nem állítás az AAC-kódolt végtermék vagy a beszéd alatti szeparáció minőségéről. A felülvizsgált MP4 képe és eredeti angol hangsávja stream SHA-256 szerint egyezett az eredetivel; magyar AAC dekódolása hibamentes, alapértelmezett magyar nyelvjelölés, fejezetek megmaradtak. Keverés csúcsértéke 0,845 (felülvizsgált), 0,903 (automatikus), 0 limitált minta mindkettőnél.
- Megfigyelt fordítási hibák: egy bevezető mondat kimaradt; műszaki szavak és összefüggések téves fordítása (pickup → hangszedő, hum → mágneses búgás, dummy coil → kompenzáló tekercs, shielding → árnyékolás). Kontextusos mondatcsoportosítás önmagában nem elég. P0: forrásmondatok lefedettsége, számok/mértékegységek, tagadás, márka- és tulajdonnevek ellenőrzése; P1: nyelvpár- és szakterületspecifikus szerkeszthető szótár, jóváhagyott fordítások, kiejtési szótár. Bizonytalan részek jelzése, ne némán hagyjon ki vagy találjon ki szöveget.
- Időzítés: az automatikus narráció maximum 1,82×, a felülvizsgált maximum 1,58× gyorsítást igényelt; 1,5× felett rendre 2 és 3 egység, 1,3× felett 3 és 12. Ezek kért gyorsítások, nem hallás alapján megállapított minőség. P0: figyelmeztetés magas tempónál (kezdeti heurisztika 1,3×), rövidebb jelentéshű újrafogalmazás, szomszédos szabad idő óvatos használata, végső PCM-hossz ellenőrzése; ne vágjuk le csendben a mondat végét. Bemutatóhangra ne nyúljon át a narráció.
- P0: a beszédmaszk és a fordítási ablak külön kezelése, VAD + ASR összevetése, kézzel védhető demonstrációs intervallumok. Kiemelt meghallgatási pontok: 00:09–00:13 neonlámpa/búgás; 03:46–04:03 búgási szintkülönbségek. Beszéd alatt MRX háttér, beszédmentes részekben eredeti; mérjük a beszédmaradékot, a gitárhang és a búgás spektrális/szintkülönbségét, blokkhatárokat, átmeneteket, sztereót. Az MRX teljes futása igazolt, nem a szeparáció hallható minősége; felhasználói meghallgatás még hátravan.
- P1: projektfájl és fázisonkénti cache (forrás SRT, fordítás, szerkesztett szöveg, beszédmaszk, narráció, háttér); egyetlen hibás mondat újragenerálása teljes videó újrafeldolgozása nélkül. GUI-ban eredeti/fordított szöveg, időzítés, A/B próbahallgatás, kézi javítás, hibajelzés és minőségjelentés.
- Regressziós teszt minden jelentős változtatás után: ugyanazok a helyi jogosult minták, modellverziók/hash-ek, időzítési és fordítási hibaszám, tempóeloszlás, PCM-csúcs, stream hash, VAD/maszk lefedettség, feldolgozási idő, memória és felhasználói hallásértékelés. Saját szintetikus vagy saját felvételű külön beszéd/zene/hangszer sávokból készített fixture a CI-hez; harmadik fél videója és átirata nem kerül nyilvános repository-ba.
- Következő: a fenti hibákból prioritásos feladatok; elsőként fordítási lefedettség és időzítés validálása, majd védett demonstrációs ablakok és referenciaalapú MRX minőségmérés. A jelen teszt nem igazolja az egykattintásos GUI, több beszélő vagy többnyelvű fordítás készültségét.

### 2026-12-09 — Fender teszt: felhasználói meghallgatás
- Robert mindkét magyar változatot meghallgatta. A felülvizsgált fordítás nyelvileg jobb és szakmaibb; a két változat hangzását egyformának ítélte.
- Mindkettőben a magyar narráció alatt szűrt, enyhén glitch-szerű, csilingelő eredeti angol beszéd hallható. Nem túl zavaró, inkább dokumentumfilmes voice-over hatású. Ez felhasználói hallásértékelés, nem objektív szeparációs mérés.
- P0 hibajelenség: a magyar szinkronsávban hallható beszédmaradék és szeparációs műtermék. A tiszta szinkron célja az idegen beszéd eltávolítása úgy, hogy a bemutatott hangok megmaradjanak. Lehetséges ok az MRX tökéletlen szeparációja vagy a beszédmaszk pontatlansága; elkülönített diagnosztikai teszt szükséges.
- Tervezett javítás: beszédmaradék és spektrális műtermékek mérésére külön referenciasávos teszt; VAD/ASR határok és MRX háttér külön meghallgatása; opcionális, csak beszédablakon belüli további csillapítás vagy második szeparációs lépés összehasonlítása. A háttér globális elnémítása/szűrése nem elfogadható, mert elveszhet a bemutatott gitárhang és brumm.
- Később opcionális dokumentumfilmes voice-over mód (eredeti beszéd tudatosan és szabályozható szinten alákeverve), külön a tiszta szinkrontól. A jelenlegi beszédmaradék nem tekinthető ilyen funkciónak.
- Elfogadás: azonos Fender részleteken A/B meghallgatás; kisebb angol beszédmaradék és csilingelés, érthető magyar szöveg, demonstrációs hangok változatlanul megőrizve. Mérési célértékek a külön sávos referencia alapján határozandók meg. A javítás még nem készült el.

### 2026-12-09 — Beszédablakon belüli háttércsillapítás
- Kísérleti CLI: `--bed-gain-db` (-60…0 dB, alapérték 0), kizárólag maszk és szeparált háttér együttes használatakor. A maszkon kívüli PCM változatlan, az átmenetek megmaradnak.
- Ez nem új AI-szeparáció: a beszéd alatti zene és effekt is halkul. A cél a maradványhang szabályozható mérséklése, nem automatikus minőségi javulás ígérete.
- Szintetikus regressziós tesztek: pontos minták, átmenet, változatlan maszkon kívüli tartomány, érvénytelen értékek elutasítása. Valós Fender A/B meghallgatás továbbra is szükséges; GUI vezérlő később.

### 2026-12-09 — Grafikus háttérszint-szabályozás
- A Fender PCM-próbán −12 dB beállítással −11,9996 dB mért csillapítás, 27,10 másodperc maszkon kívüli hang mintapontosan változatlan. Meghallgatás továbbra is szükséges.
- Az export grafikus felületén kódból felépített −60…0 dB szabályozó, alapérték 0. Csak beszédmaszk és háttér együttes megadásakor aktív; bármelyik törlése visszaállítja 0-ra. A kézikönyvek mindkét nyelven frissültek.
- A grafikus teszt ellenőrzi az engedélyezést, a visszaállítást és a CLI-paraméter átadását.

### 2026-12-09 — Fordítás időzítési lefedettsége
- Új offline, modellfüggetlen ellenőrző: `translation_review.py`. Jelzi a forrásban lefedetlen időintervallumokat és a célszöveg forráson kívüli intervallumait; támogatja a csoportosított és szétbontott feliratokat.
- Nem igazolja a fordítás jelentéshűségét vagy a tényleges beszéd jelenlétét; a szöveges ellenőrzés és a védett demonstrációs intervallumok továbbra is szükségesek.
- Egységtesztek: teljes, részleges, üres és átfedő időbeli lefedettség. A CLI kizárólag jelentést ad, nem módosít fájlt.
- Fender helyi próba: mindkét fordításnál 177 forrás- és 83 célcue, 467180 ms forrásidő, 100% időbeli lefedettség, 0 ms forráson kívüli idő. A korábban észlelt tartalmi kihagyás ettől még nem kizárt; külön jelentésellenőrzés szükséges.

### 2026-12-09 — Számadatok ellenőrzése
- Az időzítési jelentés kiegészült az explicit számjegyes tokenek összehasonlításával, időben összefüggő cue-csoportonként. Az ismétlések és az eltérő számok is figyelmeztetést adnak.
- A jelzés tájékoztató: eltérő tizedesjel, betűvel kiírt szám, átváltás és egyéb helyes fordítás is eltérést okozhat. Nem automatikus javítás, nem jelentéshűségi garancia; a kilépési kód változatlan.
- Tesztek: csoportosítás, szétbontás, ismétlés, szomszédos cue-k, tizedesjel és hiányzó fordítás.

### 2026-12-09 — Grafikus fordításellenőrzés
- A narrációs szakaszban opcionális angol SRT és kódból felépített ellenőrző gomb. A jelentés időzítési lefedettséget, hiányzó és többletintervallumokat, számeltéréseket mutat.
- Közös fájlbeolvasó a CLI és GUI számára; az ellenőrzés nem módosít fájlt, nem igényel modellt, nem akadályozza a narrációt. A teljes jelentés megmarad a részletekben.
- GUI regressziós teszt: hiányzó bemenet, eltérés, láthatóság, navigáció. Mindkét felhasználói kézikönyv frissült.

### 2026-12-09 — Védett demonstrációs intervallumok, első lépés
- A speak parancs opcionális `--protected-srt` bemenete kézzel jelölt, beszédmentes demonstrációkat tartalmaz. Minden átfedő narrációs cue a szintézis előtt hibát eredményez; az érintkező határok megengedettek.
- Nem vágunk le automatikusan szöveget és nem változtatunk időzítést. Az export hangmegőrzése külön, ellenőrzött beszédmaszkot igényel; a védelem még nem exportgarancia.
- Tesztek: teljes és részleges átfedés, érintkezés, több intervallum, üres védelem és szintézis előtti elutasítás. Következő: a beszédmaszk és export ellenőrzése, GUI.

### 2026-12-09 — Védett export
- Opcionális `export --protected-srt`: beszédmaszk kötelező, annak átfedése hibát ad. A védett helyen a 16 bites PCM narráció tényleges mintái nullák kell legyenek; az eredeti audiohatáron túli védelem elutasítva.
- Az eredeti háttér a védett szakaszon változatlan a köztes PCM-ben; a végső AAC és limiter miatt nem garantált mintapontosság. Nincs automatikus szöveg vagy hangvágás. A GUI és valós meghallgatás nyitott.

### 2026-12-10 — Védett szakaszok grafikus fájlkiválasztása
- A narráció és export közös opcionális SRT mezőt kapott, amely megmarad a két szakasz közötti váltáskor. Exportnál beszédmaszk nélkül nem indul a feldolgozás.
- A CLI ellenőrzések változatlanok, új függőség nincs. Mindkét kézikönyv frissült; az időintervallumok beépített szerkesztése és automatikus felismerése még nyitott.
- GUI teszt: láthatóság, mező megőrzése, paraméterátadás, hiányzó maszk, opcionális működés.

### 2026-12-10 — Beépített demonstrációs SRT-szerkesztő
- Kódból felépített párbeszédablak a narráció és export szakaszban. Meglévő SRT betöltése, kézi szerkesztés, időzítés ellenőrzése és kizárólag új névre mentés; siker esetén a közös mező automatikusan frissül.
- Még nincs vizuális idővonal vagy automatikus felismerés. Teszt: hibás SRT, mentés, felülírás elutasítása. Kézikönyvek frissítve.

### 2026-12-10 — Több beszélő: első integráció
- Robert kérésére a diarizáció előre került P0 prioritásra.
- Opcionális JSON beszélő-manifeszt: minden célnyelvi feliratblokkhoz egy beszélő, minden beszélőhöz helyi Piper modell. Ellenőrzés szintézis előtt, alapértelmezett egyhangos működés változatlan.
- Automatikus diarizáció, átfedő beszéd, fordítási blokkok beszélőhatárainak megőrzése és GUI még nyitott. Új függőség nincs.

### 2026-12-10 — Termékkoncepció: Simple / Extended és Balanced alapprofil
- Robert döntése: az alkalmazás alapértelmezésben kompakt Simple Mode, néhány kattintás (videó, célnyelv, indítás). Egy lenyitható Extended Mode ugyanazon projekten és feldolgozómotoron dolgozik, a beállítások és eredmények elvesztése nélkül.
- A Simple Mode alapértelmezett profilja Balanced: a legtöbb gyakori videótípushoz jó, mérhető kompromisszum a fordítás pontossága, természetes beszéd, időzítés, háttérmegőrzés, futásidő és memóriaigény között. Nem fix, előzetesen optimálisnak tekintett paraméterek: a konkrét értékeket referenciaanyagokkal és meghallgatással kalibráljuk.
- Automatikus nyelv- és beszélőfelismerés, stabil hang-hozzárendelés, fordítás, beszédleválasztás, bemutatóhangok megőrzése, időzítés és hangerő; az eredeti hangsáv választható marad. Bizonytalan vagy hibás eredménynél érthető figyelmeztetés, javítási lehetőség; nincs néma mondatkihagyás vagy automatikus forrásfelülírás.
- Extended Mode: videó-előnézet, hullámformák, idővonal, beszélőnkénti hangok, szövegjavítás, keverés, védett intervallumok, részleges újragenerálás és modellparaméterek. A Balanced értékek visszaállíthatók. Kódalapú GUI, saját SVG, világos/sötét téma.
- Kalibrációs készlet: egy- és többbeszélős tutorial, hangszeres/zenei bemutató, interjú, zajos felvétel, hosszabb videó; több nyelvpár és eltérő hardver. Vizsgálat: fordítás jelentéshűsége, beszédmaradék, hangbemutató megőrzése, narráció érthetősége, időzítés, clipping, futásidő/memória, valamint kezdő felhasználó feladatvégzése. A profil verziózandó, változtatásai regressziós tesztet igényelnek.
- Ez elfogadott terv, nem kész funkció. A P0 többbeszélős motor fejlesztése folytatódik; az egykattintásos folyamat csak a szükséges komponensek ellenőrzése után adható ki.

### 2026-12-10 — Felhasználói tájékoztatás az AI korlátairól
- Mindkét nyelvű kézikönyv külön fejezetben ismerteti a hangszétválasztás, beszédfelismerés, fordítás és szinkron korlátait, valamint a jelenleg elérhető javítási lehetőségeket.
- Kiadás előtt külön angol és magyar PDF a felülvizsgált kézikönyvekből; a korlátok aktualizálása valós tesztek alapján, a Simple és Extended módra egyaránt. A PDF-ek még nem készültek el.

### 2026-12-10 — Első publikus béta: Simple Mode (kiadási fókusz)
Robert döntése alapján az első kisebb cél a használható egyszerű béta, nem a teljes szerkesztő. Javasolt verzió: 0.1.0-beta.1 (még nincs kiadva). A már elkészült fejlesztői CLI és kézi ellenőrző eszközök megmaradnak, nem kell törölni őket.
 
**Kiadási kapuk (P0):**
- [ ] Kódból épített kompakt Simple Mode: videó kiválasztása, célnyelv, indítás, folyamatjelzés, érthető hiba és megszakítás; kész videó megnyitása. Nincs Extended gomb az első bétában.
- [ ] Automatikus helyi feldolgozás az első igazolt nyelvpáron (angol → magyar): átirat, fordítás, időzített narráció, háttérmegőrzés és két hangsávos MP4. Az eredeti fájl érintetlen marad. A nem támogatott nyelvek ne legyenek választhatók.
- [ ] Balanced profil: valós referenciaanyagokon ellenőrzött alapértékek, nincs csendes mondatkihagyás vagy túlvezérlés. Beszédmentes demonstrációk megőrzése és beszédmaradék vizsgálata.
- [ ] Több beszélő felismerése továbbra is kiemelt motorfejlesztés; ha nem éri el a megbízható béta minőséget, a kiadás egybeszélős anyagokra korlátozható, a korlát egyértelmű jelzésével. Nem ígérünk automatikus diarizációt a tesztek előtt.
- [ ] Helyi modellek és függőségek ellenőrzött licencével, reprodukálható verziókkal, fizetős API nélkül; egyszerű első indítás és modelltelepítés.
- [ ] Natív macOS Apple Silicon és Windows x64 telepítési/futtatási próba (csak igazolt platformra publikálható csomag); valós oktatóvideó, zenei bemutató, hosszabb anyag, hibakezelés, hiányzó modell, megszakítás, eredeti hangsáv ellenőrzése.
- [ ] Zöld CI, külön angol és magyar PDF kézikönyv, ismert korlátok, egyszerű README és béta kiadási jegyzetek.

**Béta után:** Extended Mode, vizuális idővonal, hullámformák, sávonkénti szerkesztés, részleges újragenerálás, kézi hang- és modellválasztás, további nyelvek és fejlett keverési lehetőségek. Közös motor és projektadatok maradnak; nincs két külön alkalmazás. A fenti kiadási kapuk elsőbbséget élveznek a hosszú távú táblázatban szereplő GUI-célokkal szemben.

### 2026-12-10 — Alkalmazásikon (szerzői vektor)
- Robert döntése: a macOS alkalmazásikon és Windows parancsikon az átadott AI-Video-Dubber-Light.svg / AI-Video-Dubber-Dark.svg logók önálló piktogramja legyen: lekerekített beszédbuborék, lejátszás háromszög és három függőleges hangjel. A szójel, aláírás és GYR jelzés nem része az alkalmazásikonnak.
- Az eredeti vektorgeometria és arányok megőrzendők; mindkét színváltozat az eredeti assetből származzon. Átlátszó háttér, megfelelő optikai margó, kis méretben ellenőrzött olvashatóság. Nem újrarajzolt vagy AI-generált szimbólum.
- Első béta csomagolásakor natív macOS ICNS és Windows ICO, valamint ablakikon készítése és ellenőrzése. A forrás SVG és az abból generált ikonok külön branding/packaging helyen legyenek; szerzői grafika licencét a kódlicenctől külön dokumentáljuk. Ez tervezési döntés, az ikonfájlok még nem készültek el.

### 2026-12-10 — Első béta motor: automatikus feldolgozási lánc
- Kísérleti pipeline.py összekapcsolja az angol átiratot, helyi OPUS fordítást, időzítési ellenőrzést, Piper narrációt, MRX hátteret és két hangsávos exportot. Az átirat időablakai szolgálnak maszkként; ez nem VAD vagy ellenőrzött beszéddetektálás.
- Előzetes fájl- és modellvizsgálat, lépésenkénti folyamatjelzés, hibánál megállás, ideiglenes fájlok takarítása. Az eredeti fájl érintetlen; meglévő exportot nem ír felül.
- Még nincs automatikus mondatrövidítés, diarizáció, validált Balanced profil vagy GUI-integráció. A hosszú mondatoknál a korábbi minőségkapu megállíthatja a folyamatot. A tesztelt vezérlés nem igazolja az AI-kimenet minőségét.

### 2026-12-10 — Első béta publikálási csomagok
- Robert döntése: az első publikus béta három elsődleges letölthető csomagja: `AI-Video-Dubber-0.1.0-beta.1-Windows-x64.exe` (telepítő), `AI-Video-Dubber-0.1.0-beta.1-macOS-arm64.pkg` (Apple Silicon telepítő), `AI-Video-Dubber-0.1.0-beta.1-source.zip` (kiadáshoz tartozó forrás).
- A forráscsomag a kiadási taghez kötött, tartalmazza a megfelelő forrást, build/telepítési szkripteket, licenc- és függőségi dokumentumokat; a külső komponensek és modellek terjeszthetőségét külön auditáljuk. A GitHub automatikus ZIP önmagában nem tekintendő automatikusan elegendőnek. Az eredeti szerzői grafikák feltételeit külön kezeljük.
- Kiadási kapu: mindkét telepítő natív telepítési és futtatási tesztje, forrásból reprodukálható build, SHA-256 ellenőrzőösszegek, külön EN/HU PDF kézikönyvek, kiadási jegyzetek. Aláírás/notarizáció és terjesztési feltételek ellenőrzése; nem állítjuk, hogy aláírt csomag készült, amíg nincs igazolva.
- A csomagnevek tervezettek, a telepítők és a kiadási forrás ZIP még nem készültek el.

### 2026-12-10 — Kétnyelvű Simple Mode és beállítások
- Az első béta kezelőfelülete választható angol és magyar nyelven készüljön. A felület nyelve független a videó forrás- és célnyelvétől. Javasolt gyári nyelv: angol; magyar rendszer esetén magyar első indítás, ha elérhető.
- Jobb felső sarokban fogaskerék ikon, lenyíló menü: Settings / Beállítások, About / Névjegy. A Settings ablakban English / Magyar nyelvválasztás; a választás megmarad újraindítás után. A váltás lehetőleg azonnal történjen, projektadatok elvesztése nélkül.
- Minden saját felirati elem, gomb, folyamatjelzés, hiba és súgó fordítandó; a technikai diagnosztikai részletek eredeti nyelven is megőrizhetők. Központi fordítási kulcsok, angol tartalék, hiányzó fordításokat ellenőrző teszt. Kódalapú Qt felület; nincs Extended Mode az első bétában.
- About: alkalmazásnév, verzió, szerző, eredeti logó, licenc és projektlink. A kezelőfelületi nyelvek bővítése később ugyanazon fordítási rendszeren keresztül történhet.
- Ez tervezési követelmény, a kétnyelvű felület még nem implementált.

### 2026-12-10 — Simple Mode első működő felülete
- Kísérleti simple.py, helyi pipeline indítása QProcess-szel, videóválasztás, mentés, kész videó megnyitása, műszaki napló. Angol/magyar nyelv és modellek mappái mentett beállítások; fogaskerék, Settings és About.
- A meglévő fejlesztői desktop.py változatlan. Még nincs megszakítás, automatikus modelltelepítés, kalibrált Balanced profil vagy lokalizált lépésenkénti folyamatjelzés. Futás közben a bezárás tiltott; valódi videós próba nyitott.
- Indítás fejlesztői környezetben: python -m source.simple.

### 2026-12-10 — Kétnyelvű folyamatjelzés
- A pipeline strukturált lépésjelzőt ad; a Simple Mode angol/magyar állapotot és a hat lépésből befejezett lépések számát mutatja. Nem becsül futásidőt vagy százalékos AI-feldolgozást.
- A részekben érkező UTF-8 kimenetet és CRLF sorokat kezeli, a sorrenden kívüli jelzéseket figyelmen kívül hagyja. A műszaki napló megmarad. Biztonságos megszakítás továbbra is nyitott.

### 2026-12-10 — Biztonságos szakaszhatárú megszakítás
- Simple Mode leállítógomb: a folyamat privát ideiglenes jelzőfájlt kap, csak a következő szakasz előtt áll meg; a futó AI-parancsot nem öli meg. A pipeline saját ideiglenes fájljai takarításra kerülnek.
- Export indulása után a gomb tiltott; ha a kérés és az export kezdete egybeesik, a már elindult export befejezhető és sikeresnek jelzett. Nem azonnali megszakítás, a hosszú szakasz végéig várni kell. Az eredeti fájl érintetlen marad.
- Két új vezérlési teszt: első szakasz előtti és szakaszhatáron történő megszakítás. Natív GUI és valódi AI-futás tesztje még nyitott.

### 2026-12-10 — Első indítás: modell-előkészítő CLI
- model_setup.py a meglévő rögzített manifestből csak a Simple Mode modelleit szerzi be és ellenőrzi. Az MRX archívumból kizárólag két szükséges, külön hash-ellenőrzött fájlt másol, nem általános ZIP-kibontás. Meglévő hibás fájlra hibát jelez, nem írja felül.
- Fejlesztői előkészítés: python -m source.model_setup assets mrx; --offline esetén nincs letöltés. A GUI-integráció, tényleges hálózati próba, licencaudit és a natív függőségek telepítése még nyitott. Ez nem engedély a modellek továbbterjesztésére.

### 2026-12-10 — Grafikus AI-modell-előkészítés
- Simple Mode külön kétnyelvű előkészítő gombja előzetes letöltési tájékoztatást és jóváhagyást kér, majd a model_setup.py folyamatot háttérben indítja. A rendszer felhasználói alkalmazásadat-mappája az alapértelmezett hely; meglévő beállítások megmaradnak.
- Előkészítés közben a többi művelet tiltott, a folyamatjelző határozatlan, a technikai napló megmarad. Siker és hiba külön állapot. A letöltés alatt nincs megszakítás; natív hálózati próba és teljes licencaudit még nyitott. Az előkészítés nem telepíti a Python vagy natív futtatókörnyezetet.

## 2026-12-10 — Béta: korlátozott narrációs tempó

- Valós macOS ARM64 próba: a Fender Noiseless Pickups videó első 25 másodperce, helyi Whisper, OPUS és Piper Imre. Négy forrás- és célmondat; a szigorú narráció a második mondatnál leállt.
- A Simple pipeline maximum 1,25× hangmagasság-megőrző FFmpeg atempo gyorsítást kér, kizárólag túl hosszú mondatoknál. A kézi CLI alapértelmezése továbbra is szigorú 1×. A határ kezdeti, halláspróbával kalibrálandó; nincs csendes levágás, túlcsordulásnál hiba.
- A javított valós próbán a 2. és 4. mondat 1,17× és 1,13× tempóval elkészült; 48 kHz PCM, 24,762 s narráció, a 9,280–13,200 s közötti résben teljes csend. Időzítési ellenőrzés 100% lefedettség, 0 ms túlnyúlás, nincs számjegyes figyelmeztetés. Ez nem igazolja a fordítás jelentéshűségét vagy hangminőségét.
- 6 új egységteszt és 5 pipeline-teszt sikeres helyben. Teljes automatikus MP4-export itt még nem ellenőrzött (ffprobe nem érhető el); MRX és kimeneti lejátszás, teljes videó, mondatcsoportosítás, szakszavak és hangminőség későbbi feladat.

## 2026-12-11 — Béta: mondatrészletek csoportosítása

- A Simple pipeline a fordításkor egyesíti a pontosan érintkező, befejezetlen mondatrészleteket (legfeljebb 12 s és 240 karakter egy egyesített egységben). Mondatzáró írásjel, jelölt hang/beszélőváltás vagy bármilyen pozitív időrés megszakítja a csoportosítást. Ez konzervatív heurisztika, nem beszélőfelismerés.
- Az eredeti SRT és exportmaszk változatlan; az egyesítés nem fed le új időt. A kézi fordító CLI alapértelmezése változatlan, opcionális --group-cues kapcsolóval kérhető a csoportosítás.
- Hat új csoportosítási és öt pipeline-teszt sikeres Linux/Python 3.12 környezetben, többek között 100% időlefedettség, nulla túlnyúlás, változatlan számjegyek és demonstrációs rés megőrzése szintetikus példán. A natív AI-modellekkel végzett valós fordítási A/B próba még nyitott. Nem garantálja a jelentéshűséget vagy az ASR által rosszul jelölt szünetek felismerését.
- Következő: hosszabb valós próba, beszédmaradék-csökkentés és Balanced kalibráció.

## 2026-12-11 — Béta: Balanced háttércsillapítás

- A Simple pipeline a szeparált háttérre −6 dB csillapítást alkalmaz a forrás beszédmaszkján belül. A 35 ms átmenet és a maszkon kívüli eredeti PCM megmarad. A kézi export alapbeállítása változatlan (0 dB).
- Ez kezdeti kompromisszum: a beszédmaradék és a beszéd alatti zene egyaránt halkul; nem új szeparációs modell és nem garantálja az áthallás megszűnését. A végső AAC kódolás/limiter miatt a szinkronsáv nem bitpontos. A választható eredeti hangsáv változatlan.
- 13 helyi teszt sikeres Linux/Python 3.12 alatt: −6 dB mintaszintű ellenőrzés, két beszédablak közti demonstráció pontos PCM megőrzése, valamint tényleges FFmpeg/ffprobe MP4-export mesterséges AI-kimenetekkel. Angol és alapértelmezett magyar hangsáv, eredeti videó- és hangcsomag-hash egyezés igazolt.
- Valódi AI szeparációs A/B halláspróba és natív platformteszt még szükséges az érték véglegesítéséhez.

## 2026-12-11 — Testing3: valós gitáros videó (14:24)

- Forrás: felhasználó által helyben biztosított Mark Knopfler on Guitars, 1278×720, 44,1 kHz sztereó. A média és az átiratok nem kerülnek a nyilvános repositoryba.
- A jelenlegi main (#38) Whisper átirata 125 egység, 862,52 s beszédidő a 864,18 s videóban. Csoportosított OPUS fordítás 107 egység; 100% időlefedettség, 0 ms túlnyúlás, nincs numerikus jelzés. Ez azonban elfedi a gitárbemutatók hibás beszédként jelölését. A szigorú 1,25× narráció a 15. egységnél megállt (1,64× szükséges); nem keletkezett automatikus MP4.
- Silero VAD 105 ablak, 506,09 s; a Whisper beépített VAD-os átírása még 842,27 s-ot fedett. Kísérleti megközelítés: külön Whisper futás minden VAD-ablakra, zenei jelölések kihagyása, 99 egység (500,64 s). Nem garantált, hogy a VAD minden beszédet vagy gitárbemutatót helyesen ismer fel.
- OPUS szakterminológia hibás példája: pick → csákány a pengető helyett. Külön kézzel szövegezett/javított magyar változat az automatikus átirat alapján; nem független meghallgatással ellenőrzött, ASR-hibák maradhatnak. Rövidített mondatok és helyi Piper Imre, ismételt szintézis szükség esetén, kísérleti 1,5× határ, tényleges maximum 1,30×. 99 egység, 100% időlefedettség 0 ms túlnyúlás; egy számjelzés (58 → ötvennyolcas).
- Teljes MRX 864,2 s szétválasztás sikeres Mac mini M1-en. −6 dB Balanced háttércsillapítás és 35 ms átmenet; a 363,537 s maszkon kívüli köztes PCM bitazonos, narráció néma. A végső AAC/limiter nem garantál bitazonosságot. A meghallgatás még nyitott.
- Új hiba: FFmpeg amix első mono bemenettel sztereó hátteret is monóra konvertál (helyi szintetikus próba). Kísérleti export explicit sztereó narrációval, 14:24, 117085304 bájt, eng sztereó + alapértelmezett hun sztereó. Eredeti videó és eredeti angol audio stream-copy SHA-256 egyezés igazolt. ffprobe hiánya miatt a helyi lépéseket FFmpeg és WAV ellenőrzések segítségével, külön tesztszkriptekkel hajtottuk végre; nem a változatlan Simple pipeline végigfutása.
- P0 béta előtt: sztereó keverési regresszió javítása; VAD-ablak-alapú ASR és pontos beszédmaszk integrációja, bizonytalan bemutatók kezelése; hosszú mondat jelentéshű rövidítése és újraszintézis; gitáros szótár; valódi halláspróba, natív csomagban teljes automatikus futás.

## 2026-12-11 — Testing3 felhasználói visszajelzés: kimondott három pont

- A felhasználó legalább 20 alkalommal hallotta a „pont pont pont” kifejezést a magyar szinkronban. A narrációs szöveg pontosan 20 ellipszist tartalmazott. Helyi Piper Imre fonemizálás reprodukálta: három ASCII pont és az Unicode ellipszis egyaránt p-o-n-t háromszor; egyetlen pont vagy vessző nem. Nem szájmozgás-illesztési vagy tempóhiba.
- Javítás kizárólag a TTS bemenetén: mondatvégi ellipszis egy ponttá, belső ellipszis vesszővé alakul; az SRT, időablakok, számok tizedespontja és valóban kimondandó „pont” szavak változatlanok. Csak írásjelből álló cue hibát jelez.
- 8 helyi egységteszt sikeres, köztük 2 új regressziós teszt (mindkét ellipszis forma, SRT változatlansága, tényleges Piper parancs bemenete). A Testing3 kísérleti narráció 20 érintett egysége újraszintetizálva; minden más narrációs PCM minta bitazonos. A felhasználói meghallgatás még nyitott.

## 2026-12-11 — Testing3: sztereó keverési regresszió javítása

- A mono narráció + sztereó háttér esetén a narráció középre panorámázva két csatornára kerül; az eredeti bal és jobb háttércsatorna megmarad. Más csatornaszám-kombinációnál a többcsatornás bemenet kerül előre az amix-ben, hogy ne a keskenyebb bemenet határozza meg a kimenetet.
- Helyi macOS ARM64 próba: valódi FFmpeg MP4 export, mesterséges, eltérő bal/jobb frekvenciájú háttér és mono narráció. A magyar sáv sztereó, az L/R dekódolt PCM különbözik, az eredeti kép- és hangsáv hash egyezik. A helyi ffprobe hiánya miatt az ismert tesztadatok stream-metaadatait mockoltuk; a CI valódi ffprobe-ot használ.
- Új integrációs regressziós teszt. A Testing3 korábbi kísérleti exportja már ilyen explicit sztereó keveréssel készült; a javítás most bekerül a közös exportkódba. A többcsatornás térhangzás minőségi validációja és a VAD-ablak integrációja nyitott.

## Az első nyilvános béta feltételei

**Állapot 2026-12-19.** A kód és a CI több kiadási kaput automatizáltan ellenőriz, de a teljes béta még nincs kész. A következő táblázat a beolvasztott implementációt választja el a nyitott, valós platform- és minőségellenőrzésektől.

| Terület | Beolvasztott bizonyíték | Kiadás előtt nyitott |
|---|---|---|
| Egyszerű mód és feldolgozás | Két nyelvű kompakt felület, helyi lektori vázlatkészítés, feliratpár- és védettidőszak-választás, valamint hatlépéses angol→magyar pipeline; sávválasztási, előellenőrzési, folytatási és szintetikus MP4 regressziók. A két preview helyi motort csatlakoztathat és ellenőrzött modelleket készíthet elő. Opcionális natív buildben a motor és a médiaeszközök is beágyazhatók. | Tiszta telepítésből teljes videófeldolgozás, hibakezelés, leállítás és folytatás mindkét célplatformon; különösen a Windows fizikai gépes próbája. Az alapértelmezett preview továbbra is külső motort használ. |
| Fordítás és Imre hangja | Szótár, kiejtési szabályok, korlátozott magyar tömörítés és időzítési ellenőrzés. Egy helyi gitáros anyagon a neveket és fogalmakat külön javítottuk; a lektorált beszédmaszk időzítése teljes. A december 19-i automatikus próbában 34 szakasz eredeti hangon maradt. | Új, vakon értékelt oktatóanyagokon teljes mondat-, név-, szám-, tagadás- és kiejtésellenőrzés; természetesség és hangminőség meghallgatása. |
| Zene, beszéd és beszélők | Silero/MRX pipeline, −6 dB háttérpróba, legfeljebb 1,25× tempó, kihagyott ablakok jelentése; a felület egyhangosként jelöli magát. Az opcionális helyi beszélőelemzés lektori címkéket javasol, a pipeline kézzel ellenőrzött hang-hozzárendelést fogad. A zenés próbán 19 csoport keletkezett, ezért a becslés nem igazolt. Egy helyi 7,5 perces CLI-próbán a nem beszédablakok védettek maradtak, a forráskép és angol AAC sáv hash-e egyezett. A referenciaalapú offline mérő kontrollált, igazított sávokon külön mutatja a háttérhibát, a csatornánkénti eltérést és az SRT-ablakokra bontható, beszédhez korreláló maradék vetületét; valós, szétválasztott referenciaanyagon még nem futott. A lektorált videó 65 beszédközi ablakának külön mérője 0,999612 összesített korrelációt adott. | A helyi minta és további valós anyag A/B meghallgatása: beszédmaradék, hangszerhang, átmenet és hangerő. Az ASR-ből kihagyott 3 ablak ellenőrzése; a kiadási korlátot több beszélő esetére egyértelműen rögzíteni. |
| Telepítés | macOS ARM64 és Windows x64 mérnöki előnézeti csomag; az opcionális kiadási jelölt a natív motort és a médiaeszközöket is tartalmazza. A CI telepítési és indítási próbákat futtat, a Windows eltávolítását is ellenőrzi. Windows CI-ben rövid tesztvideóval a telepített Simple Mode első indítása és feldolgozása is vizsgálható. A `387eca1` főági állapot Apple Silicon jelöltje helyben elkészült, a kibontott alkalmazás próbái sikerültek. A telepített motor 19,2 perces helyi videós próbája parancssorból sikeres volt. | Tiszta gépes teljes videófeldolgozás, modell-előkészítés, offline újrafuttatás és frissítés. A [platform értékelőlap](PLATFORM_REVIEW_TEMPLATE.md) a bizonyítékot rögzíti; a Windows videós folyamat fizikai gépen még nem igazolt. |
| Licencek és kiadási csomag | Függőségi leltár, forrásértesítések, kibontott staging SHA-256 jegyzéke és ellenőrizhető, commitból készülő forrás-ZIP. | Az Imre rögzített kártyája és a Piper jegyzéke RDH/CC0 származást jelez, a helyi fájlok egyeztek. A tényleges terjesztési feltételek felülvizsgálata, Piper bináris-forrás egyezése, valamint a tényleges Qt/FFmpeg/native komponensek ellenőrzése. A helyi leltárban a setuptools licence `UNKNOWN`. A tényleges kiadási címkéről készült forrás-ZIP és végleges csomag-ellenőrzőösszegek. |
| Felhasználói dokumentáció | Angol és magyar kézikönyv, hibaelhárítás és béta jegyzettervezet. A PDF-ek forrása ellenőrizhető, a jelölt nézetről készült képernyőképek és verziózott PDF-ek előállíthatók. | Végleges kézikönyv-felülvizsgálat, natív telepítőképernyők, teljes platformos útmutató és a végleges kiadási adatok ellenőrzése még szükséges. |

### Minőségi kapuk mérési rendje

A CI a kód és a csomagolás automatizált regresszióit ellenőrzi; önmagában nem igazolja a fordítás vagy a hang hallható minőségét, és nem helyettesíti a tiszta gépes próbát. A P0 minőségi kapuk lezárásához az alábbi bizonyítékot rögzítsük:

- A valós referenciaanyag felhasználási és terjesztési jogát előre tisztázzuk. A privát vagy jogvédett videókat, hangot és kész kimenetet ne tegyük a repository-ba; a reprodukálhatósághoz elég lehet a minta leírása, ellenőrzőösszege, időtartama, tesztesete és a futás paramétereinek jegyzéke.
- A minták fedjenek le beszédmentes hangszeres részt, zene alatti beszédet, átfedést, neveket és szakkifejezéseket, valamint számot és tagadást. A rövid és hosszabb valós videó külön eset; egy szintetikus fájl nem helyettesíti a hallgatási próbát.
- Két, ugyanabból a forrásból készült szinkronváltozatot a [vak A/B értékelőlapon](AUDIO_REVIEW_TEMPLATE.md) rögzített, rejtett sorrendben értékeljünk; az eredeti felvétel külön összehasonlítási referencia. Jegyezzük fel a beszédmaradékot, a bemutatott hangok megőrzését, az átmeneteket, a magyar szöveg jelentéshűségét és természetességét, az időzítést és a túlvezérlést. A tagadás, szám, név, műveleti irány, kihagyás és hozzáadott állítás kritikus fordítási hiba legyen külön jelölhető; ne rejtsük el az átlagpontszámban.
- A küszöbértékeket a kiadás előtti első összehasonlítás előtt rögzítsük, a projekt és a felülvizsgálók által elfogadott alapmintákból. Ne nevezzük a minőséget igazoltnak utólag kitalált küszöb alapján; az eltérést, a felülvizsgálót és a megmaradt korlátot is naplózzuk.
- A teljes folyamat próbáján rögzítsük az operációs rendszert és gépet, a commitot, a modell- és eszközverziókat/hash-eket, a bemenet hosszát és hangsávjait, a futásidőt, csúcsmemóriát, ideiglenes tárhelyet, valamint a megszakítás/folytatás és hibautak eredményét. Hiba esetén ne maradjon késznek látszó részleges export.

Egy kapu csak akkor zárható le, ha a hozzá tartozó próba reprodukálható, az eredmény és a korlát dokumentált, valamint a releváns automatizált ellenőrzések is zöldek. Ez mérési és elfogadási rend, nem új termékfunkció; a minőségi és platformkapuk nyitott állapota a bizonyíték megszületéséig maradjon nyitott.

### A béta után

Az első kiadás az egyszerű módra összpontosít. Későbbi cél a részletes idővonal, a hullámforma, a szakaszonkénti javítás és újragenerálás, az automatikus beszélőfelismerés és a többnyelvű szinkron. A kézi hang-hozzárendelés már kipróbálható parancssorból. A vizuális arculat további feladata a szerzői vektoros logó beillesztése a névjegybe.

**Későbbi felhasználói élményjavítás:** vizsgáljuk meg a becsült feldolgozási idő és memóriaigény előzetes kijelzését. Csak mért futásokból, platformonként és a választott modellek szerint adjunk óvatos tartományt; ha a becslés nem elég megbízható, a felület inkább jelezze az erőforrásigényt számszerű ígéret nélkül. Ez a jelenlegi tárhely-előellenőrzést egészítené ki, de a teljes videós, tiszta platformpróbák és elegendő mérési adat előtt ne kerüljön a kiadás elfogadási feltételei közé.

## Munkamódszer

- A zöld, beolvasztható PR-t a következő kapcsolódó fejlesztés előtt olvasszuk be. Az új ágat a friss főágról indítsuk.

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

## 2026-12-11 — Testing3: különálló VAD-beszédablakok (kísérleti CLI)

- A transcribe --vad-model kapcsoló a meglévő Silero VAD segítségével kivágja az egyes beszédablakokat 16 kHz PCM-ből, és a Whisper mindegyiket külön írja át. Az SRT időhatárai pontosan az ablakhatárok, nincs szünet áthidalása. Üres és kizárólag hangjelölést tartalmazó egységek kihagyása naplózott, üres teljes eredmény hiba.
- Valós Testing3 első 30,016 s: 6/6 ablak átírva, 17,826 s időlefedettség; 3 új helyi teszt sikeres (mintaszám, hézag, zenei címke, vegyes szöveg, üres eredmény). A VAD és az ASR tévedhet, a szöveg széttöredezhet; a szigorú TTS-illesztés további megoldásra vár. Az alapértelmezett Simple pipeline még változatlan, teljes automatikus regressziós teszt szükséges.

## 2026-12-11 — Testing3: Simple VAD, automatikus narrációtömörítés, műszaki szótár

- A sztereó exportjavítás (#41) és a VAD CLI (#42) a main része. A Simple munkafolyamat most a rögzített Silero VAD-modellt használja; a modell-előkészítés és a hiányzó modell ellenőrzése is kiterjed rá. Az eredeti forrás SRT marad a beszédmaszk.
- A hosszú magyar narráció esetén a Piper először néhány ellenőrzött, jelentésazonos rövid kifejezést próbál ki (pl. „abban az esetben, ha” → „ha”). Csak rövidebb, nem néma PCM esetén fogadja el; a felirat változatlan. Ezután legfeljebb 1,25× tempó alkalmazható. Ha így sem fér el, hiba, nem csonkolás; általános jelentésalapú tömörítés későbbi feladat.
- Bővíthető, kontextusfüggő gitáros terminológiai szótár: a pick/pengető, pickup/hangszedő és down strokes/lefelé pengetés néhány ellenőrzött alakja. A kézi egészmondatos felülírás elsőbbséget élvez. Nincs új fizetős szolgáltatás vagy függőség.
- Helyi 23 célzott egység-/integrációs teszt sikeres (modell, pipeline, szótár, narráció). Valós Testing3 első 30,016 s VAD-átiratának 6 egysége helyi OPUS-MT + Piper futtatással elkészült, a harmadik egység hibás „sztrók” fordítását a szótár javította, 1,14× tempóval elfért. Helyi ffprobe hiánya miatt a natív exportintegrációs tesztet a CI-re bízzuk.
- A 30 s próbában az OPUS-MT egy mondatot kihagyott a negyedik egységből; a szám- és időzítésvizsgálat önmagában ezt nem jelzi. Későbbi jelentéshűség-vizsgálat, rövidebb fordítási egységek és teljes Testing3 újrafuttatás szükséges. A VAD téves besorolásai, beszéd alatti zenei háttér és több beszélő kezelése továbbra is nyitott. A két nyelvű kézikönyv frissítve.

## 2026-12-12 — Repository szerkezeti rendezés

- A teljes alkalmazáskód és a modellmanifest a `source/` Python-csomagba került. A gyökérben csak a README, licenc, függőségi listák és a Git-konfiguráció maradnak; a dokumentumok, minták, tesztek és archivált anyagok korábbi helye megmaradt.
- A csomagon belüli importok relatívak, a tesztek csomagnévvel importálnak. Az új belépési pontok: `python -m source.simple`, `python -m source.desktop` és a többi modul hasonlóan. A GUI és a pipeline alfolyamatai a repository gyökeréből indulnak, abszolút felhasználói fájlútvonalakkal. A modellek helye/azonosítója nem változik.
- A két nyelvű dokumentációban a futtatási példák frissítve; a korábbi naplóbejegyzések modulnevei történeti hivatkozások. A változtatás nem módosítja a szinkron algoritmusát. A regressziós tesztek és az új struktúra-/belépésipont-tesztek ellenőrzése szükséges a beolvasztás előtt.

## 2026-12-12 — Testing4: hosszú interjú (55:21)

- Bemenet: Eddie Van Halen-interjú, 55:21, 1080p H.264, 44,1 kHz sztereó AAC. Helyi teszt Mac mini M1-en, a #44-es szerkezetben; a bemeneti média nem része a repository-nak.
- Silero VAD a teljes hangon: 300 ablak, 2728,970 s (82,2%) beszédaktivitás. A leghosszabb ablak 114,020 s (14:23,760–16:17,780). A VAD nem személyazonosítás, a zene és taps besorolása bizonytalan.
- A jelenlegi VAD-ablakonkénti szövegfordítás a leghosszabb ablak 292 angol szavát 78 magyar szóra rövidítette, több teljes mondat és a konkrét árak kimaradtak. Ez jelentéshűségi hiba, nem pusztán a magyar szavak eltérő száma.
- Kísérleti időbélyeges Whisper (max. 180 karakter, szóhatáron) a teljes médián: 1013 SRT-egység, 7477 szó, 204,247 s futási idő; a leghosszabb felismert egység még 24,8 s. Ez nem a Simple pipeline teljes, VAD-hoz illesztett futása. Az ASR szövegét nem ellenőriztük teljes körűen.
- A 114 s ablak külön, időbélyeges felismerésével 33 egységből 20 fordítási csoport: időlefedettség 100%, explicit számfigyelmeztetés nincs, de a terminológiai hibák megmaradtak (pl. guitar body/holttest, seconds/másodpercek, humbucker, pickup). Az automatikus TTS a 7. egységnél leállt: 1,84× szükséges tempó, a béta korlátja 1,25×. Nem készítettünk hibás teljes automatikus videót.
- Ugyanezen 114 s részlet kézi szakmai javítása és 10 jelentéshűen összevont narrációs egysége sikerült a meglévő Piper motorral; csak az utolsó egység gyorsult 1,05×-re. MRX háttérszeparáció, −6 dB Balanced keverés, két kapcsolható sztereó AAC hangsáv (HU alapértelmezett, EN), helyi FFmpeg dekódolás ellenőrizve. A részlet képe a pontos vágás miatt újrakódolt 540p, az angol sáv is újrakódolt; ez nem a teljes eredeti stream-copy exportjának igazolása. Meghallgatási visszajelzés nyitott.
- Következő prioritások: hosszú VAD-ablakokon belüli valódi időbélyeges szegmentálás és fordítási egységhossz korlátozása; jelentés-/szám-/szakterminológiai minőségkapuk; szomszédos beszédegységek időkeret-optimalizálása a bemutatóhangok és szünetek megóvásával; szakaszos checkpoint, folytatható feldolgozás, több beszélő kezelése. Teljes 55 perces automatikus export és natív platformterhelés-teszt még nyitott. Nincs szándékos hosszkorlát.

## 2026-12-12 — Testing4, magyar kiejtési szótár

- Az Imre hang fonémafelbontása mindkét jelentett gitáros kifejezésnél igazolta a hibát. A felhasználó által javasolt sztratokaszter és hámbákör alakot csak a felolvasáshoz alkalmazzuk. A fordítás, az SRT és az időbélyegek változatlanok.
- A source/pronunciation.py két szócikket és gyakori magyar toldalékokat kezel. A rövidítés és a tempóillesztés már a módosított kiejtésből indul ki. A jelenlegi narráció magyarra készült, többnyelvű bővítéskor hangnyelv szerint kell szótárat választani.
- 12 célzott teszt sikeres. Helyi Imre A/B hangminta készült. A természetesség meghallgatással értékelendő, a teljes interjú újragenerálása külön feladat.

## 2026-12-12 — Testing4, megtartandó szakkifejezések és típusnevek

- Robert az Imre hanggal készült összehasonlító mintában a Stratocaster és a humbucker javított kiejtését elfogadta. Ezek legyenek regressziós példák. A single-coil következő próba, kiejtése még nincs jóváhagyva.
- Tervezett döntés kifejezésenként, a szövegkörnyezet alapján. Gitáros témában a pickup magyarul hangszedő, a humbucker és a single-coil típusjelölés maradhat eredeti alakban, a Stratocaster modellnév. A „humbucker pickup” elvárt alakja „humbucker hangszedő”. Ellenpélda a „pick up the guitar”, amelyben az angol ige nem hangszedőt jelent.
- Fordítás előtt a szakterületi szótár leghosszabb egyezéseit keressük, a kötőjeles és különírt változatokat együtt kezelve. Fordítás után az angol forrással összevetve ellenőrizzük a megőrzött neveket és a magyar toldalékokat. A változatlan szó csak jelölt, fordítási hiba is lehet. Bizonytalan találatnál ne változzon automatikusan a kiejtés, kerüljön ellenőrzési listára.
- A feliratban a bevett írásmód maradjon, a felolvasási alakot a célnyelvhez és hanghoz tartozó szótár adja. Tesztesetek legyenek a vegyes szerkezetek, a ragozás, a többértelmű szavak és a téves cserék. Új kiejtés elfogadása összehasonlító meghallgatással történjen.

## 2026-12-12 — Testing4, hosszú egységek fordítása és terminológiai ellenőrzés

- Az OPUS-MT mondatonként, legfeljebb 200 karakteres részekben kapja a szöveget. A kézi teljes felülírás elsőbbséget élvez. Üres részfordításnál leállás történik. Az eredeti SRT-ablak és a beszédmaszk változatlan. A mondaton belüli vágás ronthatja a kontextust.
- A gitáros szótár bővült a single-coil, humbucker, hangszedő és gitártest alakjaival. A single-coil kiejtése ellenőrzésre vár. A CLI-jelentés és a fejlesztői felület jelzi az ismert nevek lehetséges eltűnését és a legalább húsz szóhoz képest felénél rövidebb fordítást. Ezek tájékoztató jelzések, tévedhetnek.
- 40 helyi teszt sikeres. A teljes időbélyeges átirat 1013 egysége veszteség nélkül felbontható a szóközök egységesítése után. A 114,020 s eredeti ablak 292 angol szavából 19 fordítási egység, 78 helyett 232 magyar szó készült. A korábbi kihagyást az új ellenőrzés jelezte. Az 50 és 75 dollár megjelent, de az átiratban ismételt 50 is megmaradt. Az Imre hang időtartama 94,436 s gyorsítás nélkül.
- Nyitott a belső mondatidőzítés, a félrefordítások és a hibás ASR-ismétlések kezelése. A teljes videó automatikus szinkronja még nem igazolt.

## 2026-12-12 — Testing4, időbélyegek és közös időkeret

- 12 másodpercnél hosszabb VAD-ablakban Whisper SRT-időbélyegeket használunk. A rövid ablakok megőrzik a régi eljárást. A Simple mód --share-time kapcsolója csak hézag nélkül érintkező, összesen legfeljebb 12 másodperces, 240 karakternél nem hosszabb egységeket von össze, ha valamelyik 3,5 másodpercnél rövidebb. Beszélőmanifest esetén nincs összevonás. A határokon belül eltolódhat a beszéd.
- A fordításellenőrző megjelöli az ismétlődő számok és rövid szócsoportok egy részét. Automatikus törlés nincs. A single-coil hangszedő kísérleti felolvasása szingöl koil, összehasonlító mintával, meghallgatásra vár.
- 39 célzott helyi teszt sikeres. A korábbi teljes 1013 egységes angol átirat csoportosítási próbája 434 csoportot eredményezett, 0 ms szünetátfedéssel és három ismétlésjelzéssel. Ez csak szöveges próba.
- A mentett 114,02 s ablakon valódi Whisper, OPUS és Imre futással 33 átirategység, 20 fordítási és 16 felolvasási egység készült, a legnagyobb gyorsítás 1,16× volt. A kezdő öt mentett VAD-ablak külön próbáján a hatodik felolvasási egység 1,61× tempót igényelt, a feldolgozás megállt. A what makes him tick fordítása is hibás. A teljes automatikus exporthoz még szükséges a túl hosszú önálló mondatok jelentéshű átfogalmazása és a kontextus javítása.


### 2026-12-12 – Testing4, közönséghez szóló interjúbevezető

- A kézi fordítás elsőbbséget élvez. Teljes mondatokra korlátoztuk a „mi hajtja” és a gitárbemutató javítását. A többes számhoz az aktuális és legfeljebb négy korábbi egységben, 40 másodpercen belül keresünk közönségre utaló megszólítást. Beszélőváltásnál ez még tévedhet.
- A túl hosszú zárómondat rövidebb alakja csak a felolvasást érinti. A mentett nyolc angol egységen OPUS és Imre használatával az eddigi 1,61× helyett 1,17× kellett a 2,37 másodperces helyen. Mind a 35,08 másodpercnyi forrásidőt lefedtük. Az „egy kicsit” visszaállítása után nem maradt automatikus nyelvi vagy számhiba-jelzés.
- 49 célzott teszt sikerült. A következő ellenőrzéshez más interjúk és beszélőváltások kellenek. A próba nem terjedt ki a teljes videóra.

### 2026-12-12 – Testing3 V3, Mark Knopfler-interjú

- A felhasználó a korábbi változatokhoz képest hallható javulást észlelt az idegen kifejezések kiejtésében és a szinkron összhatásában. Ez a teljes változatra adott visszajelzés, az egyes szavakat külön még nem értékeltük.
- Az ellenőrzött magyar fordítást és a háttérkeverést megtartottuk. A 13 újramondott részletben a beépített Stratocaster és humbucker szabályok mellett kézi kiejtési mintákat is használtunk, például a Dire Straits, Les Paul, Gibson, slide és Sultans of Swing esetében.
- Következő próba során ugyanazokat a részleteket kézi helyettesítés nélkül is hasonlítsuk össze a V3-mal. Új mondatokon ellenőrizzük a toldalékokat és a többértelmű szavakat, mielőtt bővítjük az automatikus kiejtési szótárt.

### 2026-12-12 – A Testing3 V3 kiejtési mintáinak automatizálása

- A magyar felolvasás külön szótárból kezeli a zenei neveket, dalcímeket és ismert toldalékokat. A National és a slide csak gitáros szókapcsolatban változik. A felirat írásmódja megmarad.
- A 99 ellenőrzött egységből mind a 13 korábban újramondott részlet felolvasási szövege egyezett a V3 naplójával. A többi 86 szövege változatlan. Az Imre hanggal generált 13 próba mindegyike gyorsítás nélkül elfért. 49 célzott teszt sikerült.
- Ez a meglévő magyar fordítás próbája. Más témájú anyagokon még ellenőrizni kell a többértelmű neveket és a szótárban nem szereplő ragozást.

### 2026-12-12 – Kiejtésre váró kifejezések keresése

- A fordításellenőrző az átfedő időablakok angol és magyar szavait párosítja. A gyakori, nagybetűs, kötőjeles vagy számot tartalmazó találatokból az első előfordulást, a magyar alakot és az érintett ablakok számát mutatja. A lista csak javaslat, a hang és a felirat nem változik.
- Mentett feliratokkal a Vital példában a release négy, az attack két ablakban szerepelt. A Fender videóban a Noiseless nyolc ablakban fordult elő. A Knopfler példában nem érkezett javaslat. A hibás angol átirat (Fender helyett Offend a) elfedhet ismert neveket is.
- Az első változat korlátozott toldaléklistát használ és szavanként keres. Következő cél a többszavas kifejezések csoportosítása és az átirathibák jelzése.

### 2026-12-12 – Forráskódaudit és Testing3 export

A [részletes audit](AUDIT-2026-12-12.md) rögzíti a reprodukált hibákat, a javításokat és a béta előtti nyitott próbákat. A 129 helyi teszt sikerült. Az eredeti hang hosszát is figyelembe vevő export a korábban elutasított V3 narrációval végigment. Az automatikus ellenőrzés a beszédablakokon kívülre nyúló fordítást már a felolvasás előtt megállítja.

### 2026-12-12 – Felolvasás hosszú videóknál

- Az egyszerű mód ugyanazt a Piper hangot egyszer tölti be az egymást követő mondatokhoz és az újrapróbált rövidítésekhez. Modellváltáskor az előzőt elengedi. Egyetlen átmeneti hangfájlt használ. Parancssorból a `speak --reuse-voice` kapcsolóval kérhető.
- Testing4, 114,02 másodperces ellenőrzött magyar részlet, 10 egység, macOS ARM, Imre, azonos 1,25× tempókorlát. Három futás ideje a korábbi kóddal 9,39 / 8,94 / 9,64 s, az újjal 3,84 / 3,76 / 3,76 s volt. Mind a hat kimenetben minden egységben volt hang, a köztes szünetekben csend. Ez csak a felolvasási lépés mérése.
- A teljes 1013 egységes angol átirat időzítési próbáján helyettesítő hangmintával 1013 kezdőpozíció egyezett, egy modellbetöltéssel és egy átmeneti fájlútvonallal. Ez nem teljes magyar szinkron. A teljes beszédfelismerés, fordítás és hangszétválasztás terhelését külön kell mérni.

### 2026-12-12 – Megszakítás utáni folytatás

Az egyszerű mód bekapcsolja a pipeline `--resume` kapcsolóját. Az átirat, fordítás, narráció és háttérhang külön mentést kap. Az időzítés ellenőrzése és az export mindig újra lefut. A videó, a helyi modellek és a Python-források tartalma része az azonosítónak. A külső programok verzióját nem figyeljük. A teljes fájlok ellenőrzése induláskor időt igényelhet.

Kilenc helyi folyamatpróba sikerült, köztük a megszakítás, a sérült narráció, a forráscsere és a mintahangos FFmpeg-export. Az 55 perces teljes AI-folyamat mérése még hátravan.


### 2026-12-12 – Első béta, terjesztési leltár

A [függőségi jegyzék](DEPENDENCIES.md) tartalmazza a két célplatformon elvégzendő ellenőrzéseket. Az új leltárprogram 17 rögzített fájlt azonosított. A helyi próba a jegyzéket olvasta, a teljes archívum bájtjait nem ellenőrizte. Két teszt vizsgálja a hiányzó, hibás és egyező mintafájlokat, valamint a csomagadatokat. Az Imre modell és a telepítőbe kerülő natív komponensek terjesztési ellenőrzése nyitott.

### 2026-12-12 – A mentett fájlok és a licencszövegek összevetése

A helyi mentést a rögzített Piper forráscsomaggal és a külön tárolt VAD modellel kiegészítve mind a 17 fájl mérete és SHA-256 értéke egyezett. A [külső komponensek jegyzéke](../../THIRD_PARTY_NOTICES.md) négy eredeti dokumentumot kapcsol a forráscsomagokhoz. A Piper forrás és a telepített csomag 1.9.0 verziót jelöl, a COPYING fájlok egyeztek. A végleges binárisok és az Imre súlyfájl terjesztési vizsgálata továbbra is nyitott.

### 2026-12-13 – Natív fejlesztői próbacsomag

Közös indító készült az egyszerű felülethez és az öt háttérmodulhoz. A macOS ARM64 alkalmazás helyben elindult képernyő nélküli Qt teszten. Az ékezetes útvonal, a hiányzó fordítás hibakódja és a külön tárolt modellek offline ellenőrzése sikerült. 136 helyi teszt sikeres. A következő feladat az AI-függőségek és külső programok beépítése, majd a telepítők ellenőrzése.

### 2026-12-13 – Első telepítési és hangpróba

A fejlesztői PKG és az Inno Setup EXE a szerző SVG-piktogramját használó alkalmazást csomagolja. A Piper helyi, ellenőrzött Imre modellt kér. A teljes videószinkron gombja szándékosan inaktív. A Macen a PKG kicsomagolt alkalmazása 4,3 másodperces hangot készített, 138 teszt sikerült. A valódi kézi telepítés, a látható felület ellenőrzése és a meghallgatás még hátravan. A próbacsomag nem nyilvános kiadás.


### 2026-12-13 – A Mac-telepítő célmappája

A kézi teszt során a PackageKit a fejlesztői példányt frissítette az Alkalmazások mappa helyett. A 0.1.1-es telepítő letiltja a csomag áthelyezését. A build ellenőrzi a kész PKG célmappáját és az áthelyezési lista ürességét. Az alkalmazás kódja változatlan. Az új kézi telepítési próba még hátravan.

### 2026-12-13 – A helyi Mac-alkalmazás és a feldolgozó motor összekötése

A kézi 0.1.1 próba megerősítette a telepítést, a nyelvváltást és Imre érthető beszédét. A hangminta megnyitása videóválasztás után is elérhető. A beállítások és a névjegy egyszerűsödtek. A 0.1.2 géphez kötött Mac-próba helyi motorokat használ. A megosztható előnézetben a teljes feldolgozás továbbra is le van tiltva.

A Testing3 elejének 14 másodperces próbáján a Qt indítógombbal és a csomagolt feldolgozó modulokkal elkészült az angol és magyar hangsávos MP4. Az exportnál a csend hozzáadása véges hosszúságú. A hosszabb próbában a 43. beszédablak hibás időbélyege után az ismételt felismerés sikerült. 140 helyi teszt sikerült. A teljes anyag minősítése külön feladat.


### 2026-12-13 – 0.1.2 helyi Mac-verzió, kézi teszt

A felhasználó a grafikus felületről elkészítette a Testing3 14 másodperces részletének szinkronját, és jól érthetőnek találta. Az eredeti kép és angol hang másolt adatfolyamainak SHA-256 értékei megegyeztek a bemenettel. A magyar sztereó hangsáv alapértelmezett, az angol választható.

Az Imre hangpróba érthető, de a „Magyar hangpróba” kissé hadart. A 4,354 másodperces mintában az első mondat becsült beszédideje 0,83 s. Meghallgatásra készült egy 0,85-szörös tempójú első mondat. A videószinkron tempója és az alkalmazás beállításai változatlanok. A teljes videó időzítési problémája továbbra is nyitott.

### 2026-12-13 – A részletek panel összecsukása (0.1.3)

A kézi teszten a napló elrejtése után az ablak magas maradt, így megnőtt a gombok távolsága. A javítás a nyitás előtti magasságot állítja vissza, megtartva az aktuális szélességet. A teljes képernyős és maximalizált ablakokat a program nem méretezi át. A regressziós teszt mindkét nyelven háromszor ellenőrzi a méretet és a gombok helyzetét. Helyben 141 teszt sikerült.

### 2026-12-13 – Rugalmas narráció (0.1.4)

- A 0.1.3-as teljes interjú negyedik egysége a próbán 1,26× tempót igényelt. Egyszerű módban a rövidített szöveget is kiejtési szótárral olvassuk fel, és oldalanként legfeljebb 300 ms szabad időt használunk. A felső határ 1,25× marad.
- Ha egy egység így sem fér el, ott az eredeti hang marad. A főablak a darabszámot és az első időpontot, a napló az összes érintett időszakot jelzi. Ilyenkor folytatáskor újrageneráljuk a narrációt. Teljes kudarc esetén nincs álfordítás. A kézi parancs alapból szigorú marad.
- 142 helyi teszt sikeres. A 14:24-es interjú mentett átiratával, fordításával és korábban leválasztott hátterével újrageneráltuk a magyar hangot és az MP4-et. Nem kellett eredeti beszédre visszaváltani. A kép és az angol hang SHA-256 értéke egyezik a forrással.
- Nyitott feladat a friss telepítő kézi próbája, a szünetekben hallható bemutatóhangok és a szakfordítás ellenőrzése.

### 2026-12-13 – Zenei szövegkörnyezet (0.1.5-dev)

- A „barrel house piano player” tükörfordítása félrevezető volt. A közérthető magyar változat itt „blueszongorista”. A stílus pontos megnevezése ennél szűkebb.
- A szakmai szótár bekapcsolásakor a közvetlen szomszédok legfeljebb három másodpercnyi szüneten át adnak zenei támpontot. A kézi fordítás elsőbbsége és a beszédablakok megmaradnak.
- A Knopfler-interjú 01:50–02:33 részletén hat beszédablak, teljes időbeli lefedettség, nulla visszaváltás. 145 helyi teszt sikeres.
- A javítás szabályalapú. Következő feladat más interjúkon ellenőrizni a téves találatokat és összevetni a helyi modellek mondatalkotását.

### 2026-12-13 – Dokumentációs felülvizsgálat

A két főoldal, a kézikönyvek és a technikai leírások most külön mutatják be a hangpróbára készült telepítőt, a helyi egyszerű módot és a kézi munkafolyamatot. A következő fejlesztés kiindulópontja az OPUS-MT összevetése helyi alternatívákkal. A régebbi audit és a dátumozott tesztnapló történeti dokumentum marad. A nyilvános kiadás előtt még szükséges a két platform kézi tesztje és a végleges PDF-ek elkészítése.

### 2026-12-13 – 0.1.6, első helyi modellpróba

Kilenc szövegegységen négy változatot futtattunk. A két Qwen3 közvetlen fordításában jelentésváltozás és tartalomvesztés is előfordult. Az OPUS-MT marad az alapértelmezett fordító, de az erősítés és a gitárhang tisztulásának fordítása javítandó. A vizsgálat külön fejlesztői eszköz, a felület és a telepítő változatlan. A 36 soros vaktesztlap és a külön feloldókulcs előállítása sikerült. A következő mérésben a lektorálást önálló feladatként vizsgáljuk.

### 2026-12-13 – Kétnyelvű lektorálás szakmai szójegyzékkel

Az angol eredeti és a magyar vázlat együtt, majd szójegyzékkel kiegészítve
került a két helyi modell elé. A [mérés](TRANSLATION_EVAL.md) négy futásból
és az alapfordításból 45 soros értékelőlapot adott. A kézi vakpróba nyitott.
A szóhasználat részben javult, a jelentéshűség bizonytalan. A lektor külön
kísérlet marad. Az időzítés-ellenőrző most jelzi a gain és a gitárhang
kitisztulásának egyes szó szerinti félrefordításait. A jelzés nem állítja
le az exportot. Helyben 153 teszt sikerült.

### 2026-12-14 – 0.1.7, mondathatárok és kontextus

Az összeérő angol feliratokban a fordítás előtt javítjuk a téves pontot
néhány befejezetlen szerkezet után, ha kisbetűs folytatás következik.
A „Turn the. gain down.” így egyetlen fordítási egység lesz.
A 12 másodperces és 240 karakteres korlát változatlan. Már 1 ms szünet
is külön időablakot jelent. A felismerhető beszélőcímkék és zenei jelölések
a csoportosítást és a narráció közös időkeretét is megszakítják.
Jelöletlen beszélőváltást a szabály nem ismer fel.

A kísérleti lektor a `--context` kapcsolóval oldalanként egy szomszédos
angol egységet kap, legfeljebb 3 másodperc távolságból és 200 karakterben.
A modell szövegét továbbra is kézzel kell ellenőrizni. A fordításellenőrző
a „by 7” és „7-kor” típusú eltérést külön jelzi. A szöveges teszt után
következik a modellválaszok és a hallható eredmény összehasonlítása.

### 2026-12-14 – Forrás és mentés az egyszerű módban

A fogaskerék betűmérete 20-ról 24 képpontra nőtt. A két szerkeszthető
útvonal mellett külön Tallózás gomb van. A javaslat a forrás mellett
egy -HU.mp4 végű fájl. A saját mentési útvonal megmarad forrásváltáskor.
A program indítás előtt ellenőrzi a fájlokat, a kimeneti mappát és a
kiterjesztést. Meglévő fájlt nem ír felül. A korábbi eredmény megnyitása
útvonalmódosításkor inaktívvá válik.

## 2026-12-14 — Imre voice test

Moved WAV creation and playback into a separate dialog in the gear menu. Independent process and status handling preserve the video result and log. Regression tests cover the dialog with simulated synthesis.

## 2026-12-14 — 0.1.6-dev installer validation

Aligned the Windows and macOS installer versions with About. The packaged
smoke test now exercises an accented MP4 path, the suggested destination,
the Imre dialog and the details panel. Native preview archives are retained
for three days on main pushes and manual builds. These test installers do
not include private model paths or enable full dubbing.

## 2026-12-14 — Repository audit of 0.1.6-dev

[Audit findings and reproduction cases](AUDIT-2026-12-14.md) cover signed
numeric values, subtitle text loss, the source voice test and long-job
diagnostics. These remain open. Prioritize meaning preservation before
translation tuning. The documented timing allowance was reproduced separately.

## 2026-12-14 — 0.1.7-dev, az audit javításai

A [0.1.6-os audit](AUDIT-2026-12-14.md) négy hibájához célzott próbák készültek.
Az előjeles értékeket a kézi szótár és a számellenőrzés megkülönbözteti.
Az ütköző kulcsok hibát jeleznek. Az SRT olvasó csak ismert formázást szűr.
A hangpróba modul parancssorból is elindul. A teljes időpontlista a futás
végén visszakerül a naplóba. A dupla Tallózás kulcsot eltávolítottuk.

Az önálló blueszongorista megnevezés és a szóközös három pont külön
szövegpróbát kapott. Az egyszerű mód a bemutatók védelmében nem használ
fel szünetet. Emiatt több szakasz maradhat eredeti hangon. A következő
kézi próbán ugyanazon a videón hasonlítsuk össze a kihagyott időtartamot
és a hangszeres bejátszások elejét, majd hallgassuk meg Imre szüneteit.

## 2026-12-14 — Windows installer 0.1.7.1

The Windows 0.1.7 preview opened a separate terminal beside Simple Mode.
Use the GUI subsystem and load the generated ICO for Qt windows. The
installed-app test checks the PE subsystem, waits for the GUI process and
verifies that Qt can decode the small icon. About stays at 0.1.7-dev.
On a physical Windows machine, check Start menu launch, title bar and Imre
sample creation. Full dubbing is still disabled in the preview.

## 2026-12-14 — Az első béta felülete és a Névjegy

A felhasználói visszajelzés alapján az első béta főablakának elrendezése
elfogadott. Az eredeti két SVG a Névjegyben jelenik meg. Sötét háttéren
a világos, világos háttéren a sötét emblémát használjuk. Az alkalmazásikon
továbbra is az önálló piktogram. A csomagolt indítási próba mindkét
változat betöltését ellenőrzi.

## 0.1.8-dev — Csatlakoztatható helyi motor Apple Silicon gépen

A Mac alkalmazás a feldolgozás forrását tartalmazza. A helyi beállításokat
a felhasználó egy munkamenetre kapcsolhatja hozzá. A modellkészlet, a Python
környezet és a külső eszközök továbbra is külön szükségesek. A Windows
teszttelepítő egyelőre hangpróbára használható.

A 14 másodperces Testing3-részlet valós helyi modellekkel, automatizált
Qt-felületről és a Mac-csomag feldolgozókódjával végigment a hat lépésen.
A magyar sáv az alapértelmezett. A képsáv és az eredeti angol hangsáv
SHA-256 értéke egyezett a bemenettel. A kézi telepítési próba, a meghallgatás
és a külön környezet nélküli működés ellenőrzése még hátravan.

## 0.1.8-dev — GitHub Actions és a macOS várakozási idő

A 78-as PR-nál a fejlesztői ág és a PR ugyanazt a két platformot
fordította. Több Apple Silicon feladat 15 perc után gép nélkül leállt.
A tesztek és a natív csomagolás automatikusan a PR-on és a main ágon
futnak. A fejlesztői ág önálló push eseménye nem kér újabb gépet.
Új PR-commit esetén az adott PR korábbi futását megszakítjuk.
A főág és a kézi indítások önállóak. A teszttelepítők megőrzése három nap.
Ez csökkenti a gépigényt, a GitHub kapacitását nem garantálja.

## 2026-12-15 — 0.1.9-dev · Az audit első javításai

A kézi szótár és a fordítás ellenőrzése megkülönbözteti a vizsgált zenei és matematikai jeleket (AVD-003). A szimbólumeltérés figyelmeztetés, a jelentést továbbra is embernek kell ellenőriznie. Új hangpróba indításakor töröljük az előző mintára mutató hivatkozást (AVD-005). A videó megnyitási hibájánál megjelenik az útvonal (AVD-006). Mindkét kézikönyvben pontosítottuk a szünetvédelmet (AVD-007).

Helyben 19 célzott teszt sikerült, köztük a korábbi szünetvédelmi próba. A két új Qt-próba a GitHub Actions alaptesztjeiben fut. A kézi asztali ellenőrzés még nyitott.

## 2026-12-16 — 0.1.9-dev · Szimbólumok és visszajelzés (#81)

A kézi fordítási kulcsok és az ellenőrző megkülönböztetik a zenei és műszaki
jeleket, így például a `C#` nem illeszkedik a `C` alakra. A számellenőrzés
az előjelet és az összehasonlító jeleket is megőrzi. Az egyszerű mód
feldolgozási visszajelzése a teljes, akár a gördülő naplónál hosszabb
`AVD_ORIGINAL` időpontlistát a munka végén is megmutatja.

A PR regressziós teszteket tartalmaz. Ez a naplóbejegyzés nem helyettesíti a
tiszta telepítésen és teljes videókon végzett kézi próbát; ezek továbbra is
nyitottak.

### 2026-12-19 — A vak meghallgatás hangmintáinak időkorlátja ([#186](https://github.com/RobCZart82/AI-Video-Dubber/pull/186))

Az FFmpeg egy részlet kivágására a részlet hosszán felül 60 másodpercet kap.
Az FFprobe JSON-kimenetét a rendszer kódlapjától függetlenül UTF-8-ként olvassuk.
Mind a hat célzott teszt sikerült, köztük a valódi médiaeszközökkel végzett próbák.
A második mintánál szimulált időtúllépés után sem az elkészült, sem a félkész
WAV nem maradt hátra, a források megmaradtak. A fizikai Windows-próba és a
független meghallgatás még hátravan. A #185 mind az öt ellenőrzés után beolvadt.

### 2026-12-19 — Miért maradt eredeti hang a videóban? ([#187](https://github.com/RobCZart82/AI-Video-Dubber/pull/187))

A Testing7 és Testing8 következő méréséhez a lektori mentés friss narrációnál
időszakonként rögzíti a szükséges és engedélyezett tempót. Elkülöníti a
tempóhatár túllépését a gyorsítás után is túl hosszú hangtól. Az időpontlista
formátuma változatlan. Mind a 49 célzott teszt sikerült, köztük a csoport
bontása után megmaradó egyetlen kihagyás és a lektori mentés ellenőrzése.
A korábbi mentésekből az ok nem állítható vissza. Új valós futás és független
meghallgatás szükséges. A #186 öt sikeres ellenőrzéssel beolvadt.

### 2026-12-19 — Digitális csend mérése ([#189](https://github.com/RobCZart82/AI-Video-Dubber/pull/189))

A #188 koncepció első mérőeszköze az eredeti, nulláról induló, időben
illesztett 16 bites PCM hangon vizsgálja a beszéd és a kézzel védett
időszakok közötti réseket.

```sh
python -m source.silence_audit original.wav speech.srt --protected protected.srt
```

Csak a minden csatornán végig nulla értékű 100 ms-os blokkok számítanak
csendnek. Mindkét szélen 300 ms tartalék marad. Tíz célzott teszt sikerült.
A 45 másodperces mesterséges néma WAV-on az első 20 másodpercet beszédként,
az utolsó 15-öt védettként jelölve a mérés 20 300–29 700 ms-ot adott.
Egyetlen halk jobb oldali minta is megszakította a csendet a külön próbában.
A mérés nem engedélyezi a narráció áthelyezését. A szándékos szünetek,
a háttérzaj és a valós gitárhangok értékelése még nyitott.

### 2026-12-19 — Közvetlenül elérhető csend ([#190](https://github.com/RobCZart82/AI-Video-Dubber/pull/190))

A #189 öt zöld ellenőrzéssel beolvadt. A mérőeszköz új `--adjacent`
kapcsolója feliratonként legfeljebb 2 másodpercnyi korábbi kezdést és
5 másodpercnyi hosszabbítást vizsgál. Az első hallható minta vagy védett
határ előtt 300 ms tartalékot hagy. A közös szünetből először az előző
mondatnak számol időt. A 13 célzott teszt sikerült.

A helyi Testing8 nulláról induló változatának első hangsávján (48 kHz PCM),
a mentett magyar felirat 204 időablakával, külön védelmi lista nélkül
21 szakasznál összesen 6200 ms lehetséges többletidőt mértünk. Közülük
11 pontosan egyezett a régi lektori mentés 105 eredeti hangon maradt
időablakának egyikével. Ebből még nem tudjuk, hány magyar mondat férne el.
A mérés nem módosít hangot. Következő lépés a tényleges narrációhosszal
való összevetés és a szándékos szünetek kézi ellenőrzése.

### 2026-12-19 — A teljes narráció helyigénye ([#191](https://github.com/RobCZart82/AI-Video-Dubber/pull/191))

A #190 öt sikeres ellenőrzés után beolvadt. Friss lektori mentéskor a
kimaradt szakaszokhoz rögzítjük a tömörítés és gyorsítás előtti hang hosszát
48 kHz-es mintákban. A mérés a szükséges többletidőt felfelé kerekíti,
előbb a végén, majd az elején keres helyet. A maradék hiány a `shortfall_ms`.

```sh
python -m source.silence_audit original.wav target-hu.srt --review translation-review.json
```

58 célzott teszt sikerült. A 20 másodperces ablakhoz adott 5 másodperc
a szintetikus próbában elég volt. A Testing8 nulláról induló változatával,
a mentett magyar felirattal és az Imre modellel végzett új narrációs próbán
116 kimaradt szakaszból 11 mellett volt összesen 3500 ms közvetlen digitális
csend. Egyik teljes mondat sem fért volna el így természetes tempóban.
A szintézis változhat. Külön védelmi lista, teljes export és meghallgatás
nélkül mértünk. A következő vizsgálat a halk háttérzaj és a védendő hangok
elkülönítése. A mérés nem engedélyez automatikus időbővítést.

### 2026-12-19 — Halk háttérzaj vizsgálata ([#192](https://github.com/RobCZart82/AI-Video-Dubber/pull/192))

A #191 öt zöld ellenőrzéssel beolvadt. A `source.silence_audit` előző
parancsához adott `--screen-noise` külön jelentésben vizsgálja a 48 kHz-es
hang halk, zajszerű szakaszait. A kísérleti szűrő csatornánként figyeli
a csúcsértéket, a 10 ms-os részek előjelváltásait és energiáját.
A védett szakaszok és a biztonsági távolságok változatlanok.

17 célzott teszt sikerült. A mesterséges halk zaj átment, a jobb oldali
440 Hz-es halk hang és a rövid csúcs fennakadt. A Testing8 előző mérésének
116 kimaradt szakaszán mindkét módszer 3500 ms-ot talált, természetes tempóban
egyik teljes mondat sem fért el. A küszöbök kísérletiek, egyes zenei hangok
is átjuthatnak. A szűrő nem módosítja a narrációt. Következő lépés a kézzel
megjelölt zajok, pengetések és lecsengések összehasonlítása a találatokkal.

### 2026-12-20 — Független jelölések összevetése az időbővítéssel ([#193](https://github.com/RobCZart82/AI-Video-Dubber/pull/193))

A #192 öt zöld ellenőrzéssel beolvadt. A csend és a halk zaj alapján javasolt
időbővítések most külön értékelhetők kézzel jelölt, független SRT alapján.

```sh
python -m source.silence_audit original.wav target-hu.srt --screen-noise --reference listening.srt
```

A meghallgató a javaslatok ismerete nélkül jelölje a felhasználható részeket
`safe`, a pengetést, lecsengést és a szándékos szünetet `protected` szöveggel.
A bizonytalan részek maradjanak jelöletlenül. A referencia csak a mérés után
kerül az értékelésbe. A jelentés külön összesíti a három kategóriát, és
feliratonként megadja a védett részekkel való ütközés pontos időhatárait.

19 célzott teszt sikerült. Három másodperc mesterséges csendnél mindkét
módszer 1700 ms javaslatából 500 ms ütközést és 1200 ms ellenőrizetlen
időt mértünk. A Testing7 és Testing8 független jelölése még hiányzik.
A jelentés a lehetséges teljes bővítést vizsgálja, a narráció változatlan.

### 2026-12-20 — Teljes mondat enyhe gyorsítással ([#194](https://github.com/RobCZart82/AI-Video-Dubber/pull/194))

A #193 öt sikeres ellenőrzéssel beolvadt. A szünetvédett automatikus módban
a motor rövidítés előtt kipróbálja a teljes magyar mondatot, ha várhatóan
legfeljebb 1,10-szeres tempóval elfér. Az alacsonyabb beállított korlátot
is betartja. Csak az időablakba ténylegesen beleférő, nem néma eredményt
fogadja el. Egyébként folytatja a korábbi rövidítési eljárást. A szünetek
és a felület változatlanok.

50 célzott teszt sikerült. A valódi FFmpeg egy 52 000 mintás mesterséges
hangot 1,10-szeres tempóval 47 223 mintára alakított, így az elfért egy
48 000 mintás ablakban. A magyar beszéd természetességét és a ténylegesen
elkerült rövidítések számát valós mintán még ellenőrizni kell.

### 2026-12-20 — Tagadó névmások és félrefordított dalcím ([#195](https://github.com/RobCZart82/AI-Video-Dubber/pull/195))

A #194 mind az öt ellenőrzéssel beolvadt. A mentett feliratpárok átnézésekor
a Testing8 két szakaszán (538,78 és 593,66 s) tévesen hozzáadott tagadást
jelzett az ellenőrző. Most a `none`, `neither`, `nor`, `nobody` és `nowhere`
alakokat is felismeri. Az újramérésben mindkét téves jelzés megszűnt.
A Testing7 elején (1,23–6,05 s) a fordítás szó szerint értelmezte a
Money for Nothing dalcímet. Gitáros környezetben a hiányzó cím most külön
lektori jelzést kap. Az eredeti általános tagadási jelzés itt megmaradt.

Az első próbából hiányzott az FFmpeg elérési útja. A médiaeszközökkel
megismételve mind az 55 célzott teszt sikerült. A változás csak figyelmeztet,
a fordítást nem írja át. A jelentés és a kiejtés kézi ellenőrzése nyitott.

### 2026-12-20 — A Testing7 dalcímének helyreállítása ([#196](https://github.com/RobCZart82/AI-Video-Dubber/pull/196))

A #195 öt zöld ellenőrzéssel beolvadt. A gitáros szótár most felismeri
a Money for Nothing jobbkéz-technikájáról szóló magyarázat konkrét
félrefordítását. A javításhoz a gitáros környezet, az angol technikai
kifejezés és a hibás magyar szövegrész együttes egyezése kell. A mondat
többi része megmarad. A kézi fordítás továbbra is elsőbbséget élvez.

64 célzott teszt sikerült. A mentett Testing7 feliratpáron a szótár
újrafuttatása egyetlen szakaszt módosított a memóriában (1,23–6,05 s).
A címre és a hozzáadott tagadásra vonatkozó két jelzés ott megszűnt.
Ez mintaspecifikus javítás. Más címek felismerése, az újrafordított videó
időzítése és a dalcím kiejtése külön ellenőrzést igényel.

### 2026-12-20 — Gyorsított és rövidített narráció lektori ellenőrzése ([#197](https://github.com/RobCZart82/AI-Video-Dubber/pull/197))

A #196 öt sikeres ellenőrzéssel beolvadt. Friss lektori mentéskor a
`narration_adjustments` lista a ténylegesen beillesztett, gyorsított vagy
rövidített hangokhoz megadja az időablakot, a kezdést, a teljes és a végső
hanghosszt, a tempószorzót és a rövidítés tényét. Elvetett próbát nem számolunk.
Visszaállított hanghoz korábbi mérés hiányában nem készítünk becslést.

50 célzott teszt sikerült. A Testing7 régi magyar feliratával és az Imre
modellel újragenerált narrációban hét gyorsított rész mindegyike belefért
az időablakába. Rövidített rész nem volt, 17 szakasz maradt eredeti hangon.
A régi felirat miatt ez nem ellenőrzi a #196 fordítását. A próba nem
tartalmazott teljes exportot vagy független meghallgatást.

### 2026-12-20 — Ellentétes hangerő- és erősítésutasítások ([#198](https://github.com/RobCZart82/AI-Video-Dubber/pull/198))

A #197 öt zöld ellenőrzéssel beolvadt. A P0 lektori ellenőrzésben a
`possible_reversed_audio_level` jelzés megadja az időpontot, ha például
az angol magyarázat az erősítés növelését, a magyar szöveg a csökkentését
kéri. A hangerőt és az erősítést külön vizsgáljuk. A jelzés nem írja át
a fordítást.

56 célzott teszt sikerült. Nyolc mondatpáron vizsgáltuk az irányváltást,
az eltérő szabályzókat, a tagadást és a többirányú utasításokat. A szabály
csak néhány kifejezett utasítást ismer fel. A tagadó és összetett mondatok
irányát kézzel kell ellenőrizni. Valós mintán a pontosság még nincs igazolva.

### 2026-12-20 — Lektori jelentés teljes narrációs kiesésnél ([#199](https://github.com/RobCZart82/AI-Video-Dubber/pull/199))

A #198 öt zöld ellenőrzéssel beolvadt. A december 19-i audit harmadik
pontja alapján a motor akkor is kiírja a kért jelentést, ha egyetlen mondat
sem fér el. Bekapcsolt lektori mentésnél a feldolgozó megőrzi a feliratokat,
az időablakokat és a szükséges tempókat. A hibát továbbadja, export nem indul.

52 célzott teszt sikerült. A valódi Imre modellel egy 100 ms-os mesterséges
ablakban a szükséges szorzó 15,325 volt. A parancs 1-es hibakóddal zárult,
a jelentés megmaradt, kész WAV nem keletkezett. A teljes folyamat hibáját
szimuláltuk. A telepített alkalmazásban ezt az esetet még ellenőrizni kell.

### 2026-12-20 — A teljes szinkron tárhelybecslése ([#200](https://github.com/RobCZart82/AI-Video-Dubber/pull/200))

A #199 öt zöld ellenőrzéssel beolvadt. A december 19-i audit negyedik
pontjához a szétválasztás és az export egyidejű munkafájljait szakaszonként
becsüljük. Az exportnál négy forrás-felbontású PCM fájlt, a 48 kHz-es
narrációt és az új 192 kbit/s AAC hangsávot is figyelembe vesszük. Ha a
célmappában a merev hivatkozás próbája sikertelen, további helyet számolunk
a háttér, a narráció és a videó másolatára. Ez folytatás nélkül túlbecsülhet.

380 helyi tesztből 378 sikerült, kettő kimaradt. Egyórás 48 és 96 kHz-es
sztereó metaadatokkal, szimulált másolással és a becslésnél egy bájttal
kevesebb hellyel a program már indulás előtt leállt. A valódi rövid többnyelvű
MP4 próbája sikerült. A hosszú, megszakított és folytatott feldolgozás
tényleges tárhelycsúcsának mérése külön feladat.

### 2026-12-20 — Félbemaradt másolat eltávolítása folytatáskor ([#201](https://github.com/RobCZart82/AI-Video-Dubber/pull/201))

A #200 öt sikeres ellenőrzéssel beolvadt. A helyhiány próbája közben
reprodukáltuk, hogy merev hivatkozás nélkül a folytatási fájl másolása
három bájt után megszakítva részleges munkafájlt hagyott a célútvonalon.
Ez az azonos útvonalra történő azonnali újrapróbálást akadályozta.

A visszaállítás és az export közös másolási eljárást használ. Hiba esetén
csak a saját félkész másolatát távolítja el. A javítás előtt elbukó próba
most ugyanabból a mentésből sikeresen visszaállítja a teljes hangot.
381 helyi tesztből 379 sikerült, kettő kimaradt. A tárhelyhibát szimuláltuk,
a fizikai meghajtón végzett hosszú megszakítási próba még nyitott.

### 2026-12-20 — Memória és szabad tárhely lépésenként ([#202](https://github.com/RobCZart82/AI-Video-Dubber/pull/202))

A #201 öt sikeres ellenőrzéssel beolvadt. A [mérő](PIPELINE_BENCHMARK.md)
lépésenként rögzíti a memória és a teljes futás kezdetéhez viszonyított
szabadhely-csökkenés mintavételezett csúcsát. Sikertelen induló mérés esetén
a különbség ismeretlen marad. Tíz célzott teszt sikerült.

Két külön, tízperces szintetikus sztereó WAV írásakor 48 kHz-en 115 052 544,
96 kHz-en 230 252 544 bájt szabadhely-csökkenést mértünk 100 ms-os mintavétellel.
A kötet többi használója is befolyásolja az eredményt. Ez a mérő próbája volt.
A teljes hosszú szinkron, megszakítás és folytatás mérése még nyitott.

### 2026-12-20 — Testing8 megszakítás, folytatás és teljes export ([#203](https://github.com/RobCZart82/AI-Video-Dubber/pull/203))

A #202 öt zöld ellenőrzéssel beolvadt. Az `a9e7e9f` főágon a parancssori
mérőt futtattuk Apple M1 gépen, macOS 26.7.4, Python 3.11.18 és FFmpeg 7.1
környezetben, helyi modellekkel. A Testing8 nulláról induló változata
1351,35 s hosszú, sztereó 44,1 kHz-es. A bemenet SHA-256 értéke
`69fdb00233e23b3655fd5a220ba79ba3027fe9bfa1ae65bb13efdd70d74032f9`.

Az átírás közben kért leállás az első lépés után, 92,86 s-nál történt.
Kimeneti videó nem maradt. Ugyanazon célra a `--resume` betöltötte a mentett
átiratot és 577,897 s alatt elkészült az export. A kódolt kép és az eredeti
angol hang SHA-256 értéke sávonként egyezett. A magyar sztereó sáv az alapértelmezett.

| Lépés | Idő (s) | Mintavételezett összesített RSS (MB) | Szabadhely-csökkenés a folytatás kezdetétől (MB) |
|---|---:|---:|---:|
| Átirat visszaállítása | 0,013 | 29 | 1 |
| Fordítás | 137,514 | 700 | 2 |
| Ellenőrzés | 0,085 | 30 | 2 |
| Narráció | 55,137 | 727 | 137 |
| Hangszétválasztás | 334,602 | 1791 | 632 |
| Export | 47,024 | 103 | 1257 |

A 0,5 másodperces mintavétel 1143 mintát adott, egy folyamatolvasási hibával.
A kötet szabad helye legfeljebb 1 257 484 288 bájttal csökkent az előzetesen
becsült 1 223 378 751 bájthoz képest. Más folyamatok is írhatnak a kötetre.
A teljes feldolgozás becsléséhez ezért kísérleti 5% tartalékot adtunk.
Az új becslés ugyanarra a bemenetre 1 284 547 689 bájt. A 30 célzott teszt
sikerült. Ez egyetlen mérés, a 48 és 96 kHz-es teljes próba még nyitott.

**Nyitott minőségi probléma.** A fordítás a felismert idő 100%-át lefedte,
de 117 szakaszon 689,66 s maradt eredeti hangon az 1195,77 s feliratidőből
(57,7%). Ez időablakarány. A ténylegesen hallható angol beszéd hosszát,
a gitárhangot és a fordítást független meghallgatással kell ellenőrizni.
A videó és a nyers jelentések helyben maradtak. A próba nem telepítőteszt.

### 2026-12-20 — Kísérlet a generált narráció halk végével ([#204](https://github.com/RobCZart82/AI-Video-Dubber/pull/204))

A #203 öt zöld ellenőrzéssel beolvadt. A külön bekapcsolható parancssori
próba kizárólag a generált magyar hangot érinti. Ha az önálló mondat a
tempóhatár mellett is túl hosszú, legfeljebb 150 ms-ot hagy el a végéből,
csak a szükséges mértékben. A 16 bites minták abszolút értéke az elhagyott
részben és az előtte megtartott 120 ms-ban sem lépheti túl a 32-t.
A végső PCM-nek bele kell férnie az eredeti ablakba.

385 helyi tesztből 383 sikerült, kettő kimaradt. A Testing8 mentett magyar
feliratával, Imre hanggal és 1,25-szörös felső korláttal a végső próbán
egyetlen 2,92 másodperces ablak fért be így, 6473 minta elhagyásával.
114 ablak maradt eredeti hangon. A szintézis változékonysága miatt ez nem
közvetlen összehasonlítás a #203 futásával. A halk szóvégek sérülése
meghallgatás nélkül nem zárható ki. Az egyszerű módban a próba kikapcsolva marad.

### 2026-12-20 — Kétirányú időbővítés jóváhagyott csendben ([#205](https://github.com/RobCZart82/AI-Video-Dubber/pull/205))

A #204 öt zöld ellenőrzéssel beolvadt. A parancssori próba a teljes mondat
tényleges hanghossza alapján először a következő, majd a megelőző csendet
használja fel. Csak akkor bővít, ha a teljes mondat gyorsítás nélkül elfér.
A határ 5 másodperc utána és 2 előtte, 300 ms ráhagyással. A halk zaj,
az ismeretlen és a védett szakasz bővítésre nem használható.

386 tesztből 384 sikerült, kettő kimaradt. A kétirányú próbában 700 ms
későbbi befejezéssel és 300 ms korábbi kezdéssel a teljes PCM változatlan
maradt. A valódi Imre hanggal, mesterséges csendben az egy másodperces
ablak 2135 ms-mal bővült, mind a 150 466 minta elfért. Ez a próba kézi
jóváhagyást igényel. Az automatikus tartalomfelismerés és a független
meghallgatás nyitott. Az egyszerű mód működése változatlan.

### 2026-12-20 — A védett címkék ellenőrzése felolvasás előtt és után ([#206](https://github.com/RobCZart82/AI-Video-Dubber/pull/206))

A #205 öt zöld ellenőrzéssel beolvadt. A parancssori kísérletben a
`protected` címke eddig csak a bővítést korlátozta. Reprodukáltuk, hogy
az eredeti felirat 1 ms-os átfedése mellett is elindult a felolvasás.
Most ütközéskor a motor a szintézis előtt leáll. A kész narráció mintáit
is ellenőrzi a védett időszakokban a kimenet közzététele előtt.

387 helyi próbából 385 sikerült, kettő kimaradt. A kiegészített célzott
próba szándékosan hibás időtervvel is igazolta a második ellenőrzést.
A pontosan érintkező határok megengedettek. A címkézés helyessége és a
WAV időbeli illeszkedése továbbra is kézi ellenőrzést igényel.

### 2026-12-20 — AVD-010 · Forráshang kiválasztása és nyelvi címkéje

A #206 utáni auditban angol 5.1 mellett a felület automatikusan a magyar sztereó sávra váltott. A javítás után a felület és a parancssor csak egyetlen támogatott, angolként jelölt sávot választhat automatikusan. Egyébként a felület választást kér, a parancssor a `--audio-stream-index` kapcsolót igényli. Az export megőrzi a kiválasztott sáv hárombetűs kódját. A beszédfelismerő továbbra is angol.

A helyi 391 próbából 376 sikerült, 15 opcionális próba kimaradt. A 14 másodperces vegyes bemenet választás nélkül a modellek előtt megállt. Kézi sávindexszel és ellenőrzött feliratokkal a második sáv magyar címkéje és a kódolt hang SHA-256 értéke megmaradt. A többcsatornás hang lekeverése külön feladat.

#### A december 20-i audit további sorrendje

1. **AVD-011.** Részleges felismeréskor a hiány időpontját a napló és a folytatás is őrizze meg. A 15 másodperces próba 3 másodperc szövege mellett legyen látható a 12 másodperces bizonytalan rész.
2. **AVD-012.** A fordításellenőrző külön jelezze a tört megfordítását, a módosítójel másik hangra és a százalékjel másik számra kerülését.
3. **AVD-013.** Folytatáskor maradjon meg a narráció gyorsításának és rövidítésének részletes jelentése. Ellenőrizzük a mentés nélküli és az újraindított futás egyezését.
4. **AVD-009.** A Testing7 új próbájában 37,84 / 114,45 másodperc, a #203 Testing8 mérésében 689,66 / 1195,77 másodperc maradt eredeti hangon. Mérjük az időhöz igazított magyar változatokat változatlan tempókorláttal. A 85, 95 és 98 százalékos narrációs lefedettség javasolt belső, béta és stabil cél. A feliratidő önmagában nem minőségi igazolás.
5. **AVD-014.** Ellenőrizzük a motiváció és a kötelezettség, valamint a tagadás és a műszaki tartalom megőrzését. Új mintákon, független meghallgatással értékeljük a helyi lektort. Ezután következhet a háttérhang, a fizikai platformpróba és a terjesztési feltételek ellenőrzése.

### 2026-12-20 — Lektori jelentések, részleges átirat és folytatás

Az AVD-010 javítása [#207](https://github.com/RobCZart82/AI-Video-Dubber/pull/207) alatt öt sikeres ellenőrzéssel beolvadt. A következő változások a lektori jelentés pontosságát szolgálják.

- **AVD-011.** Az időzített felismerésből hiányzó részeket a rendszer külön jelöli, a zenét elkülöníti a bizonytalan időszakoktól. A mentett átirat visszatöltése ugyanazokat az időpontokat adja. A 15 másodperces próbában 3 másodperc a felismert rész, 12 másodperc ellenőrizendő. Időzítés nélküli szövegből a szavak tényleges határa nem állapítható meg.
- **AVD-012.** Egyező szám- és jelgyakoriság esetén is összevetjük a törteket, módosított hangokat, százalékokat és néhány műszaki mértékegységet. Az ellenőrzés figyelmeztet, automatikus átírást nem végez.
- **AVD-013.** Folytatható automatikus narrációnál a WAV és a részletes jelentés együtt érvényes. Sérült jelentésnél a hangot is újra előállítjuk. Az eredeti hangra visszaváltó narrációt továbbra is újraszámoljuk.

A helyi 395 tesztből 380 sikerült, 15 opcionális kimaradt. A 14 másodperces kétsávos videót valós modellekkel a narráció után megszakítottuk. A folytatás újrahasználta a WAV-ot, a két translation-review.json bájtra egyezett és az export elkészült. Külön szimulált próba ellenőrizte az 1,18-szoros gyorsítás megőrzését. A következő szakasz az AVD-009 és az AVD-014 közös minőségi mérése.

### 2026-12-20 — AVD-009 és AVD-014 · Első ellenőrzött változatok

A [#208-as PR](https://github.com/RobCZart82/AI-Video-Dubber/pull/208) öt sikeres ellenőrzés után beolvadt. A következő parancssori próba csak akkor használja az időpontra illesztett, külön megadott magyar szöveget, ha az alapváltozat túl hosszú. A tempóhatár és az időablak azonos marad. A fordításellenőrző a szándék elvesztésének néhány esetét külön jelzi. A szöveg jelentését továbbra is embernek kell ellenőriznie.

A Testing7 mentett feliratával hat kézzel előkészített rövid változatból egyet használt a program. Az 1,230–6,050 s ablakban az eredeti 326 009 minta helyett 229 599 mintát kapott 48 kHz-en, gyorsítás nélkül. Ezzel 4,82 s feliratidő menthető ebben a futásban. Összesen 14 ablak, 22,27 s maradt eredeti hangon a 114,45 s feliratidőből. A szintézis változékonysága miatt a korábbi 37,84 s-hoz képest a teljes különbség nem tulajdonítható ennek a módosításnak. A privát feliratok és hangok helyben maradtak.

398 helyi tesztből 383 sikerült, 15 opcionális kimaradt. Nyitott az új anyagokon végzett független meghallgatás, a helyi lektor összehasonlítása és az automatikus változatok minőségi mérése. A két auditpont részben teljesült, a próba az egyszerű módban nincs bekapcsolva.

### 2026-12-20 — AVD-009 · A magyar narráció időbeli lefedettsége ([#210](https://github.com/RobCZart82/AI-Video-Dubber/pull/210))

A #209 főági ellenőrzései sikerültek. A lektori translation-review.json új `narration_coverage` mezője a magyar feliratablakok idejéből levonja az eredeti hangon maradt részek metszetét. A `percent` az így megmaradó idő aránya százalékban. A szüneteket nem számoljuk bele. A `fallback_outside_target_ms` eltérő időzítésre figyelmeztethet. Feliratvázlatnál nincs narrációs adat, üres célfeliratnál a százalék értéke null. A parancssori `source.translation_review --narration-fallbacks` a részletes felolvasási jelentést és a régi intervallumlistát is kezeli.

64 célzott teszt sikerült. A szintetikus példában a teljes fordítás mellett 500 ms feliratidőből 300 ms maradt narrációra (60%). A mentett jelentés nem ismétli meg a feliratok szövegét. Ez az időablakok mérése, a hallható beszédhosszt és jelentéshűséget továbbra is külön kell ellenőrizni.

### 2026-12-20 — AVD-014 · Nem kötelező vagy tilos? ([#211](https://github.com/RobCZart82/AI-Video-Dubber/pull/211))

A #210 után a főág mindkét futása sikerült. A tagadás mindkét nyelven megmaradhat akkor is, ha a fordítás egy választható lépésből tiltást csinál, vagy fordítva. A lektori jelentés ezt külön `check_obligation` jelzéssel mutatja. A program nem írja át a feliratot. Ha egy időablakban mindkét jelentés előfordul, a megfeleltetést a lektorra hagyjuk.

A javítás előtt négy jelentéscsere észrevétlen maradt. Utána mind a 28 célzott teszt sikerült, a helyes és vegyes példákkal együtt. A közvetett megfogalmazások megítélése és az új minták független meghallgatása nyitott.

### 2026-12-20 — Háttérhang a fájl két szélén ([#212](https://github.com/RobCZart82/AI-Video-Dubber/pull/212))

A #211 mindkét főági futása sikerült. Ha a beszédablak a fájl elején indul vagy a végéig tart, az átúsztatás az adott szélen visszahozta az eredeti hangot. Az első és az utolsó mintán akár teljes hangerővel is hallatszhatott az eredeti beszéd. Csak a megmaradó eredeti hanggal közös határon keverünk át.

Javítás előtt mindkét új sztereó próba hibázott. Utána 46 háttérhang- és folyamatpróba sikerült. A teljes ablakban végig a 20 dB-lel halkított háttér maradt, a két szélső némítás között az eredeti minták változatlanok. Nyitott a valódi beszédindítások és lecsengések helyi meghallgatása.

### 2026-12-20 — Csúcstartalék háttérhang nélküli AAC-exportnál ([#213](https://github.com/RobCZart82/AI-Video-Dubber/pull/213))

A #212 után mindkét főági futás sikerült. A háttér nélküli narráció eddig elkerülte a limitert. A 48 kHz-es, 660 Hz-es, 0,999 amplitúdójú szintetikus próbán az új hangsáv visszafejtett valódi csúcsa +0,1 dBTP volt. A keveréshez használt 0,85-ös korláttal −0,7 dBTP-t mértünk, ezért az önálló narrációnál 0,80-as korlátot választottunk. A kevert sáv és az eredeti hangsáv másolása változatlan.

A helyi FFmpeg mérés ugyanazon a mintán −1,9 dBTP-t adott. Az új regressziós próba a visszafejtett AAC-t méri, mind a 88 célzott teszt sikerült. Ez a mérés nem garantál minden felvételre azonos csúcsot. Nyitott a dinamikus beszédminták helyi meghallgatása és a fizikai platformpróba.

### 2026-12-20 — Hiányos telepítőleltár felismerése ([#214](https://github.com/RobCZart82/AI-Video-Dubber/pull/214))

A #213 után mindkét főági futás sikerült. A megadott `--bundle` könyvtár korábban üresen is átmehetett az ellenőrzésen, és a bejárás kihagyhatott olvashatatlan almappákat. A leltár most hibát jelez, ha nincs rendes fájl vagy a bejárás hiányos. A többi fájl ellenőrzőösszege megmarad. A hivatkozásokat nem követjük. A kapcsoló továbbra is elhagyható.

Mindhárom új próba először hibázott, majd mind a 11 leltárteszt sikerült. Linuxon olvasási jog nélküli almappával is igazoltuk a részleges eredményt. Nyitott a tényleges telepítők összevetése a telepített állapottal, a fizikai gépes próba és a terjesztési feltételek kézi felülvizsgálata.

### 2026-12-20 — FFmpeg és FFprobe ellenőrzése a terjesztési leltárban ([#215](https://github.com/RobCZart82/AI-Video-Dubber/pull/215))

A #214 mindkét főági futása sikerült. A helyi FFmpeg a `--version` kapcsolóra 8-as, az FFprobe 1-es hibakódot adott. Mindkettőnél `-version` és `-buildconf` szükséges. A Whisper kapcsolója változatlan. A megtalált médiaeszközöknél a hiányos ellenőrzőösszeg-, verzió- vagy konfigurációs adat és a projekt által kizárt `--enable-nonfree` beállítás most hibát jelez. A hiányzó opcionális program továbbra is csak leltáradat.

A regressziós próbák a módosítás előtt hat hibát jeleztek. Utána mind a 15 leltárteszt sikerült. Linuxon a 7.1.6-os FFmpeg és FFprobe mindkét lekérdezése 0-val tért vissza, a kizárt kapcsoló egyikben sem szerepelt. Nyitott a telepítőkben ténylegesen szereplő binárisok, a hozzájuk tartozó források és a terjesztési feltételek ellenőrzése.

### 2026-12-20 — A csomagolt médiaeszközök azonosítása ([#216](https://github.com/RobCZart82/AI-Video-Dubber/pull/216))

A #215 után mindkét főági futás sikerült. A fejlesztői gépen ellenőrzött FFmpeg és FFprobe eltérhet a telepítőbe kerülő példánytól. A `--bundle` leltár ezért minden ilyen nevű fájl SHA-256 értékét a megfelelő ellenőrzött programéval veti össze, a Windows .exe neveket is beleértve. A fájlok bejárása nem futtatja a talált programokat. Eltérés, hiányzó összehasonlítási alap vagy hivatkozás esetén külön hibát kapunk.

Mindkét új regressziós próba először hibázott. A javítás után 17 leltárteszt sikerült. Linuxon a két valódi program másolata egyezett, majd egy bájt hozzáírása után csak az FFprobe másolatát jelezte a leltár. Az átnevezett fájlokat a név szerinti ellenőrzés nem ismeri fel. Nyitott a tényleges Windows- és macOS-telepítők összevetése a telepített állapottal és a források kézi ellenőrzése.

### 2026-12-20 — Fájlok ellenőrzése a telepített alkalmazás első indítása előtt ([#217](https://github.com/RobCZart82/AI-Video-Dubber/pull/217))

A #216 mindkét főági futása sikerült. A Windows és macOS telepítési próba a csomagolás előtt mentett leltárhoz hasonlítja a telepített fájlok relatív útvonalát, méretét, SHA-256 értékét és a hivatkozások célját. Hiány, változás és többlet esetén a próba az indítás előtt leáll. Windows alatt az Inno Setup által létrehozott unins000.exe és unins000.dat csak a telepítési gyökérben, rendes fájlként kivétel.

Helyben 21 teszt sikerült. A parancssori próba egyezéskor 0-val, azonos méretű tartalomcsere után 1-gyel tért vissza. A fájllista nem igazolja a jogosultságokat, az összetevők eredetét vagy a fizikai gépen végzett teljes videós munkafolyamatot. A meghallgatás, az offline platformpróba és a források kézi ellenőrzése nyitott.

### 2026-12-20 — Magyar USB-kiejtés a felolvasásban ([#218](https://github.com/RobCZart82/AI-Video-Dubber/pull/218))

A #217 mindkét főági futása sikerült. Az Imre modell fonémáiban az USB egyetlen szóként jelent meg. A felolvasásban most magyar betűnevekkel adjuk át az USB, USB-A, USB-B és USB-C alakokat, néhány gyakori toldalékot és összetételt is kezelve. A felirat eredeti írásmódja megmarad. A TRS, TRRS és DSP betűzése már működött, ezeken nem változtattunk.

A javítás előtt 11 kiejtési elvárás nem teljesült. Utána 82 célzott próba sikerült. Három új, szintetikus mondatból régi és új Imre-hang készült. A két csatlakozót említő mondat az adott mérésben 3,91 helyett 5,26 másodpercig tartott. A tempókorlát változatlan. Nyitott a természetesség meghallgatása és a hosszabb kiejtés hatása a szűk időablakokra. Privát média nem került a tárolóba.

### 2026-12-20 — AVD-009 · USB-betűzés rövid időablakban ([#219](https://github.com/RobCZart82/AI-Video-Dubber/pull/219))

A #218 mindkét főági futása sikerült. A három Imre-próbamondat mentett régi és betűzött hangját 2–4,5 másodperces ablakokban, 250 ms lépéssel játszottuk vissza a narrációs illesztőben. A 33 ablak összesen 107,25 s. A régi kiejtéssel 23 ablak (83,25 s), a tagolt betűzéssel 17 (63,50 s) fért el.

Ha az eredeti felolvasás már az engedélyezett tempóval is túl hosszú, a védett szünetes, adaptív magyar rövidítés egybeírt betűnevekkel is próbálkozik. A próba az USB-C esetén „úesbécé”. Csak rövidebb, nem néma változatot fogadunk el. A felirat és az 1,25-szörös felső határ változatlan. Az új változat ugyanazon ablakokból 24-et fedett le (86,25 s, 80,42%). A mérés valós FFmpeg tempóillesztést használt, a szintézist ablakonként nem ismételtük.

92 célzott teszt sikerült. A regresszió a határon és fölötte is vizsgálja a próbálkozások számát és a szünetet. Az eredmény nem általánosítható teljes videókra. A betűk érthetősége és természetessége független meghallgatást igényel.

## 2026. december 24. – A kihagyott időszakok gyorsabb feldolgozása

A 0.1.10-dev mentett változatában minden feliratnál újraindult a kihagyott időszakok keresése. A rendezett időablakokat most egyetlen előrehaladó mutató követi. Az átfedő, fordított vagy üres időablakoknál a program írás előtt leáll. Részleges fedésnél továbbra is megmarad a feliratsor a maszkban.

74 célzott teszt sikerült. Linuxon, Python 3.12.16 alatt 6000 felirat és 2000 kihagyás mellett öt futás mediánja 476 ms-ról 35 ms-ra csökkent. A két SRT SHA-256 értéke egyezett. A mérés csak a maszk előállítására vonatkozik. A #221 beolvasztása után a 91f284b változattal 75 célzott teszt sikerült, a folytatás tesztjével együtt. Az ismételt mérés 51 ms volt, változatlan kimenettel.
