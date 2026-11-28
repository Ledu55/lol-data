# A nota de rota do Zest

Gerado por `python -m lolflex.zest_rota` (no WSL: `wsl.sh -m lolflex.zest_rota`). A nota de rota é a do vídeo "Quem carregou?", retreinada nos jogos profissionais (`lolflex/nota_pro.py`): CS aos 10, vantagem de visão por minuto, ouro de vantagem aos 10, XP de vantagem aos 10, CS de vantagem aos 10, ouro de vantagem aos 15, XP de vantagem aos 15, CS de vantagem aos 15. Plates por jogador não existem no Oracle's Elixir. Nota do jogador = média com 10 jogos "fantasmas" na média geral (5,00).

## 1. Top 1 do CBLOL 2026: quão firme?

- 10+ jogos: Zest 1º de 15 (5,53); 2º Bwipo (Estral Esports, 5,41, 11 jogos).
- 20+ jogos: Zest 1º de 11 (5,53); 2º xyno (LOUD, 5,40, 75 jogos).
- 40+ jogos: Zest 1º de 5 (5,53); 2º xyno (LOUD, 5,40, 75 jogos).

Reamostrando os 96 jogos dele 5000 vezes (rivais fixos, 20+ jogos): 1º em 85% das vezes; intervalo de 95% da nota: 5,28 a 5,77.

| Top | Time | Jogos | Vitórias | Nota de rota |
|---|---|--:|--:|--:|
| **Zest** | LØS | 96 | 65% | 5,53 |
| xyno | LOUD | 75 | 59% | 5,40 |
| zynts | RED Canids | 57 | 53% | 5,35 |
| Boal | paiN Gaming | 28 | 39% | 5,14 |
| fNb | RED Canids | 20 | 55% | 5,04 |
| Guigo | FURIA | 85 | 66% | 4,92 |
| zekas | Vivo Keyd Stars | 25 | 44% | 4,87 |
| Wizer | Vivo Keyd Stars | 22 | 45% | 4,75 |
| Robo | paiN Gaming | 30 | 27% | 4,59 |
| curty | Fluxo W7M | 39 | 44% | 4,43 |
| Devost | Leviatan | 51 | 27% | 4,37 |

## 2. Contra todas as rotas do CBLOL

Com 40+ jogos: Zest 6º de 29. A nota de rota é calibrada por rota (cada uma tem seu modelo), então a comparação entre rotas é de quanto cada um ganha a própria rota.

| # | Jogador | Rota | Time | Jogos | Nota de rota |
|--:|---|---|---|--:|--:|
| 1 | Feisty | meio | LØS | 96 | 5,75 |
| 2 | Ackerman | suporte | LØS | 96 | 5,68 |
| 3 | Tatu | caçador | FURIA | 79 | 5,63 |
| 4 | STEPZ | caçador | RED Canids | 57 | 5,61 |
| 5 | Morttheus | atirador | RED Canids | 55 | 5,54 |
| 6 | **Zest** | top | LØS | 96 | 5,53 |
| 7 | uZent | suporte | LOUD | 44 | 5,41 |
| 8 | Ayu | atirador | FURIA | 85 | 5,40 |

## 3. Do que a nota dele é feita

Média por jogo no CBLOL 2026, contra a média dos outros tops do CBLOL (desvios entre os tops com 20+ jogos):

| Métrica | Zest | Outros tops | Posto entre os tops |
|---|--:|--:|--:|
| CS aos 10 | 91,56 | 87,03 | 2º de 11 |
| vantagem de visão por minuto | 0,05 | 0,00 | 4º de 11 |
| ouro de vantagem aos 10 | 244,48 | -86,75 | 1º de 11 |
| XP de vantagem aos 10 | 159,46 | -51,78 | 1º de 11 |
| CS de vantagem aos 10 | 8,59 | -2,62 | 1º de 11 |
| ouro de vantagem aos 15 | 565,75 | -158,75 | 1º de 11 |
| XP de vantagem aos 15 | 429,86 | -127,86 | 1º de 11 |
| CS de vantagem aos 15 | 14,59 | -4,27 | 1º de 11 |

## 4. Contra cada top (4+ jogos, todas as competições de 2026)

| Rival | Time | Jogos | Vitórias da LØS | Nota de rota do Zest | Ouro aos 15 | Jogos na frente aos 15 |
|---|---|--:|--:|--:|--:|--:|
| Guigo | FURIA | 23 | 13 | 5,55 | +552 | 74% |
| xyno | LOUD | 21 | 10 | 5,28 | +400 | 71% |
| curty | Fluxo W7M | 14 | 8 | 6,35 | +1035 | 93% |
| zynts | RED Canids | 10 | 8 | 5,15 | +593 | 60% |
| zekas | Vivo Keyd Stars | 9 | 6 | 5,59 | +479 | 78% |
| Yupps | KaBuM! Ilha das Lendas | 7 | 6 | 5,83 | +653 | 86% |
| Devost | Leviatan | 5 | 5 | 5,75 | +937 | 100% |
| Wizer | Vivo Keyd Stars | 5 | 3 | 6,23 | +942 | 80% |
| Dhokla | LYON | 5 | 3 | 5,51 | +269 | 80% |
| Boal | paiN Gaming | 4 | 4 | 5,42 | +428 | 75% |
| Robo | paiN Gaming | 4 | 2 | 4,45 | -232 | 25% |

## 5. Ao longo do ano

| Etapa | Jogos | Vitórias | Nota de rota | Ouro aos 15 | Posto entre os tops da etapa |
|---|--:|--:|--:|--:|--:|
| CBLOL Cup | 14 | 8 | 5,13 | +455 | 3º de 8 |
| CBLOL Split 1 | 43 | 24 | 5,49 | +618 | 2º de 8 |
| EWC | 19 | 12 | 5,22 | +368 | 10º de 39 |
| CBLOL Split 2 | 29 | 21 | 5,47 | +529 | 1º de 8 |
| CBLOL etapa sem nome (set.–out.) | 10 | 9 | 5,44 | +601 | 1º de 4 |
| Mundial | 10 | 5 | 5,01 | +201 | 9º de 14 |

## 6. Na história do CBLOL

Nota de rota treinada ano a ano em todos os jogos profissionais daquele ano (a régua acompanha o jogo de cada época). Tops da liga brasileira com 20+ jogos no ano: Zest 2026 é o **7º de 98**.

![nota de rota na história](zest/6_nota_rota_historia.png)

| # | Top | Ano | Time | Jogos | Vitórias | Nota de rota |
|--:|---|--:|---|--:|--:|--:|
| 1 | fNb | 2020 | Prodigy Esports | 47 | 51% | 5,91 |
| 2 | Wizer | 2019 | KaBuM! Esports | 25 | 68% | 5,90 |
| 3 | Robo | 2022 | LOUD | 51 | 65% | 5,73 |
| 4 | Parang | 2022 | KaBuM! Esports | 53 | 60% | 5,62 |
| 5 | Yang | 2017 | Vivo Keyd | 38 | 55% | 5,60 |
| 6 | SkyBart | 2016 | Operation Kino e-Sports | 39 | 46% | 5,54 |
| 7 | **Zest** | 2026 | LØS | 96 | 65% | 5,53 |
| 8 | Parang | 2021 | Flamengo MDL | 44 | 61% | 5,52 |
| 9 | fNb | 2024 | RED Canids | 64 | 61% | 5,52 |
| 10 | Yang | 2019 | Vivo Keyd | 37 | 43% | 5,51 |

Com 40+ jogos: Zest 4º de 53; 1º é fNb 2020.

Com 60+ jogos: Zest 1º de 11.