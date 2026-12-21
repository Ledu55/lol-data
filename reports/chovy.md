# O Chovy amarela no Mundial?

Fonte: Oracle's Elixir 2018-2026; Mundial = Main Event; sem jogos partial.

## Diferença de ouro aos 15 contra o mid rival

| Recorte | Jogos | GD@15 | Rota ganha | Vitórias | KP até 15 |
|---|---:|---:|---:|---:|---:|
| regular | 717 | +394 | 74.1% | 73.1% | 46.7% |
| playoffs | 150 | +213 | 66.7% | 58.7% | 46.1% |
| msi | 34 | +219 | 61.8% | 58.8% | 46.7% |
| mundial | 97 | +139 | 55.7% | 59.8% | 47.8% |

Outros mids da LCK:

- regular: 7329 jogos, GD@15 -39, rota ganha 47.6%
- playoffs: 730 jogos, GD@15 -44, rota ganha 46.6%
- mundial: 321 jogos, GD@15 +152, rota ganha 57.0%

## pareado_playoffs

Outros (56 pares): queda média -106, ponderada -100, mediana -136. Chovy, média dos anos: -184.

- 2018: liga +34, destino +212 (10 jogos), queda +178
- 2019: liga +492, destino -232 (7 jogos), queda -725
- 2020: liga +381, destino +74 (15 jogos), queda -307
- 2021: liga +515, destino +406 (8 jogos), queda -108
- 2022: liga +500, destino +285 (16 jogos), queda -216
- 2023: liga +283, destino +261 (27 jogos), queda -21
- 2024: liga +483, destino +191 (26 jogos), queda -293
- 2025: liga +332, destino +307 (22 jogos), queda -25
- 2026: liga +340, destino +201 (19 jogos), queda -139

## pareado_mundial

Outros (25 pares): queda média +21, ponderada +32, mediana +51. Chovy, média dos anos: -250.

- 2019: liga +492, destino +321 (11 jogos), queda -172
- 2020: liga +381, destino +188 (9 jogos), queda -193
- 2021: liga +515, destino +689 (10 jogos), queda +175
- 2022: liga +500, destino +157 (16 jogos), queda -344
- 2023: liga +283, destino +106 (9 jogos), queda -177
- 2024: liga +483, destino +70 (14 jogos), queda -414
- 2025: liga +332, destino +5 (13 jogos), queda -328
- 2026: liga +340, destino -207 (15 jogos), queda -547

## Quatro casos

```
{
 "chovy": {
  "regular": {
   "rota_ganha": 531,
   "vitoria_com_rota_ganha_pct": 79.1,
   "rota_ganha_derrota": 111,
   "rota_ganha_derrota_pct_do_total": 15.5,
   "rota_perdida": 186,
   "rota_perdida_vitoria": 104,
   "derrotas_rota_ganha_barao_rival_pct": 86.5,
   "derrotas_rota_ganha_dragoes": [
    1.5,
    3.2
   ]
  },
  "playoffs": {
   "rota_ganha": 100,
   "vitoria_com_rota_ganha_pct": 63.0,
   "rota_ganha_derrota": 37,
   "rota_ganha_derrota_pct_do_total": 24.7,
   "rota_perdida": 50,
   "rota_perdida_vitoria": 25,
   "derrotas_rota_ganha_barao_rival_pct": 78.4,
   "derrotas_rota_ganha_dragoes": [
    1.9,
    3.0
   ]
  },
  "mundial": {
   "rota_ganha": 54,
   "vitoria_com_rota_ganha_pct": 74.1,
   "rota_ganha_derrota": 14,
   "rota_ganha_derrota_pct_do_total": 14.4,
   "rota_perdida": 43,
   "rota_perdida_vitoria": 18,
   "derrotas_rota_ganha_barao_rival_pct": 100.0,
   "derrotas_rota_ganha_dragoes": [
    1.8,
    3.3
   ]
  }
 },
 "outros": {
  "regular": {
   "rota_ganha": 3491,
   "vitoria_com_rota_ganha_pct": 62.5,
   "rota_ganha_derrota": 1309,
   "rota_ganha_derrota_pct_do_total": 17.9,
   "rota_perdida": 3838,
   "rota_perdida_vitoria": 1317,
   "derrotas_rota_ganha_barao_rival_pct": 84.0,
   "derrotas_rota_ganha_dragoes": [
    1.6,
    3.1
   ]
  },
  "mundial": {
   "rota_ganha": 183,
   "vitoria_com_rota_ganha_pct": 74.9,
   "rota_ganha_derrota": 46,
   "rota_ganha_derrota_pct_do_total": 14.3,
   "rota_perdida": 138,
   "rota_perdida_vitoria": 68,
   "derrotas_rota_ganha_barao_rival_pct": 71.7,
   "derrotas_rota_ganha_dragoes": [
    1.6,
    3.2
   ]
  }
 }
}
```

