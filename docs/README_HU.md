# AI Video Dubber

**Nézd és értsd meg a videókat a saját nyelveden.**

[English](../README.md) | Magyar

Az AI Video Dubber egy fejlesztés alatt álló, ingyenes, nyílt forráskódú asztali
alkalmazás, amely videók szinkronizálásában segít a saját számítógépeden.
Oktatóvideókhoz, bemutatókhoz, interjúkhoz és ismeretterjesztő filmekhez készül.

## Funkciók

- Angol nyelvű MP4-videóhoz magyar narráció készítése.
- Váltás a szinkronizált és az eredeti hangsáv között a megfelelő lejátszóban.
- Az eredeti videókép megőrzése újrakódolás nélkül.
- A fordítás ellenőrzése és javítása a narráció elkészítése előtt.
- Zene, hangszerhangok és bemutatóhangok megőrzése (kísérleti).
- Helyi feldolgozás a szükséges eszközök telepítése után, fizetős AI-előfizetés nélkül.

## Hogyan működik?

1. Válassz egy videót.
2. Készíts átiratot és fordítást a beszédből.
3. Ellenőrizd a fordítást, majd készítsd el az új narrációt.
4. Mentsd el az új videót választható hangsávokkal.

Az eredeti fájl változatlan marad. A jelenlegi előzetes több lépésből áll;
a könnyebben használható, egységes munkafolyamat még fejlesztési cél.

## Letöltés és elérhetőség

**Jelenlegi állapot: 0.1.0-dev – korai fejlesztői előzetes.**

A célplatformok Windows és macOS. Telepítőcsomag még nincs.
Az előzetes jelenleg forráskódból futtatható a szükséges helyi eszközökkel és
AI-modellekkel. A beállításokat a [fejlesztői útmutató](development/DEVELOPER_GUIDE.md) ismerteti.

Valós angol–magyar videótesztek készültek, de a fordítás pontossága,
a beszéd időzítése és a háttérhangok szétválasztása még javítandó.
A kísérleti magyar hangsávban az eredeti beszéd maradványai hallhatók lehetnek.

## Dokumentáció

| Felhasználóknak | Fejlesztőknek |
|---|---|
| [Magyar kézikönyv (előzetes)](user/USER_MANUAL_HU.md) | [Fejlesztési napló](development/DEVELOPMENT.md) |
| [English user manual (preview)](user/USER_MANUAL_EN.md) | [Technikai útmutató (angol)](development/DEVELOPER_GUIDE.md) |
| | [Technikai útmutató (magyar)](development/GUIDE_HU.md) |
| | [Függőségek és terjesztés](development/DEPENDENCIES.md) |

## Jövőbeli tervek

- Egyszerű telepítés és áttekinthetőbb kezelőfelület.
- Pontosabb fordítás és természetesebb szinkronhang.
- Eredeti zene és hanghatások jobb megőrzése.
- Több beszélő külön hanggal.
- Több forrás- és célnyelv támogatása.

## Licenc

Készítette: **RobCZart**. A programkód licence: [GPL-3.0-or-later](../LICENSE).
A külső modellek és egyéb assetek saját licencfeltételekkel rendelkeznek.
