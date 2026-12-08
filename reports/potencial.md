# A geração recente tem potencial para times melhores?

Gerado por `python -m lolflex.potencial`. Ver o docstring do módulo para as réguas.

## 1. Comparados à mesma idade

Temporadas de CBLOL (e LTA Sul 2025) com 25+ jogos, 2016-2026, com data de nascimento: 403 de 416. Nota = média dos percentis na rota e no ano (métricas de geracao.NOTA_POR_ROTA). Idade = a que o jogador completa no ano.

**A curva da idade** (todas as temporadas):

|   idade |   temporadas |   nota_média |   p90 |
|--------:|-------------:|-------------:|------:|
|      18 |           10 |           54 |    71 |
|      19 |           27 |           58 |    83 |
|      20 |           41 |           60 |    84 |
|      21 |           48 |           62 |    81 |
|      22 |           58 |           55 |    82 |
|      23 |           63 |           53 |    75 |
|      24 |           55 |           56 |    81 |
|      25 |           41 |           57 |    79 |
|      26 |           29 |           61 |    84 |
|      27 |           31 |           56 |    78 |

**Os casos escolhidos:**

| jogador   |   ano |   idade | time       |   jogos |   nota | posição na rota   |   percentil entre mesma idade |   temporadas com essa idade |   percentil entre até essa idade |
|:----------|------:|--------:|:-----------|--------:|-------:|:------------------|------------------------------:|----------------------------:|---------------------------------:|
| duduhh    |  2026 |      18 | LØS        |      86 |     70 | 3º de 9           |                            80 |                          10 |                               80 |
| zynts     |  2026 |      20 | RED Canids |      57 |     60 | 4º de 9           |                            56 |                          41 |                               56 |
| xyno      |  2026 |      19 | LOUD       |      75 |     77 | 2º de 9           |                            78 |                          27 |                               84 |
| fuuu      |  2024 |      21 | Fluxo      |      45 |     56 | 6º de 9           |                            31 |                          48 |                               38 |
| fuuu      |  2025 |      22 | Fluxo W7M  |      30 |     40 | 6º de 7           |                            24 |                          58 |                               18 |
| fuuu      |  2026 |      23 | RED Canids |      31 |     46 | 7º de 9           |                            33 |                          63 |                               27 |

Sem temporada de 25+ jogos na primeira divisão: namiru, qats, sarolu.

**As 15 melhores temporadas de jogadores com até 20 anos:**

| chave                      |   year |   idade | position   | time              |   jogos |   nota | posição   |
|:---------------------------|-------:|--------:|:-----------|:------------------|--------:|-------:|:----------|
| micao                      |   2016 |      20 | bot        | INTZ              |      44 |     94 | 1º de 6   |
| 4lan                       |   2017 |      19 | jng        | Team oNe eSports  |      37 |     91 | 1º de 5   |
| sky (kim ha-neul)          |   2018 |      20 | mid        | RED Canids        |      37 |     91 | 1º de 6   |
| kami (gabriel bohm santos) |   2016 |      20 | mid        | paiN Gaming       |      41 |     90 | 1º de 7   |
| ayu (andrey saraiva)       |   2024 |      19 | bot        | FURIA             |      53 |     90 | 1º de 9   |
| ninjakiwi                  |   2022 |      19 | bot        | Rensga eSports    |      25 |     86 | 1º de 11  |
| fnb                        |   2020 |      20 | top        | Prodigy Esports   |      47 |     84 | 2º de 7   |
| stepz (eloy rodriguez)     |   2026 |      20 | jng        | RED Canids        |      57 |     84 | 1º de 10  |
| mylon                      |   2016 |      20 | top        | paiN Gaming       |      37 |     83 | 1º de 7   |
| tinowns                    |   2016 |      19 | mid        | CNB e-Sports Club |      41 |     81 | 2º de 7   |
| tatu (pedro seixas)        |   2026 |      20 | jng        | FURIA             |      79 |     80 | 2º de 10  |
| kaze (lucas fe)            |   2025 |      19 | mid        | RED Canids        |      27 |     79 | 2º de 7   |
| cariok                     |   2020 |      20 | jng        | paiN Gaming       |      30 |     78 | 1º de 9   |
| xyno                       |   2026 |      19 | top        | LOUD              |      75 |     77 | 2º de 9   |
| brance                     |   2023 |      19 | bot        | Fluxo             |      44 |     76 | 2º de 8   |

