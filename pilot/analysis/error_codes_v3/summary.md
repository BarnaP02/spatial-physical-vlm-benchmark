# Hiba-kategóriák – összesítés (110 rossz válasz, típusonként 10; egy kódoló: Claude, 2026-11-24)

Fő kód típusonként (kódkönyv: codebook.md; esetenkénti kódok és idézetek: codes.csv):

| típus | FRAME | FACING | SCENE | PHYS | GUESS | ROT |
|---|---|---|---|---|---|---|
| A-S | 10 | | | | | |
| A-P | | | | 4 | 6 | |
| A-P-o | | | | 4 | 6 | |
| A-K | 8 | | | | 2 | |
| A-S-trap | 7 | 3 | | | | |
| A-K-trap | 6 | 4 | | | | |
| A-PC-facing | 6 | 4 | | | | |
| A-PC-figure | 10 | | | | | |
| B-S | | | 1 | | 5 | 4 |
| B-P | | | 5 | 4 | 1 | |
| B-K | | | 1 | | 2 | 7 |
| **összes** | **47** | **11** | **7** | **12** | **22** | **11** |

Mellékkódok: GUESS 14, PHYS 7, FACING 6, ROT 5, SCENE 1. Csali-hivatkozás: a csalis tornyokon lévő 9 A-P / A-P-o elemből 9.

Fő mintázatok (feltáró):
1. FRAME, 0°-os (háttal ülő) bábu: a bal-jobb oldalt tükrözi („Figure faces north. So figure's left is east”). A-S 8/10, A-K 6/8 FRAME-eset ilyen.
2. FRAME, 180°-os bábu, PC-kérdések: „a torony a bábu és a kamera között van, tehát ha a torony felé néz, akkor a kamerától el” (A-PC-figure 10/10, a bevezető „faces the tower” állításából), és fordítva az A-PC-facing-nél.
3. FACING: a csapdakör megfordított bábujánál az irányt feltételezi („Usually seated figure facing up”); FRAME + FACING: „a hátát látom → lefelé, a torony felé néz”.
4. Fizikai kérdések (A-P, A-P-o): tippelés és csali-hatás; a felső hasáb szerkezeten belüli helyzetéből ítél, nem a szülő-alátámasztásból (l3).
5. B-P: félreolvasott alátámasztás (rossz sort tesz az asztalra), vagy jó leolvasás mellett számolási hiba (az alátámasztás szélét a kocka közepétől méri).
6. B-K: a forgatást függőleges tengely körül értelmezi (a 200 fő B-K thinkingből 182 említi a függőleges tengelyt / yaw-t) – a kérdés szövege („rotated 90° clockwise, as seen in the image, and placed on the table”) a modell számára kétértelmű lehet; érvényességi kérdés.

Korlátok: egy kódoló; a képeket a kódoló nem nézte, a modell állításait a jelenet adataival (A: hasáb-geometria, csali szintek; B: kocka-cellák) vetette össze; B-S-nél a képek leolvasása nem ellenőrzött. Típusonként 10 elem: arányok, nem becslések.
