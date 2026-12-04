# A geração recente do CBLOL: quem subiu da base e quem se firmou

Gerado por `python -m lolflex geracao` (Oracle's Elixir). Base: CBLOL Academy 2021-2024 e Circuito Desafiante 2025-2026. Primeira divisão: CBLOL e, em 2025, LTA Sul/LTA (sem os torneios de promoção). Temporadas com 8+ jogos. **Nota** = média dos percentis contra a mesma rota, nível e ano, sem vitória (100 = melhor). Quem já tinha jogado a primeira divisão antes de aparecer na base fica de fora. O OE identifica pelo nick: quem trocou de nick conta como duas pessoas.

169 jogadores passaram pela base; 68 estrearam na primeira divisão.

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

Nota na base × nota no 1º ano (Spearman): 0.39.

**Regressão logística de firmar** (n=40; coeficiente por desvio-padrão):

| variável | coef. | p |
|---|--:|--:|
| nota_base | -0.41 | 0.325 |
| nota_1o_ano | +0.65 | 0.182 |
| vit_1o_ano | +0.74 | 0.140 |

## 3. As gerações

Estreantes pelo ano da estreia. *firmou* não vale para 2026 (falta o ano seguinte).

| geracao   |   estreantes |   nota_base |   nota_1o_ano |   jogos_1o_ano | firmou      |
|:----------|-------------:|------------:|--------------:|---------------:|:------------|
| 2021-22   |           26 |          59 |            51 |              8 | 38% (10/26) |
| 2023-24   |           24 |          61 |            41 |             14 | 25% (6/24)  |
| 2025      |           10 |          64 |            44 |             35 | 90% (9/10)  |
| 2026      |            8 |          62 |            50 |             21 | 0% (0/8)    |

## 4. Os casos escolhidos

*percentil entre a base*: posição da nota na base (último ano antes de subir) entre todas as temporadas da pergunta 1.

| chave   | situacao   | rota   |   base_de |   base_ate |   nota_base |   nota_base_max |   estreia |   jogos_1o_ano |   nota_1o_ano |   anos_t1 |   jogos_t1 |   percentil entre a base |
|:--------|:-----------|:-------|----------:|-----------:|------------:|----------------:|----------:|---------------:|--------------:|----------:|-----------:|-------------------------:|
| duduhh  | ficou      | bot    |      2024 |       2025 |          61 |              61 |      2026 |             86 |            64 |         1 |         86 |                       68 |
| fuuu    | ficou      | mid    |      2022 |       2026 |          36 |              67 |      2024 |             45 |            55 |         3 |        106 |                       24 |
| namiru  | ficou      | mid    |      2024 |       2026 |          82 |              82 |      2026 |             15 |            48 |         1 |         15 |                       96 |
| qats    | saiu       | mid    |      2021 |       2026 |          71 |              71 |      2026 |              4 |           nan |         1 |          4 |                       84 |
| sarolu  | saiu       | jng    |      2024 |       2026 |          48 |              86 |      2026 |             11 |            45 |         1 |         11 |                       48 |
| xyno    | ficou      | top    |      2024 |       2025 |          73 |              87 |      2024 |              8 |            30 |         2 |         83 |                       87 |
| zynts   | ficou      | top    |      2024 |       2025 |          81 |              81 |      2026 |             57 |            60 |         1 |         57 |                       95 |

## Anexo: todos os estreantes até 2025

| chave       | rota   |   base_ate |   nota_base |   estreia |   jogos_1o_ano |   nota_1o_ano |   anos_t1 |   jogos_t1 | seguiu   |
|:------------|:-------|-----------:|------------:|----------:|---------------:|--------------:|----------:|-----------:|:---------|
| bankai      | top    |       2022 |          81 |      2021 |              4 |           nan |         1 |          4 | False    |
| enel1       | jng    |       2024 |          61 |      2021 |              4 |           nan |         2 |         18 | False    |
| erasus      | jng    |       2021 |          53 |      2021 |              2 |           nan |         2 |         11 | True     |
| grevthar    | mid    |       2026 |          53 |      2021 |             11 |            31 |         5 |        195 | True     |
| hugato      | jng    |       2024 |          61 |      2021 |             12 |            30 |         3 |         39 | True     |
| kennedys    | top    |       2021 |          36 |      2021 |              2 |           nan |         1 |          2 | False    |
| klyon       | sup    |       2021 |          50 |      2021 |             10 |            36 |         1 |         10 | False    |
| mousty      | jng    |       2023 |          63 |      2021 |              4 |           nan |         1 |          4 | False    |
| netuno      | bot    |       2026 |          86 |      2021 |             21 |            67 |         4 |        170 | True     |
| pilot       | mid    |       2026 |          50 |      2021 |             20 |            37 |         3 |         78 | False    |
| redentor    | sup    |       2022 |          26 |      2021 |              6 |           nan |         1 |          6 | False    |
| reversed    | top    |       2024 |          48 |      2021 |              2 |           nan |         1 |          2 | False    |
| skb         | top    |       2024 |          34 |      2021 |              6 |           nan |         2 |         10 | False    |
| taara       | bot    |       2026 |          69 |      2021 |              2 |           nan |         1 |          2 | False    |
| asta        | jng    |       2021 |          72 |      2022 |             12 |            29 |         1 |         12 | False    |
| betão       | top    |       2024 |          72 |      2022 |              2 |           nan |         3 |         26 | True     |
| brance      | bot    |       2026 |          89 |      2022 |             33 |            66 |         4 |        169 | True     |
| cavalo      | sup    |       2026 |          79 |      2022 |             18 |            79 |         3 |         76 | True     |
| disamis     | jng    |       2026 |          57 |      2022 |             44 |            73 |         5 |        273 | True     |
| flare       | bot    |       2024 |          71 |      2022 |             36 |            57 |         1 |         36 | False    |
| goot        | jng    |       2024 |          75 |      2022 |             29 |            55 |         2 |         76 | True     |
| kick        | sup    |       2024 |          47 |      2022 |             16 |            35 |         1 |         16 | False    |
| mido        | sup    |       2023 |          45 |      2022 |              2 |           nan |         1 |          2 | False    |
| muja        | mid    |       2022 |          62 |      2022 |              2 |           nan |         1 |          2 | False    |
| ninjakiwi   | bot    |       2025 |          36 |      2022 |             25 |            69 |         3 |        108 | True     |
| telas       | sup    |       2026 |          56 |      2022 |              1 |           nan |         1 |          1 | False    |
| ayu         | sup    |       2023 |          75 |      2023 |             39 |            68 |         4 |        231 | True     |
| drakehero   | jng    |       2026 |          50 |      2023 |              4 |           nan |         4 |         61 | True     |
| guigs       | sup    |       2026 |          86 |      2023 |              6 |           nan |         2 |         26 | False    |
| juliera     | bot    |       2026 |          81 |      2023 |             32 |            42 |         1 |         32 | False    |
| momochi     | sup    |       2026 |          45 |      2023 |              1 |           nan |         2 |         47 | False    |
| rav3n       | bot    |       2024 |          64 |      2023 |             24 |            18 |         1 |         24 | False    |
| reaper      | bot    |       2025 |          41 |      2023 |              4 |           nan |         1 |          4 | False    |
| samkz       | jng    |       2026 |          54 |      2023 |              2 |           nan |         2 |          6 | False    |
| scamber     | sup    |       2026 |          57 |      2023 |             16 |            35 |         4 |         87 | True     |
| scary       | jng    |       2026 |          63 |      2023 |             24 |            36 |         3 |         79 | True     |
| zay         | sup    |       2026 |          69 |      2023 |             48 |            53 |         2 |         64 | True     |
| dioge       | mid    |       2026 |          80 |      2024 |             18 |            38 |         1 |         18 | False    |
| forlin      | top    |       2026 |          47 |      2024 |              1 |           nan |         1 |          1 | False    |
| fuuu        | mid    |       2026 |          36 |      2024 |             45 |            55 |         3 |        106 | True     |
| kojima      | bot    |       2026 |          61 |      2024 |             18 |            43 |         1 |         18 | False    |
| leandrinn   | bot    |       2025 |          41 |      2024 |             12 |            25 |         1 |         12 | False    |
| leleko      | mid    |       2026 |          48 |      2024 |             63 |            51 |         1 |         63 | False    |
| levizin     | jng    |       2026 |          35 |      2024 |             12 |            21 |         1 |         12 | False    |
| makes       | top    |       2026 |          64 |      2024 |             36 |            42 |         1 |         36 | False    |
| stiner      | jng    |       2026 |          57 |      2024 |              8 |            28 |         1 |          8 | False    |
| supercleber | top    |       2026 |          76 |      2024 |             44 |            62 |         1 |         44 | False    |
| toucouille  | mid    |       2024 |          77 |      2024 |              8 |            52 |         1 |          8 | False    |
| uzent       | sup    |       2026 |          74 |      2024 |              2 |           nan |         2 |         46 | False    |
| xyno        | top    |       2025 |          73 |      2024 |              8 |            30 |         2 |         83 | False    |
| curse       | jng    |       2026 |          72 |      2025 |             41 |            51 |         2 |        118 | True     |
| curty       | top    |       2024 |          49 |      2025 |             10 |            32 |         2 |         49 | True     |
| kaze        | mid    |       2025 |          60 |      2025 |             35 |            61 |         2 |        108 | True     |
| kisee       | mid    |       2026 |          72 |      2025 |             33 |            39 |         1 |         33 | False    |
| mago        | mid    |       2025 |          43 |      2025 |             11 |            32 |         2 |         23 | True     |
| marvin      | bot    |       2026 |          65 |      2025 |             30 |            16 |         2 |         35 | True     |
| morttheus   | bot    |       2024 |          90 |      2025 |             62 |            64 |         2 |        133 | True     |
| rabelo      | bot    |       2026 |          49 |      2025 |             35 |            45 |         2 |         84 | True     |
| snaker      | bot    |       2021 |          62 |      2025 |             51 |            27 |         2 |         66 | True     |
| tatu        | jng    |       2024 |          76 |      2025 |             54 |            76 |         2 |        133 | True     |