## 2. Os parecidos do passado

Mesma rota, idade ±1 e nota ±8 na última temporada do caso, em temporadas até 2023 (para haver carreira depois). *pico* = melhor nota na carreira; *melhor_rank* = melhor posição na rota num ano.

**duduhh** (2026, 18 anos, bot, nota 70): 1 parecidos; pico mediano 95, 1 chegaram a 1º da rota num ano, 1 fizeram 4+ temporadas.

| chave   |   year |   idade | time   |   nota |   pico |   melhor_rank |   temporadas |   ultimo |
|:--------|-------:|--------:|:-------|-------:|-------:|--------------:|-------------:|---------:|
| brance  |   2023 |      19 | Fluxo  |     76 |     95 |             1 |            4 |     2025 |

**zynts** (2026, 20 anos, top, nota 60): 2 parecidos; pico mediano 79, 2 chegaram a 1º da rota num ano, 2 fizeram 4+ temporadas.

| chave   |   year |   idade | time       |   nota |   pico |   melhor_rank |   temporadas |   ultimo |
|:--------|-------:|--------:|:-----------|-------:|-------:|--------------:|-------------:|---------:|
| robo    |   2017 |      19 | RED Canids |     61 |     81 |             1 |           11 |     2026 |
| guigo   |   2022 |      20 | RED Canids |     54 |     78 |             1 |            6 |     2026 |

**xyno** (2026, 19 anos, top, nota 77): 5 parecidos; pico mediano 83, 3 chegaram a 1º da rota num ano, 3 fizeram 4+ temporadas.

| chave              |   year |   idade | time                    |   nota |   pico |   melhor_rank |   temporadas |   ultimo |
|:-------------------|-------:|--------:|:------------------------|-------:|-------:|--------------:|-------------:|---------:|
| fnb                |   2020 |      20 | Prodigy Esports         |     84 |     84 |             2 |            6 |     2025 |
| yang (felipe zhao) |   2016 |      20 | INTZ                    |     76 |     83 |             1 |            5 |     2020 |
| mylon              |   2016 |      20 | paiN Gaming             |     83 |     83 |             1 |            2 |     2017 |
| guigo              |   2021 |      19 | RED Canids              |     73 |     78 |             1 |            6 |     2026 |
| skybart            |   2016 |      18 | Operation Kino e-Sports |     75 |     75 |             3 |            2 |     2018 |

**fuuu** (2026, 23 anos, mid, nota 46): 5 parecidos; pico mediano 68, 3 chegaram a 1º da rota num ano, 3 fizeram 4+ temporadas.

| chave                       |   year |   idade | time       |   nota |   pico |   melhor_rank |   temporadas |   ultimo |
|:----------------------------|-------:|--------:|:-----------|-------:|-------:|--------------:|-------------:|---------:|
| envy (bruno farias)         |   2020 |      22 | INTZ       |     44 |     88 |             1 |            9 |     2026 |
| tockers                     |   2018 |      22 | Vivo Keyd  |     48 |     80 |             1 |            4 |     2019 |
| anyyy                       |   2022 |      22 | Miners     |     51 |     68 |             1 |            4 |     2022 |
| takeshi                     |   2016 |      23 | Vivo Keyd  |     52 |     52 |             4 |            2 |     2017 |
| avenger (adriano perassoli) |   2023 |      22 | RED Canids |     50 |     50 |             6 |            2 |     2023 |


## 3. A régua absoluta: torneios internacionais

Jogadores de times da primeira divisão brasileira no Mundial (com Play-in), MSI, First Stand e EWC, só contra times de outras regiões. Diferenças aos 15 minutos contra o rival direto; *result* = taxa de vitória.

**Por ano:**

