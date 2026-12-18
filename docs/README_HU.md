# AI Video Dubber

**Nézd és értsd meg a videókat a saját nyelveden.**

[English](../README.md) | Magyar

Az AI Video Dubber egy fejlesztés alatt álló, ingyenes, nyílt forráskódú asztali
alkalmazás, amely videók szinkronizálásában segít a saját számítógépeden.
Oktatóvideókhoz, bemutatókhoz, interjúkhoz és ismeretterjesztő filmekhez készül.

## Mit lehet kipróbálni?

**0.1.10-dev · Fejlesztői előzetes**

A helyi eszközök és modellek beállítása után az egyszerű mód angol MP4-videóból
magyar szinkront készít a gépeden. Fizetős AI-előfizetésre nincs szükség.

1. Tallózd be az angol MP4-et, majd ellenőrizd a mentési útvonalat.
2. Kattints a **Videó szinkronizálása…** gombra, és várd meg a hat lépés végét.
3. Nyisd meg a videót. Alapból magyarul szól. Több hangsávot kezelő
   lejátszóban átválthatsz az eredeti angol hangra.

Az eredeti fájl megmarad. A program átkódolás nélkül másolja a képet és a kiválasztott eredeti hangsávot.
A fordítás néha szó szerinti, ezért ellenőrizd a neveket, számokat és szakkifejezéseket.
A beszéd alatti zene megváltozhat, egyes részletek angolul maradhatnak.
A feliratot a külön fejlesztői munkafolyamatban javíthatod a felolvasás előtt.

## Elérhetőség

Az Apple Silicon és Windows x64 mérnöki előzetesben a Beállításokból
csatlakoztatható az előkészített helyi szinkronmotor. A modellek és a külső
programok továbbra is szükségesek; a teljes Windows-folyamatot fizikai gépen
még nem ellenőriztük.
[Lépések](user/USER_MANUAL_HU.md)

## Dokumentáció

| Felhasználóknak | Fejlesztőknek |
|---|---|
| [Magyar kézikönyv (előzetes)](user/USER_MANUAL_HU.md) · [PDF](user/AI-Video-Dubber-Manual-HU.pdf) | [Fejlesztési napló](development/DEVELOPMENT.md) |
| [English manual (preview)](user/USER_MANUAL_EN.md) · [PDF](user/AI-Video-Dubber-Manual-EN.pdf) | [Technikai útmutató (angol)](development/DEVELOPER_GUIDE.md) |
| | [Technikai útmutató (magyar)](development/GUIDE_HU.md) |
| | [Függőségek és terjesztés](development/DEPENDENCIES.md) |

## Jövőbeli tervek

- Egyszerű telepítés és áttekinthetőbb kezelőfelület.
- Pontosabb fordítás és természetesebb szinkronhang.
- Eredeti zene és hanghatások jobb megőrzése.
- Automatikus beszélőfelismerés és külön hang hozzárendelése a beszélőkhöz.
- Több forrás- és célnyelv támogatása.

## Licenc

Készítette: **RobCZart**. A programkód licence: [GPL-3.0-or-later](../LICENSE).
A külső modellek és egyéb összetevők saját licencfeltételekkel rendelkeznek.
