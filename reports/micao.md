# Estudo 2: a carreira do micaO em números

Gerado por `python -m lolflex micao`. Cada tabela diz a fonte e o recorte; amostras de playoffs são pequenas (6 a 13 jogos), por isso os testes da seção 2 comparam com o acaso em vez de confiar nas médias.

## Fontes e cobertura

- **Leaguepedia:** 427 partidas (2014 a 2024), 110 de playoffs. Dano em 154 delas (só a partir de 2020); ouro em 375.
- **Oracle's Elixir:** 367 partidas dele (87 de playoffs), com dano e diferenças aos 10/15 min, e todos os atiradores das mesmas ligas para comparar. Não tem playoffs do CBLOL de 2016 a 2019 nem nada antes de 2016.
- **gol.gg:** 314 partidas (CBLOL a partir de 2017 e Academy), 314 com dano, 729 mortes dele com o minuto exato.

**Escopo:** só CBLOL e CBLOL Academy, as ligas oficiais brasileiras em que ele jogou. Ficam de fora os torneios internacionais, o Circuito Desafiante (2025–2026) e o IDL Kings Lendas.

## 1. O estilo ao longo do tempo

Leaguepedia, CBLOL e CBLOL Academy, temporada regular e playoffs.

| Era | Jogos | Vitórias | KDA | Mortes/jogo | Part. abates | Fatia ouro | Fatia mortes | Ouro vs atirador rival/min |
|---|---|---|---|---|---|---|---|---|
| 1. INTZ campeã (2014–2017) | 140 | 71% | 5,2 | 2,05 | 69% | 23% | 18% | +50 |
| 2. Vivo Keyd (2018–2019) | 73 | 52% | 5,0 | 2,04 | 71% | 23% | 18% | +12 |
| 3. Volta à INTZ (2019–2022) | 143 | 41% | 3,6 | 2,33 | 65% | 23% | 17% | -17 |
| 4. Queda (2023–2024) | 71 | 42% | 2,9 | 2,83 | 64% | 23% | 19% | -30 |

### Comparado com os atiradores da mesma liga e split

