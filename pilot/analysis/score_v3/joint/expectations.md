# Várakozások (V1–V4) – a nagy futtatás

Az előre rögzített várakozások (PILOT_01_struktura_v2 3.7) alkalmazása új adaton, leíró; nem döntenek, és nem hipotézistesztek. Teljesül: a különbség az állított irányba esik (pontbecslés). Az intervallumok (95%, jelenet × ismétlés bootstrap) fedése külön jelölve. Fő szöveg; az l3 a V1–V2-ben benne van, a V3 a könnyű és a nehéz szintet veti össze, mint eredetileg.

## muse-glimmer:30b low

| várakozás | állítás | első | 95% CI | n | második | 95% CI | n | teljesül | intervallumok |
|---|---|---|---|---|---|---|---|---|---|
| V1 | A-K < A-P | 0.692 | 0.621–0.758 | 72 | 0.825 | 0.749–0.892 | 72 | igen | fedik |
| V2 | A-S, bábu 180° < 0° | 0.986 | 0.964–1.000 | 36 | 0.858 | 0.786–0.919 | 36 | nem | nem fedik egymást |
| V3a | A-P nehéz < könnyű | 0.700 | 0.558–0.825 | 24 | 1.000 | 1.000–1.000 | 24 | igen | nem fedik egymást |
| V3b | B-P nehéz < könnyű | 0.645 | 0.505–0.775 | 20 | 0.705 | 0.555–0.845 | 20 | igen | fedik |
| V4 | B-S < B-PC-2 | 0.578 | 0.480–0.675 | 40 | 1.000 | 1.000–1.000 | 40 | igen | nem fedik egymást |

## Összesítés

- V1: 1 / 1 modellnél teljesült
- V2: 0 / 1 modellnél teljesült
- V3a: 1 / 1 modellnél teljesült
- V3b: 1 / 1 modellnél teljesült
- V4: 1 / 1 modellnél teljesült