|   year |   jogos |   golddiffat15 |   csdiffat15 |   xpdiffat15 |   result |
|-------:|--------:|---------------:|-------------:|-------------:|---------:|
|   2016 |       6 |        -332.33 |        -1.63 |      -154.6  |     0.17 |
|   2017 |      15 |        -185.95 |        -5.84 |      -266.31 |     0.47 |
|   2018 |      11 |          -8.62 |        -0.84 |       -37.95 |     0.45 |
|   2019 |      11 |         -95.51 |        -1.93 |       -12.11 |     0.18 |
|   2020 |       5 |        -388.84 |        -4.68 |      -294.4  |     0.2  |
|   2021 |      15 |        -330.49 |        -4.27 |       -50.72 |     0.33 |
|   2022 |      17 |         -59.6  |        -2.06 |      -118.88 |     0.35 |
|   2023 |      12 |        -290.12 |        -4.12 |      -179.12 |     0.33 |
|   2024 |      17 |        -246.78 |        -4.72 |      -153.45 |     0.35 |
|   2025 |      20 |        -112.34 |        -3.04 |       -45.4  |     0.35 |
|   2026 |      43 |        -273.95 |        -5.31 |      -276.06 |     0.3  |

**Ouro aos 15 por rota e ano:**

|   year |   top |   jng |   mid |   bot |   sup |
|-------:|------:|------:|------:|------:|------:|
|   2016 |  -116 |  -216 |  -341 |  -797 |  -192 |
|   2017 |   -78 |  -106 |  -522 |  -211 |   -13 |
|   2018 |   -22 |   192 |   155 |   -41 |  -327 |
|   2019 |  -115 |   417 |  -287 |  -435 |   -57 |
|   2020 |  -796 |  -354 |  -428 |  -384 |    19 |
|   2021 |  -220 |  -120 |  -216 |  -614 |  -483 |
|   2022 |   111 |   143 |  -328 |   -53 |  -172 |
|   2023 |  -670 |  -602 |  -206 |   165 |  -137 |
|   2024 |    72 |  -405 |  -677 |  -202 |   -22 |
|   2025 |  -239 |  -175 |   -75 |   -37 |   -35 |
|   2026 |  -115 |  -442 |  -297 |  -415 |  -101 |

**Os casos escolhidos:**

|                          |   jogos |   golddiffat15 |   csdiffat15 |   xpdiffat15 |   result |
|:-------------------------|--------:|---------------:|-------------:|-------------:|---------:|
| ('duduhh', 2026, 'EWC')  |       5 |         -18    |         2.6  |       -35.2  |     0.4  |
| ('duduhh', 2026, 'WLDs') |      10 |         -27.8  |        -7    |      -301.8  |     0.5  |
| ('xyno', 2026, 'FST')    |       8 |          40.62 |        -2.12 |         0.25 |     0.25 |

**Os 15 melhores brasileiros no ouro aos 15 (5+ jogos num ano):**

|                                        |   jogos |   ouro15 | time           |
|:---------------------------------------|--------:|---------:|:---------------|
| ('aegis (gabriel lemos)', 2022, 'jng') |       7 |      570 | RED Canids     |
| ('shini', 2019, 'jng')                 |       6 |      456 | INTZ           |
| ('dioud', 2017, 'sup')                 |       6 |      450 | RED Canids     |
| ('robo', 2021, 'top')                  |       6 |      437 | paiN Gaming    |
| ('brtt', 2017, 'bot')                  |       6 |      423 | RED Canids     |
| ('shrimp', 2019, 'jng')                |       5 |      371 | Flamengo MDL   |
| ('nappon', 2017, 'jng')                |       6 |      342 | RED Canids     |
| ('tockers', 2017, 'mid')               |       5 |      301 | RED Canids     |
| ('robo', 2017, 'top')                  |       6 |      237 | RED Canids     |
| ('robo', 2022, 'top')                  |      10 |      214 | LOUD           |
| ('ranger', 2018, 'jng')                |      11 |      192 | KaBuM! Esports |
| ('route', 2023, 'bot')                 |      12 |      165 | LOUD           |
| ('dynquedo', 2018, 'mid')              |      11 |      155 | KaBuM! Esports |
| ('cariok', 2021, 'jng')                |       6 |      154 | paiN Gaming    |
| ('tay', 2019, 'top')                   |       6 |       89 | INTZ           |

## 4. O time do futuro

Por rota, quem tem até 21 anos em 2026. **CBLOL**: temporada de 2026 com 25+ jogos; *pct idade* = percentil entre todas as temporadas de CBLOL com a mesma idade desde 2016. **Base**: Circuito Desafiante 2026 (8+ jogos), nota = percentil entre os da base no ano; quem não tem data de nascimento no Leaguepedia fica de fora.