## Elite (mid de semifinalista do Mundial do ano)

```
{
 "mundial_resto": {
  "jogos": 52,
  "gd15": 314.0,
  "gd15_mediana": 348.0,
  "csd15": 11.2,
  "xpd15": 319.0,
  "rota_ganha_pct": 61.5,
  "rota_perdida": 20,
  "vitorias_pct": 76.9,
  "cspm": 9.49,
  "mortes": 1.58,
  "kp15": 49.1
 },
 "mundial_elite": {
  "jogos": 45,
  "gd15": -63.0,
  "gd15_mediana": -31.0,
  "csd15": 4.2,
  "xpd15": 143.0,
  "rota_ganha_pct": 48.9,
  "rota_perdida": 23,
  "vitorias_pct": 40.0,
  "cspm": 8.9,
  "mortes": 2.07,
  "kp15": 46.1
 },
 "playoffs_resto": {
  "jogos": 86,
  "gd15": 169.0,
  "gd15_mediana": 260.0,
  "csd15": 10.9,
  "xpd15": 307.0,
  "rota_ganha_pct": 64.0,
  "rota_perdida": 31,
  "vitorias_pct": 66.3,
  "cspm": 9.82,
  "mortes": 1.74,
  "kp15": 43.3
 },
 "playoffs_elite": {
  "jogos": 64,
  "gd15": 273.0,
  "gd15_mediana": 274.0,
  "csd15": 8.1,
  "xpd15": 322.0,
  "rota_ganha_pct": 70.3,
  "rota_perdida": 19,
  "vitorias_pct": 48.4,
  "cspm": 9.22,
  "mortes": 2.14,
  "kp15": 50.0
 },
 "regular_resto": {
  "jogos": 601,
  "gd15": 411.0,
  "gd15_mediana": 389.0,
  "csd15": 10.8,
  "xpd15": 315.0,
  "rota_ganha_pct": 73.7,
  "rota_perdida": 158,
  "vitorias_pct": 76.0,
  "cspm": 9.82,
  "mortes": 1.49,
  "kp15": 46.6
 },
 "regular_elite": {
  "jogos": 116,
  "gd15": 304.0,
  "gd15_mediana": 282.0,
  "csd15": 10.1,
  "xpd15": 361.0,
  "rota_ganha_pct": 75.9,
  "rota_perdida": 28,
  "vitorias_pct": 57.8,
  "cspm": 9.43,
  "mortes": 2.09,
  "kp15": 47.0
 }
}
```

## Eliminações

- 2019: Invictus Gaming (Rookie), 1-3, GD@15 -141
- 2020: Dplus Kia (ShowMaker), 0-3, GD@15 -33
- 2021: T1 (Faker), 0-3, GD@15 +4
- 2022: Kiwoom DRX (Zeka), 1-3, GD@15 -388
- 2023: Bilibili Gaming (Yagao), 2-3, GD@15 +126
- 2024: T1 (Faker), 1-3, GD@15 +92
- 2025: KT Rolster (Bdd), 1-3, GD@15 -457
- 2026: Bilibili Gaming (Knight), 1-3, GD@15 -520

Sem a pior série ({'ano': 2026, 'adversario': 'Bilibili Gaming', 'placar': [1, 3], 'gd15': -520.0}): GD@15 +168
