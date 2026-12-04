# A geração recente do CBLOL: quem subiu da base e quem se firmou

Gerado por `python -m lolflex geracao` (Oracle's Elixir). Base: CBLOL Academy 2021-2024 e Circuito Desafiante 2025-2026. Primeira divisão: CBLOL e, em 2025, LTA Sul/LTA (sem os torneios de promoção). Temporadas com 8+ jogos. **Nota** = média dos percentis contra a mesma rota, nível e ano, sem vitória (100 = melhor). Quem já tinha jogado a primeira divisão antes de aparecer na base fica de fora. Cada nick do OE é levado à página do jogador no Leaguepedia (junta trocas de nick e dá a idade, no meio do ano).

169 jogadores passaram pela base; 68 estrearam na primeira divisão. 124 com data de nascimento no Leaguepedia.

## 1. A nota na base prevê quem ganha chance?

Cada temporada na base (até 2025) de quem ainda não tinha estreado; *taxa* = estreou na primeira divisão no mesmo ano ou no seguinte. 226 temporadas, em terços da nota:

| nota_base   |   jogadores | taxa        |   nota_base (média) |
|:------------|------------:|:------------|--------------------:|
| baixa       |          76 | 16% (12/76) |                  29 |
| média       |          75 | 32% (24/75) |                  50 |
| alta        |          75 | 57% (43/75) |                  71 |

E pela taxa de vitórias do time na base (percentil):

| vit_base   |   jogadores | taxa        |   vit_base (média) |
|:-----------|------------:|:------------|-------------------:|
| baixa      |          80 | 22% (18/80) |                 20 |
| média      |          72 | 29% (21/72) |                 51 |
| alta       |          74 | 54% (40/74) |                 86 |

E pela idade naquela temporada (165 temporadas com data de nascimento):

| idade_base   |   temporadas | taxa        |   nota |
|:-------------|-------------:|:------------|-------:|
| até 18       |           38 | 45% (17/38) |     52 |
| 19-20        |           54 | 39% (21/54) |     47 |
| 21-22        |           46 | 39% (18/46) |     55 |
| 23+          |           27 | 19% (5/27)  |     50 |

## 2. Entre quem estreou, o que prevê quem se firma?

Estreias até 2025; *firmou* = jogou a primeira divisão também no ano seguinte. 60 estreantes, 42% (25/60) firmaram.

**Pela nota na base:**

| nota_base   |   jogadores | taxa        |   nota_base (média) |
|:------------|------------:|:------------|--------------------:|
| baixa       |          20 | 30% (6/20)  |                  43 |
| média       |          20 | 50% (10/20) |                  61 |
| alta        |          20 | 45% (9/20)  |                  78 |

**Pela nota no 1º ano na primeira divisão** (só quem teve 8+ jogos):

| nota_1o_ano   |   jogadores | taxa        |   nota_1o_ano (média) |
|:--------------|------------:|:------------|----------------------:|
| baixa         |          14 | 50% (7/14)  |                    28 |
| média         |          13 | 31% (4/13)  |                    43 |
| alta          |          13 | 85% (11/13) |                    66 |

**Pelas vitórias do time no 1º ano:**

| vit_1o_ano   |   jogadores | taxa        |   vit_1o_ano (média) |
|:-------------|------------:|:------------|---------------------:|
| baixa        |          17 | 35% (6/17)  |                   18 |
| média        |          10 | 50% (5/10)  |                   44 |
| alta         |          13 | 85% (11/13) |                   76 |

**Pelos jogos recebidos no 1º ano:**

| oportunidade   |   jogadores | taxa        |
|:---------------|------------:|:------------|
| 1-7 jogos      |          20 | 15% (3/20)  |
| 8-24           |          20 | 40% (8/20)  |
| 25+            |          20 | 70% (14/20) |

**Pela idade na estreia:**

| idade_estreia   |   jogadores | firmou     |
|:----------------|------------:|:-----------|
| até 19          |          18 | 50% (9/18) |
| 20-21           |          16 | 50% (8/16) |
| 22+             |          11 | 27% (3/11) |

**Pelo ano da estreia e as vagas no ano seguinte** (5 por time brasileiro na primeira divisão):

|   estreia |   estreantes | firmou     |   vagas_no_ano_seguinte |
|----------:|-------------:|:-----------|------------------------:|
|      2021 |           14 | 29% (4/14) |                      50 |
|      2022 |           12 | 50% (6/12) |                      50 |
|      2023 |           11 | 45% (5/11) |                      50 |
|      2024 |           13 | 8% (1/13)  |                      30 |
|      2025 |           10 | 90% (9/10) |                      40 |

Nota na base × nota no 1º ano (Spearman): 0.39.

**Regressão logística de firmar** (n=40; coeficiente por desvio-padrão):

| variável | coef. | p |
|---|--:|--:|
| nota_base | -0.55 | 0.227 |
| nota_1o_ano | +0.60 | 0.290 |
| vit_1o_ano | +0.83 | 0.154 |
| vagas_prox | +0.93 | 0.028 |

Trocando a nota da base pelos jogos recebidos (log). Jogos recebidos são em parte consequência de jogar bem, então este modelo mede associação, não o efeito de dar mais jogos:

**Regressão logística de firmar** (n=40; coeficiente por desvio-padrão):

| variável | coef. | p |
|---|--:|--:|
| nota_1o_ano | +0.30 | 0.573 |
| vit_1o_ano | +0.68 | 0.184 |
| jogos_log | +0.40 | 0.381 |
| vagas_prox | +0.89 | 0.031 |

## 3. As gerações

Estreantes pelo ano da estreia. *firmou* não vale para 2026 (falta o ano seguinte).

| geracao   |   estreantes |   nota_base |   nota_1o_ano |   jogos_1o_ano |   idade_estreia | firmou      |
|:----------|-------------:|------------:|--------------:|---------------:|----------------:|:------------|
| 2021-22   |           26 |        58.9 |          51   |              8 |              20 | 38% (10/26) |
| 2023-24   |           24 |        60.6 |          41.1 |             14 |              20 | 25% (6/24)  |
| 2025      |           10 |        63.8 |          44.4 |             35 |              21 | 90% (9/10)  |
| 2026      |            8 |        61.9 |          50.2 |             21 |              19 | 0% (0/8)    |

## 4. Os casos escolhidos

*percentil entre a base*: posição da nota na base (último ano antes de subir) entre todas as temporadas da pergunta 1.

| chave   | situacao   | rota   |   idade_estreia |   base_de |   base_ate |   nota_base |   nota_base_max |   estreia |   jogos_1o_ano |   nota_1o_ano |   vit_1o_ano |   anos_t1 |   jogos_t1 |   percentil entre a base |
|:--------|:-----------|:-------|----------------:|----------:|-----------:|------------:|----------------:|----------:|---------------:|--------------:|-------------:|----------:|-----------:|-------------------------:|
| duduhh  | ficou      | bot    |              18 |      2024 |       2025 |          61 |              61 |      2026 |             86 |            64 |           92 |         1 |         86 |                       68 |
| fuuu    | ficou      | mid    |              20 |      2022 |       2026 |          36 |              67 |      2024 |             45 |            55 |           33 |         3 |        106 |                       24 |
| namiru  | ficou      | mid    |              19 |      2024 |       2026 |          82 |              82 |      2026 |             15 |            48 |           38 |         1 |         15 |                       96 |
| qats    | saiu       | mid    |              23 |      2021 |       2026 |          71 |              71 |      2026 |              4 |           nan |          nan |         1 |          4 |                       84 |
| sarolu  | saiu       | jng    |              21 |      2024 |       2026 |          48 |              86 |      2026 |             11 |            45 |            9 |         1 |         11 |                       48 |
| xyno    | ficou      | top    |              17 |      2024 |       2025 |          73 |              87 |      2024 |              8 |            30 |            8 |         2 |         83 |                       87 |
| zynts   | ficou      | top    |              19 |      2024 |       2025 |          81 |              81 |      2026 |             57 |            60 |           67 |         1 |         57 |                       95 |

## Anexo: todos os estreantes até 2025

| chave       | rota   |   idade_estreia |   base_ate |   nota_base |   estreia |   jogos_1o_ano |   nota_1o_ano |   anos_t1 |   jogos_t1 | seguiu   |
|:------------|:-------|----------------:|-----------:|------------:|----------:|---------------:|--------------:|----------:|-----------:|:---------|
| bankai      | top    |             nan |       2022 |          81 |      2021 |              4 |           nan |         1 |          4 | False    |
| enel1       | jng    |             nan |       2024 |          61 |      2021 |              4 |           nan |         2 |         18 | False    |
| erasus      | jng    |              20 |       2021 |          53 |      2021 |              2 |           nan |         2 |         11 | True     |
| grevthar    | mid    |              21 |       2026 |          53 |      2021 |             11 |            31 |         5 |        195 | True     |
| hugato      | jng    |              17 |       2024 |          61 |      2021 |             12 |            30 |         3 |         39 | True     |
| kennedys    | top    |              20 |       2021 |          36 |      2021 |              2 |           nan |         1 |          2 | False    |
| klyon       | sup    |             nan |       2021 |          50 |      2021 |             10 |            36 |         1 |         10 | False    |
| mousty      | jng    |              21 |       2023 |          63 |      2021 |              4 |           nan |         1 |          4 | False    |
| netuno      | bot    |              18 |       2026 |          86 |      2021 |             21 |            67 |         4 |        170 | True     |
| pilot       | mid    |             nan |       2026 |          50 |      2021 |             20 |            37 |         3 |         78 | False    |
| redentor    | sup    |              24 |       2022 |          26 |      2021 |              6 |           nan |         1 |          6 | False    |
| reversed    | top    |              21 |       2024 |          48 |      2021 |              2 |           nan |         1 |          2 | False    |
| skb         | top    |             nan |       2024 |          34 |      2021 |              6 |           nan |         2 |         10 | False    |
| taara       | bot    |              20 |       2026 |          69 |      2021 |              2 |           nan |         1 |          2 | False    |
| asta        | jng    |             nan |       2021 |          72 |      2022 |             12 |            29 |         1 |         12 | False    |
| betao       | top    |              21 |       2024 |          72 |      2022 |              2 |           nan |         3 |         26 | True     |
| brance      | bot    |              18 |       2026 |          89 |      2022 |             33 |            66 |         4 |        169 | True     |
| cavalo      | sup    |              21 |       2026 |          79 |      2022 |             18 |            79 |         3 |         76 | True     |
| disamis     | jng    |              18 |       2026 |          57 |      2022 |             44 |            73 |         5 |        273 | True     |
| flare       | bot    |             nan |       2024 |          71 |      2022 |             36 |            57 |         1 |         36 | False    |
| goot        | jng    |              21 |       2024 |          75 |      2022 |             29 |            55 |         2 |         76 | True     |
| kick        | sup    |             nan |       2024 |          47 |      2022 |             16 |            35 |         1 |         16 | False    |
| mido        | sup    |              22 |       2023 |          45 |      2022 |              2 |           nan |         1 |          2 | False    |
| muja        | mid    |              19 |       2022 |          62 |      2022 |              2 |           nan |         1 |          2 | False    |
| ninjakiwi   | bot    |              19 |       2025 |          36 |      2022 |             25 |            69 |         3 |        108 | True     |
| telas       | sup    |              17 |       2026 |          56 |      2022 |              1 |           nan |         1 |          1 | False    |
| ayu         | sup    |             nan |       2023 |          75 |      2023 |             39 |            68 |         4 |        231 | True     |
| drakehero   | jng    |              19 |       2026 |          50 |      2023 |              4 |           nan |         4 |         61 | True     |
| guigs       | sup    |              23 |       2026 |          86 |      2023 |              6 |           nan |         2 |         26 | False    |
| juliera     | bot    |              22 |       2026 |          81 |      2023 |             32 |            42 |         1 |         32 | False    |
| momochi     | sup    |              18 |       2026 |          45 |      2023 |              1 |           nan |         2 |         47 | False    |
| rav3n       | bot    |              22 |       2024 |          64 |      2023 |             24 |            18 |         1 |         24 | False    |
| reaper      | bot    |             nan |       2025 |          41 |      2023 |              4 |           nan |         1 |          4 | False    |
| samkz       | jng    |              20 |       2026 |          54 |      2023 |              2 |           nan |         2 |          6 | False    |
| scamber     | sup    |              23 |       2026 |          57 |      2023 |             16 |            35 |         4 |         87 | True     |
| scary       | jng    |             nan |       2026 |          63 |      2023 |             24 |            36 |         3 |         79 | True     |
| zay         | sup    |              18 |       2026 |          69 |      2023 |             48 |            53 |         2 |         64 | True     |
| dioge       | mid    |             nan |       2026 |          80 |      2024 |             18 |            38 |         1 |         18 | False    |
| forlin      | top    |              19 |       2026 |          47 |      2024 |              1 |           nan |         1 |          1 | False    |
| fuuu        | mid    |              20 |       2026 |          36 |      2024 |             45 |            55 |         3 |        106 | True     |
| kojima      | bot    |              20 |       2026 |          61 |      2024 |             18 |            43 |         1 |         18 | False    |
| leandrinn   | bot    |              19 |       2025 |          41 |      2024 |             12 |            25 |         1 |         12 | False    |
| leleko      | mid    |              24 |       2026 |          48 |      2024 |             63 |            51 |         1 |         63 | False    |
| levizin     | jng    |              21 |       2026 |          35 |      2024 |             12 |            21 |         1 |         12 | False    |
| makes       | top    |              19 |       2026 |          64 |      2024 |             36 |            42 |         1 |         36 | False    |
| stiner      | jng    |              19 |       2026 |          57 |      2024 |              8 |            28 |         1 |          8 | False    |
| supercleber | top    |              20 |       2026 |          76 |      2024 |             44 |            62 |         1 |         44 | False    |
| toucouille  | mid    |              23 |       2024 |          77 |      2024 |              8 |            52 |         1 |          8 | False    |
| uzent       | sup    |              19 |       2026 |          74 |      2024 |              2 |           nan |         2 |         46 | False    |
| xyno        | top    |              17 |       2025 |          73 |      2024 |              8 |            30 |         2 |         83 | False    |
| curse       | jng    |             nan |       2026 |          72 |      2025 |             41 |            51 |         2 |        118 | True     |
| curty       | top    |              18 |       2024 |          49 |      2025 |             10 |            32 |         2 |         49 | True     |
| kaze        | mid    |             nan |       2025 |          60 |      2025 |             35 |            61 |         2 |        108 | True     |
| kisee       | mid    |              22 |       2026 |          72 |      2025 |             33 |            39 |         1 |         33 | False    |
| mago        | mid    |              21 |       2025 |          43 |      2025 |             11 |            32 |         2 |         23 | True     |
| marvin      | bot    |              19 |       2026 |          65 |      2025 |             30 |            16 |         2 |         35 | True     |
| morttheus   | bot    |              23 |       2024 |          90 |      2025 |             62 |            64 |         2 |        133 | True     |
| rabelo      | bot    |              20 |       2026 |          49 |      2025 |             35 |            45 |         2 |         84 | True     |
| snaker      | bot    |              23 |       2021 |          62 |      2025 |             51 |            27 |         2 |         66 | True     |
| tatu        | jng    |             nan |       2024 |          76 |      2025 |             54 |            76 |         2 |        133 | True     |