**top**

- xyno (19, LOUD): CBLOL nota 77, 2º de 9, pct idade 78
- zynts (20, RED Canids): CBLOL nota 60, 4º de 9, pct idade 56
- devost (18, Leviatan): CBLOL nota 38, 7º de 9, pct idade 10
- curty (20, Fluxo W7M): CBLOL nota 25, 9º de 9, pct idade 2
- tiran (21, Kuma e-Sports): base nota 82, 14 jogos
- zoen (enzo ganino) (21, paiN Gaming Academy): base nota 45, 45 jogos
- hakari (21, 7REX): base nota 42, 30 jogos

**caçador**

- stepz (eloy rodriguez) (20, RED Canids): CBLOL nota 84, 1º de 10, pct idade 88
- tatu (pedro seixas) (20, FURIA): CBLOL nota 80, 2º de 10, pct idade 83
- sinatra (19, LOUD): CBLOL nota 55, 5º de 10, pct idade 33
- curse (rai yamada) (21, LØS): CBLOL nota 51, 6º de 10, pct idade 23
- booki (19, Leviatan): CBLOL nota 15, 10º de 10, pct idade 0
- sarolu (21, Vivo Keyd Stars Academy): base nota 56, 30 jogos
- stiner (21, INTZ): base nota 45, 42 jogos
- hirotto (18, 7REX): base nota 43, 16 jogos

**meio**

- kaze (lucas fe) (20, RED Canids): CBLOL nota 68, 2º de 9, pct idade 71
- namiru (19, paiN Gaming Academy): base nota 84, 57 jogos
- coxinha748 (21, Invokers): base nota 47, 28 jogos
- nukenin (20, RED Academy): base nota 16, 15 jogos

**atirador**

- duduhh (18, LØS): CBLOL nota 70, 3º de 9, pct idade 80
- ayu (andrey saraiva) (21, FURIA): CBLOL nota 54, 4º de 9, pct idade 25
- rosa (davi luiz) (21, Invokers): base nota 60, 28 jogos
- nanashi (19, RED Academy): base nota 44, 16 jogos
- schastye (20, Kuma e-Sports): base nota 31, 14 jogos

**suporte**

- uzent (21, LOUD): CBLOL nota 73, 3º de 11, pct idade 73
- manel (20, RED Canids): CBLOL nota 43, 8º de 11, pct idade 12
- murilao (21, RMD Gaming): base nota 45, 25 jogos
- houndin (21, Team Solid): base nota 35, 24 jogos
- stoneses (20, RAMPAGE): base nota 33, 8 jogos

## 5. A força da liga em cada ano

A nota é relativa ao ano: ser 2º numa liga fraca vale menos. Duas pistas da força da liga: o resultado dos times brasileiros contra outras regiões (vitórias em %, ouro aos 15 contra o rival direto) e quantos titulares (25+ jogos) eram estrangeiros, com a nota média deles. País pelo Leaguepedia.

|   year |   titulares |   estrangeiros |   coreanos |   sem_pais |   nota dos estrangeiros |   jogos_internacionais |   vitorias |   ouro15 |   ouro15 (2 anos) |
|-------:|------------:|---------------:|-----------:|-----------:|------------------------:|-----------------------:|-----------:|---------:|------------------:|
|   2016 |          30 |              1 |          0 |          0 |                      83 |                      6 |         17 |     -332 |              -332 |
|   2017 |          28 |              2 |          0 |          0 |                      56 |                     15 |         47 |     -186 |              -259 |
|   2018 |          32 |              4 |          3 |          0 |                      83 |                     11 |         45 |       -9 |               -98 |
|   2019 |          34 |              6 |          3 |          0 |                      75 |                     11 |         18 |      -96 |               -52 |
|   2020 |          37 |              7 |          4 |          0 |                      66 |                      5 |         20 |     -389 |              -242 |
|   2021 |          41 |              7 |          6 |          0 |                      58 |                     15 |         33 |     -330 |              -360 |
|   2022 |          40 |              5 |          5 |          0 |                      56 |                     17 |         35 |      -60 |              -195 |
|   2023 |          43 |             10 |          9 |          0 |                      65 |                     12 |         33 |     -290 |              -175 |
|   2024 |          46 |             11 |         10 |          0 |                      51 |                     17 |         35 |     -247 |              -268 |
|   2025 |          37 |             14 |          6 |          0 |                      54 |                     20 |         35 |     -112 |              -180 |
|   2026 |          48 |             21 |         11 |          0 |                      60 |                     43 |         30 |     -274 |              -193 |