Percentil entre os atiradores com 6+ jogos no split (Oracle's Elixir, temporada regular). 100% = o melhor da liga; em mortes, 100% = o que menos morre. O Academy compara com os atiradores do Academy.

| Split (temporada regular) | Fatia do dano | Dano/min | Dano por ouro (fatia dano ÷ fatia ouro) | Ouro vs rival aos 15 | CS vs rival aos 15 | Mortes/min |
|---|---|---|---|---|---|---|
| CBLOL 2016 Split 1 | 14% | 0% | 0% | 100% | 100% | 71% |
| CBLOL 2016 Split 2 | 86% | 86% | 100% | 100% | 100% | 57% |
| CBLOL 2017 Split 1 | 0% | 0% | 0% | 86% | 86% | 43% |
| CBLOL 2017 Split 2 | 71% | 100% | 71% | 86% | 71% | 29% |
| CBLOL 2018 Split 1 | 25% | 25% | 25% | 38% | 62% | 25% |
| CBLOL 2018 Split 2 | 50% | 50% | 38% | 75% | 100% | 62% |
| CBLOL 2019 Split 1 | 12% | 62% | 62% | 12% | 25% | 25% |
| CBLOL 2019 Split 2 | 100% | 88% | 100% | 38% | 38% | 100% |
| CBLOL 2020 Split 1 | 12% | 38% | 75% | 25% | 12% | 38% |
| CBLOL 2020 Split 2 | 30% | 10% | 20% | 50% | 50% | 60% |
| CBLOL 2021 Split 1 | 78% | 22% | 33% | 22% | 33% | 33% |
| CBLOL 2021 Split 2 | 56% | 0% | 33% | 33% | 22% | 44% |
| CBLOL 2022 Split 1 | 73% | 9% | 82% | 55% | 73% | 9% |
| CBLOL 2022 Split 2 | 56% | 44% | 44% | 22% | 44% | 33% |
| CBLOL 2023 Split 1 | 100% | 45% | 100% | 100% | 82% | 9% |
| CBLOLA 2023 Split 1 | 55% | 64% | 64% | 73% | 64% | 45% |
| CBLOL 2024 Split 1 | 22% | 22% | 78% | 0% | 0% | 11% |
| CBLOL 2024 Split 2 | 0% | 0% | 10% | 10% | 10% | 10% |

Médias dele por era (Oracle's Elixir, 2016 em diante, temporada regular e os playoffs que a fonte tem):

| Era | Jogos (OE) | Fatia dano | Dano/min | Fatia ouro | Ouro vs rival aos 15 | CS vs rival aos 15 |
|---|---|---|---|---|---|---|
| 1. INTZ campeã (2014–2017) | 80 | 28% | 518 | 25% | +466 | +10,2 |
| 2. Vivo Keyd (2018–2019) | 73 | 29% | 574 | 25% | +31 | -0,0 |
| 3. Volta à INTZ (2019–2022) | 143 | 27% | 491 | 25% | -143 | -3,1 |
| 4. Queda (2023–2024) | 71 | 26% | 549 | 25% | -197 | -4,8 |

### Campeões por era

Os cinco mais jogados em cada era. Entre parênteses, a fatia daquele campeão entre todas as escolhas de atirador do CBLOL no mesmo ano (Oracle's Elixir, 2016+): alta = campeão do meta; baixa = escolha própria.

- **1. INTZ campeã (2014–2017)** (19 campeões): Lucian 18 jogos (50% vit., meta 25%); Ashe 17 jogos (71% vit., meta 10%); Kalista 16 jogos (81% vit., meta 9%); Sivir 14 jogos (93% vit., meta 12%); Ezreal 11 jogos (55% vit., meta 12%)
- **2. Vivo Keyd (2018–2019)** (16 campeões): Ezreal 20 jogos (60% vit., meta 17%); Ashe 10 jogos (40% vit., meta 5%); Varus 9 jogos (33% vit., meta 8%); Kai'Sa 6 jogos (33% vit., meta 7%); Caitlyn 5 jogos (40% vit., meta 6%)
- **3. Volta à INTZ (2019–2022)** (21 campeões): Ezreal 21 jogos (48% vit., meta 12%); Aphelios 20 jogos (35% vit., meta 18%); Xayah 15 jogos (40% vit., meta 7%); Miss Fortune 11 jogos (45% vit., meta 6%); Kai'Sa 10 jogos (40% vit., meta 12%)
- **4. Queda (2023–2024)** (16 campeões): Zeri 12 jogos (33% vit., meta 11%); Xayah 9 jogos (56% vit., meta 11%); Varus 8 jogos (38% vit., meta 10%); Lucian 7 jogos (71% vit., meta 9%); Senna 5 jogos (60% vit., meta 4%)

## 2. Os playoffs e os quatro títulos

Cada célula: temporada regular → playoffs do mesmo split (Leaguepedia). Os títulos vêm da lista da Mais Esports; a coluna "Venceu a última série" confere pelo próprio dado.

| Split | Título | Venceu a última série | Chegou à final | Jogos (reg/po) | Mortes/jogo | KDA | Part. abates | Fatia ouro | Ouro vs rival/min | Última série |
|---|---|---|---|---|---|---|---|---|---|---|
| 2015/Split 1 | **sim** | sim | sim | 15/6 | 2,00 → 2,00 | 6,5 → 7,7 | 59% → 75% | – → – | – → – | Keyd Stars (3–0) |
| 2015/Split 2 | não | não | sim | 14/7 | 2,29 → 1,57 | 5,1 → 5,5 | 66% → 62% | – → – | – → – | paiN Gaming (0–3) |
| 2016/Split 1 | **sim** | sim | sim | 14/7 | 1,93 → 1,57 | 5,0 → 6,7 | 65% → 73% | 23% → 23% | +56 → +35 | Keyd Stars (3–0) |
| 2016/Split 2 | **sim** | sim | sim | 14/9 | 1,86 → 1,44 | 5,9 → 6,2 | 73% → 83% | 22% → 23% | +39 → +72 | CNB e-Sports Club (3–1) |
| 2017/Split 1 | não | não | não | 14/4 | 1,57 → 2,00 | 5,3 → 4,0 | 65% → 70% | 23% → 24% | +79 → -27 | Keyd Stars (1–3) |
| 2017/Split 2 | não | não | não | 14/4 | 2,00 → 3,50 | 5,0 → 2,6 | 69% → 71% | 23% → 22% | +55 → -50 | paiN Gaming (1–3) |
| 2018/Split 1 | não | não | sim | 15/13 | 2,47 → 2,00 | 3,6 → 5,2 | 76% → 84% | 23% → 23% | -6 → +26 | KaBuM! Esports (2–3) |
| 2018/Split 2 | não | não | não | 16/8 | 1,88 → 2,00 | 5,1 → 7,1 | 63% → 74% | 23% → 22% | +31 → +70 | CNB e-Sports Club (2–3) |
| 2019/Split 2 | não | não | sim | 14/9 | 1,57 → 1,56 | 5,5 → 5,2 | 63% → 43% | 24% → 22% | +11 → -7 | Flamengo Esports (2–3) |
| 2020/Split 2 | **sim** | sim | sim | 20/9 | 2,65 → 1,78 | 3,1 → 6,6 | 57% → 70% | 23% → 23% | -3 → -9 | paiN Gaming (3–1) |

### O crescimento é maior que o acaso?

Diferença playoffs − temporada regular dentro de cada split (mesmo time e meta), ponderada pelos jogos de playoffs. O p vem de 20.000 permutações dos rótulos dentro do split: p pequeno (< 0,05) quer dizer que embaralhar os jogos raramente produz uma diferença desse tamanho.

| Recorte | Medida | Playoffs − regular | p |
|---|---|---|---|
| todos | Mortes por jogo | -0,22 | 0,336 |
| todos | Participação em abates | +5,2 p.p. | 0,060 |
| todos | Fatia das mortes do time | +0,0 p.p. | 0,996 |
| todos | Fatia do ouro | -0,0 p.p. | 0,950 |
| todos | Ouro vs atirador rival por minuto | -3,03 | 0,831 |
| todos | Mortes a mais que o atirador rival | -0,41 | 0,260 |
| só os 4 títulos | Mortes por jogo | -0,45 | 0,233 |
| só os 4 títulos | Participação em abates | +11,8 p.p. | 0,003 |
| só os 4 títulos | Fatia das mortes do time | -3,0 p.p. | 0,351 |
| só os 4 títulos | Fatia do ouro | +0,4 p.p. | 0,406 |
| só os 4 títulos | Ouro vs atirador rival por minuto | +3,94 | 0,838 |
| só os 4 títulos | Mortes a mais que o atirador rival | -0,70 | 0,192 |
| playoffs sem título | Mortes por jogo | -0,06 | 0,841 |
| playoffs sem título | Participação em abates | +0,6 p.p. | 0,870 |
| playoffs sem título | Fatia das mortes do time | +2,1 p.p. | 0,494 |
| playoffs sem título | Fatia do ouro | -0,3 p.p. | 0,461 |
| playoffs sem título | Ouro vs atirador rival por minuto | -7,61 | 0,700 |
| playoffs sem título | Mortes a mais que o atirador rival | -0,21 | 0,668 |

### Controlando pelo resultado

Mesma conta separando vitórias de derrotas, para o efeito não ser só "nos playoffs o time ganhou mais".

| Jogos | Medida | Playoffs − regular | p |
|---|---|---|---|
| vitórias | Mortes por jogo | -0,21 | 0,356 |
| vitórias | Participação em abates | +8,7 p.p. | 0,004 |
| vitórias | Ouro vs atirador rival por minuto | -0,37 | 0,975 |
| derrotas | Mortes por jogo | -0,22 | 0,591 |
| derrotas | Participação em abates | +0,8 p.p. | 0,893 |
| derrotas | Ouro vs atirador rival por minuto | +2,48 | 0,876 |

### Dano nos playoffs (gol.gg, 2017 em diante)

O Leaguepedia não tem dano antes de 2020 e o Oracle's Elixir não tem esses playoffs. Nos de 2015 e 2016 o dano não existe em nenhuma das três fontes.

| Split (gol.gg) | Jogos (reg/po) | Fatia dano | Fatia dano do rival | Dano/min |
|---|---|---|---|---|
| CBLOL Split 2 2020 | 20/9 | 24% → 32% | 28% → 28% | 449 → 673 |
| CBLOL Summer 2017 | 14/4 | 24% → 29% | 25% → 26% | 408 → 462 |
| CBLOL Summer 2018 | 15/13 | 29% → 33% | 34% → 31% | 589 → 630 |
| CBLOL Winter 2017 | 13/4 | 27% → 28% | 27% → 38% | 512 → 624 |
| CBLOL Winter 2018 | 13/7 | 27% → 31% | 29% → 26% | 490 → 662 |
| CBLOL Winter 2019 | 14/9 | 31% → 27% | 27% → 26% | 536 → 425 |

Fatia do dano, playoffs − regular dentro do split: +2,8 p.p. (p = 0,057).

## 3. A queda

Todos os splits dele no Oracle's Elixir, em ordem. A diferença aos 15 minutos contra o atirador rival é o sinal mais individual: depende pouco do time. Os percentis contra a própria liga estão na seção 1.

| Split | Jogos | Vitórias | Fatia dano | Ouro vs rival aos 15 | CS vs rival aos 15 | Mortes/jogo |
|---|---|---|---|---|---|---|
| CBLOL 2016 Split 1 | 14 | 71% | 27% | +637 | +10,6 | 1,9 |
| CBLOL 2016 Split 2 | 14 | 71% | 29% | +487 | +11,7 | 1,9 |
| CBLOL 2017 Split 1 | 14 | 79% | 24% | +465 | +10,1 | 1,6 |
| CBLOL 2017 Split 2 | 14 | 79% | 28% | +521 | +10,9 | 2,0 |
| CBLOL 2018 Split 1 | 15 | 53% | 29% | -68 | +0,4 | 2,5 |
| CBLOL 2018 Split 2 | 16 | 50% | 27% | +121 | +12,0 | 1,9 |
| CBLOL 2019 Split 1 | 17 | 47% | 29% | -135 | -3,0 | 1,9 |
| CBLOL 2019 Split 2 | 14 | 57% | 31% | -175 | -3,3 | 1,6 |
| CBLOL 2020 Split 1 | 16 | 44% | 26% | +19 | -10,9 | 2,6 |
| CBLOL 2020 Split 2 | 34 | 62% | 27% | -241 | -4,4 | 2,2 |
| CBLOL 2021 Split 1 | 18 | 33% | 24% | -241 | -1,7 | 2,8 |
| CBLOL 2021 Split 2 | 16 | 31% | 27% | -246 | -4,9 | 2,4 |
| CBLOL 2022 Split 1 | 18 | 17% | 28% | -19 | +3,4 | 2,7 |
| CBLOL 2022 Split 2 | 18 | 22% | 28% | -156 | -1,2 | 2,6 |
| CBLOL 2023 Split 1 | 6 | 17% | 30% | +286 | +4,8 | 3,7 |
| CBLOLA 2023 Split 1 | 31 | 61% | 27% | +239 | +3,5 | 2,3 |
| CBLOL 2024 Split 1 | 18 | 50% | 25% | -946 | -17,0 | 3,1 |
| CBLOL 2024 Split 2 | 6 | 0% | 19% | -463 | -11,7 | 3,5 |
| CBLOLA 2024 Split 2 | 10 | 10% | 23% | -332 | -9,9 | 3,0 |

## 4. "Sempre morre aos 20 minutos"

### Mortes por jogo em janelas de 5 minutos (Oracle's Elixir)

CBLOL, jogos com 25 minutos ou mais (para todos terem passado pelos 20), separados por era e resultado. Comparação: todos os outros atiradores do CBLOL nas mesmas eras.

| Era | Resultado | Quem | Jogos | 0–10 | 10–15 | 15–20 | 20–25 |
|---|---|---|---|---|---|---|---|
| 1. INTZ campeã (2014–2017) | derrota | micaO | 24 | 0,08 | 0,21 | 0,21 | 0,33 |
| 1. INTZ campeã (2014–2017) | derrota | outros atiradores | 280 | 0,16 | 0,26 | 0,29 | 0,35 |
| 1. INTZ campeã (2014–2017) | vitória | micaO | 51 | 0,20 | 0,12 | 0,24 | 0,35 |
| 1. INTZ campeã (2014–2017) | vitória | outros atiradores | 253 | 0,15 | 0,14 | 0,19 | 0,17 |
| 2. Vivo Keyd (2018–2019) | derrota | micaO | 33 | 0,42 | 0,33 | 0,21 | 0,50 |
| 2. Vivo Keyd (2018–2019) | derrota | outros atiradores | 245 | 0,26 | 0,29 | 0,38 | 0,45 |
| 2. Vivo Keyd (2018–2019) | vitória | micaO | 38 | 0,26 | 0,21 | 0,18 | 0,24 |
| 2. Vivo Keyd (2018–2019) | vitória | outros atiradores | 240 | 0,17 | 0,19 | 0,20 | 0,26 |
| 3. Volta à INTZ (2019–2022) | derrota | micaO | 80 | 0,26 | 0,19 | 0,40 | 0,68 |
| 3. Volta à INTZ (2019–2022) | derrota | outros atiradores | 643 | 0,30 | 0,38 | 0,42 | 0,68 |
| 3. Volta à INTZ (2019–2022) | vitória | micaO | 57 | 0,14 | 0,30 | 0,26 | 0,16 |
| 3. Volta à INTZ (2019–2022) | vitória | outros atiradores | 666 | 0,23 | 0,26 | 0,29 | 0,30 |
| 4. Queda (2023–2024) | derrota | micaO | 20 | 0,25 | 0,15 | 0,20 | 0,40 |
| 4. Queda (2023–2024) | derrota | outros atiradores | 751 | 0,39 | 0,31 | 0,33 | 0,48 |
| 4. Queda (2023–2024) | vitória | micaO | 10 | 0,00 | 0,00 | 0,10 | 0,00 |
| 4. Queda (2023–2024) | vitória | outros atiradores | 761 | 0,28 | 0,22 | 0,21 | 0,25 |

Das mortes dele até os 25 minutos, 24% acontecem entre 15 e 20; nos outros atiradores, 24%.

### Minuto a minuto (gol.gg, 2017 a 2024; o CBLOL a partir de 2017)

Mortes por jogo em cada faixa de 5 minutos, em 302 partidas de 25 minutos ou mais. A comparação é o atirador adversário nas mesmas partidas, que joga o mesmo ritmo de jogo.

| Quem | 0–5 | 5–10 | 10–15 | 15–20 | 20–25 | 25–30 | 30–35 | 35–40 | 40–45 |
|---|---|---|---|---|---|---|---|---|---|
| micaO | 0,09 | 0,20 | 0,24 | 0,31 | 0,44 | 0,48 | 0,35 | 0,13 | 0,06 |
| atirador rival, mesmos jogos | 0,08 | 0,18 | 0,31 | 0,34 | 0,40 | 0,47 | 0,29 | 0,12 | 0,05 |

Teste pareado: em cada partida, mortes dele menos mortes do atirador rival na janela; o p vem de 20.000 trocas aleatórias de sinal (se não houvesse diferença, trocar quem é quem não mudaria nada).

| Janela | micaO | Atirador rival | Diferença por jogo | p |
|---|---|---|---|---|
| 15–20 min | 0,31 | 0,34 | -0,03 | 0,623 |
| 20–25 min | 0,44 | 0,40 | +0,04 | 0,486 |
| 17–24 min | 0,54 | 0,54 | +0,01 | 0,958 |
| 25–30 min | 0,48 | 0,47 | +0,02 | 0,814 |
| 30–35 min | 0,35 | 0,29 | +0,06 | 0,184 |

### Por fase da carreira

A média da carreira pode esconder uma fase. Mesmo teste pareado, separado por era (partidas de 25 minutos ou mais).

| Era | Jogos | Janela | micaO | Atirador rival | Diferença | p |
|---|---|---|---|---|---|---|
| 1. INTZ campeã (2014–2017) | 32 | 15–20 min | 0,19 | 0,31 | -0,12 | 0,458 |
| 1. INTZ campeã (2014–2017) | 32 | 20–25 min | 0,41 | 0,25 | +0,16 | 0,338 |
| 1. INTZ campeã (2014–2017) | 32 | jogo todo | 2,09 | 2,22 | -0,12 | 0,785 |
| 2. Vivo Keyd (2018–2019) | 65 | 15–20 min | 0,20 | 0,48 | -0,28 | 0,008 |
| 2. Vivo Keyd (2018–2019) | 65 | 20–25 min | 0,34 | 0,54 | -0,20 | 0,098 |
| 2. Vivo Keyd (2018–2019) | 65 | jogo todo | 1,92 | 2,75 | -0,83 | 0,021 |
| 3. Volta à INTZ (2019–2022) | 137 | 15–20 min | 0,34 | 0,34 | +0,01 | 1,000 |
| 3. Volta à INTZ (2019–2022) | 137 | 20–25 min | 0,46 | 0,39 | +0,07 | 0,425 |
| 3. Volta à INTZ (2019–2022) | 137 | jogo todo | 2,28 | 2,17 | +0,11 | 0,636 |
| 4. Queda (2023–2024) | 68 | 15–20 min | 0,41 | 0,22 | +0,19 | 0,053 |
| 4. Queda (2023–2024) | 68 | 20–25 min | 0,53 | 0,38 | +0,15 | 0,236 |
| 4. Queda (2023–2024) | 68 | jogo todo | 2,93 | 1,99 | +0,94 | 0,005 |

### A morte custou caro?

Fração das mortes seguidas, em até 90 segundos, de Barão, dragão, Ancião ou inibidor do time adversário. É aqui que o mito pode ser verdadeiro de outro jeito: não morrer mais, mas morrer na hora errada.

| Momento da morte | Mortes de micaO | Mortes do rival | Custaram objetivo (micaO) | Custaram objetivo (rival) | p |
|---|---|---|---|---|---|
| antes dos 17 | 206 | 223 | 12% | 15% | 0,325 |
| 17–24 min | 176 | 175 | 40% | 41% | 0,905 |
| depois dos 24 | 347 | 314 | 53% | 46% | 0,050 |

## 5. Cortes para o vídeo

105 candidatos em 6 categorias, em `data/micao_cortes.md` (copiado para `producoes/micao/pesquisa/cortes.md` no repositório de conteúdo).