**As 15 melhores temporadas de até 20 anos, com a força internacional do ano** (ouro aos 15, média de 2 anos):

| chave                      |   year |   idade | position   |   nota |   ouro15 (2 anos) |
|:---------------------------|-------:|--------:|:-----------|-------:|------------------:|
| micao                      |   2016 |      20 | bot        |     94 |              -332 |
| 4lan                       |   2017 |      19 | jng        |     91 |              -259 |
| sky (kim ha-neul)          |   2018 |      20 | mid        |     91 |               -98 |
| kami (gabriel bohm santos) |   2016 |      20 | mid        |     90 |              -332 |
| ayu (andrey saraiva)       |   2024 |      19 | bot        |     90 |              -268 |
| ninjakiwi                  |   2022 |      19 | bot        |     86 |              -195 |
| fnb                        |   2020 |      20 | top        |     84 |              -242 |
| stepz (eloy rodriguez)     |   2026 |      20 | jng        |     84 |              -193 |
| mylon                      |   2016 |      20 | top        |     83 |              -332 |
| tinowns                    |   2016 |      19 | mid        |     81 |              -332 |
| tatu (pedro seixas)        |   2026 |      20 | jng        |     80 |              -193 |
| kaze (lucas fe)            |   2025 |      19 | mid        |     79 |              -180 |
| cariok                     |   2020 |      20 | jng        |     78 |              -242 |
| xyno                       |   2026 |      19 | top        |     77 |              -193 |
| brance                     |   2023 |      19 | bot        |     76 |              -175 |

## 6. O time de até 21 anos de cada ano

Por ano e rota, o jogador de até 21 anos com a maior nota no CBLOL (15+ jogos, com data de nascimento). A nota é relativa ao ano: mostra o quanto o jovem se destacou entre os contemporâneos, não a força absoluta. *média*: das 5 rotas, contando 0 na rota sem jovem; *acima de 70*: rotas com nota 70+.

|   year | top                   | jng                       | mid                           | bot                     | sup                      |   rotas |   média (5 rotas, vazia = 0) |   acima de 70 |
|-------:|:----------------------|:--------------------------|:------------------------------|:------------------------|:-------------------------|--------:|-----------------------------:|--------------:|
|   2016 | mylon 83              | revolta 82                | kami (gabriel bohm santos) 90 | micao 94                | jockster 75              |       5 |                           85 |             5 |
|   2017 | yang (felipe zhao) 83 | 4lan 91                   | tockers 80                    | micao 81                | jockster 72              |       5 |                           82 |             5 |
|   2018 | skybart 52            | shini 64                  | sky (kim ha-neul) 91          | sacy 62                 | cabu 64                  |       5 |                           66 |             1 |
|   2019 | wizer 98              | -                         | anyyy 68                      | -                       | redbert 71               |       3 |                           48 |             2 |
|   2020 | fnb 84                | cariok 78                 | tutsz 68                      | absolut 57              | -                        |       4 |                           57 |             2 |
|   2021 | guigo 73              | cariok 70                 | yuri (cha hee-min) 64         | titan 79                | hawk (gabriel gomes) 58  |       5 |                           69 |             3 |
|   2022 | guigo 54              | disamis 64                | hauz 81                       | ninjakiwi 86            | scuro 29                 |       5 |                           63 |             2 |
|   2023 | guigo 62              | disamis 57                | -                             | brance 76               | frosty (jose eduardo) 56 |       4 |                           50 |             1 |
|   2024 | supercleber 69        | disamis 71                | fuuu 56                       | ayu (andrey saraiva) 90 | frosty (jose eduardo) 62 |       5 |                           70 |             2 |
|   2025 | -                     | tatu (pedro seixas) 68    | kaze (lucas fe) 79            | brance 95               | frosty (jose eduardo) 79 |       4 |                           64 |             3 |
|   2026 | xyno 77               | stepz (eloy rodriguez) 84 | kaze (lucas fe) 68            | duduhh 70               | uzent 73                 |       5 |                           74 |             4 |
