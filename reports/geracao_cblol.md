# A geração recente do CBLOL: quem subiu da base e quem se firmou

Gerado por `python -m lolflex geracao` (Oracle's Elixir). Base: CBLOL Academy 2021-2024 e Circuito Desafiante 2025-2026. Primeira divisão: CBLOL e, em 2025, LTA Sul/LTA (sem os torneios de promoção). Temporadas com 8+ jogos. **Nota** = média dos percentis contra a mesma rota, nível e ano das métricas de NOTA_POR_ROTA (começo de jogo contra o rival, parcela do dano; 100 = melhor). Quem já tinha jogado a primeira divisão antes de aparecer na base fica de fora. Cada nick do OE é levado à página do jogador no Leaguepedia (junta trocas de nick e dá a idade que o jogador completa no ano).

169 jogadores passaram pela base; 68 estrearam na primeira divisão. 146 com data de nascimento no Leaguepedia.

## 1. A nota na base prevê quem ganha chance?

Cada temporada na base (até 2025) de quem ainda não tinha estreado; *taxa* = estreou na primeira divisão no mesmo ano ou no seguinte. 226 temporadas, em terços da nota:

| nota_base   |   jogadores | taxa        |   nota_base (média) |
|:------------|------------:|:------------|--------------------:|
| baixa       |          76 | 16% (12/76) |                  27 |
| média       |          75 | 36% (27/75) |                  52 |
| alta        |          75 | 53% (40/75) |                  75 |

E pela taxa de vitórias do time na base (percentil):

| vit_base   |   jogadores | taxa        |   vit_base (média) |
|:-----------|------------:|:------------|-------------------:|
| baixa      |          80 | 22% (18/80) |                 20 |
| média      |          72 | 29% (21/72) |                 51 |
| alta       |          74 | 54% (40/74) |                 86 |

E pela idade naquela temporada (200 temporadas com data de nascimento):

| idade_base   |   temporadas | taxa        |   nota |
|:-------------|-------------:|:------------|-------:|
| até 18       |           34 | 38% (13/34) |     53 |
| 19-20        |           64 | 47% (30/64) |     50 |
| 21-22        |           60 | 38% (23/60) |     55 |
| 23+          |           42 | 17% (7/42)  |     53 |

## 2. Entre quem estreou, o que prevê quem se firma?

Estreias até 2025; *firmou* = jogou a primeira divisão também no ano seguinte. 60 estreantes, 42% (25/60) firmaram.

**Pela nota na base:**

| nota_base   |   jogadores | taxa       |   nota_base (média) |
|:------------|------------:|:-----------|--------------------:|
| baixa       |          20 | 45% (9/20) |                  42 |
| média       |          20 | 35% (7/20) |                  62 |
| alta        |          20 | 45% (9/20) |                  78 |

**Pela nota no 1º ano na primeira divisão** (só quem teve 8+ jogos):

| nota_1o_ano   |   jogadores | taxa       |   nota_1o_ano (média) |
|:--------------|------------:|:-----------|----------------------:|
| baixa         |          14 | 36% (5/14) |                    25 |
| média         |          13 | 62% (8/13) |                    47 |
| alta          |          13 | 69% (9/13) |                    72 |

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

| idade_estreia   |   jogadores | firmou      |
|:----------------|------------:|:------------|
| até 19          |          15 | 67% (10/15) |
| 20-21           |          25 | 40% (10/25) |
| 22+             |          15 | 27% (4/15)  |

**Pelo ano da estreia e as vagas no ano seguinte** (5 por time brasileiro na primeira divisão):

|   estreia |   estreantes | firmou     |   vagas_no_ano_seguinte |
|----------:|-------------:|:-----------|------------------------:|
|      2021 |           14 | 29% (4/14) |                      50 |
|      2022 |           12 | 50% (6/12) |                      50 |
|      2023 |           11 | 45% (5/11) |                      50 |
|      2024 |           13 | 8% (1/13)  |                      30 |
|      2025 |           10 | 90% (9/10) |                      40 |

Nota na base × nota no 1º ano (Spearman): 0.26.

**Regressão logística de firmar** (n=40; coeficiente por desvio-padrão):

| variável | coef. | p |
|---|--:|--:|
| nota_base | -1.14 | 0.031 |
| nota_1o_ano | +0.02 | 0.970 |
| vit_1o_ano | +1.64 | 0.017 |
| vagas_prox | +1.20 | 0.014 |

Trocando a nota da base pelos jogos recebidos (log). Jogos recebidos são em parte consequência de jogar bem, então este modelo mede associação, não o efeito de dar mais jogos:

**Regressão logística de firmar** (n=40; coeficiente por desvio-padrão):

| variável | coef. | p |
|---|--:|--:|
| nota_1o_ano | -0.06 | 0.890 |
| vit_1o_ano | +0.85 | 0.091 |
| jogos_log | +0.49 | 0.253 |
| vagas_prox | +0.92 | 0.027 |

## 3. As gerações

Estreantes pelo ano da estreia. *firmou* não vale para 2026 (falta o ano seguinte).

| geracao   |   estreantes |   nota_base |   nota_1o_ano |   jogos_1o_ano |   idade_estreia | firmou      |
|:----------|-------------:|------------:|--------------:|---------------:|----------------:|:------------|
| 2021-22   |           26 |        58.5 |          52.1 |              8 |            21   | 38% (10/26) |
| 2023-24   |           24 |        61.7 |          45.8 |             14 |            20   | 25% (6/24)  |
| 2025      |           10 |        64.2 |          42.8 |             35 |            20.5 | 90% (9/10)  |
| 2026      |            8 |        63.5 |          54   |             21 |            20   | 0% (0/8)    |

## 4. Os casos escolhidos

*percentil entre a base*: posição da nota na base (último ano antes de subir) entre todas as temporadas da pergunta 1.

| chave   | situacao   | rota   |   idade_estreia |   base_de |   base_ate |   nota_base |   nota_base_max |   estreia |   jogos_1o_ano |   nota_1o_ano |   vit_1o_ano |   anos_t1 |   jogos_t1 |   percentil entre a base |
|:--------|:-----------|:-------|----------------:|----------:|-----------:|------------:|----------------:|----------:|---------------:|--------------:|-------------:|----------:|-----------:|-------------------------:|
| duduhh  | ficou      | bot    |              18 |      2024 |       2025 |          46 |              46 |      2026 |             86 |            72 |           92 |         1 |         86 |                       41 |
| fuuu    | ficou      | mid    |              21 |      2022 |       2026 |          34 |              51 |      2024 |             45 |            56 |           33 |         3 |        106 |                       22 |
| namiru  | ficou      | mid    |              19 |      2024 |       2026 |          84 |              84 |      2026 |             15 |            32 |           38 |         1 |         15 |                       95 |
| qats    | saiu       | mid    |              23 |      2021 |       2026 |          66 |              66 |      2026 |              4 |           nan |          nan |         1 |          4 |                       72 |
| sarolu  | saiu       | jng    |              21 |      2024 |       2026 |          56 |              88 |      2026 |             11 |            47 |            9 |         1 |         11 |                       57 |
| xyno    | ficou      | top    |              17 |      2024 |       2025 |          56 |              72 |      2024 |              8 |            16 |            8 |         2 |         83 |                       57 |
| zynts   | ficou      | top    |              20 |      2024 |       2025 |          80 |              80 |      2026 |             57 |            68 |           67 |         1 |         57 |                       92 |

## Anexo: todos os estreantes até 2025

| chave                    | rota   |   idade_estreia |   base_ate |   nota_base |   estreia |   jogos_1o_ano |   nota_1o_ano |   anos_t1 |   jogos_t1 | seguiu   |
|:-------------------------|:-------|----------------:|-----------:|------------:|----------:|---------------:|--------------:|----------:|-----------:|:---------|
| bankai (renan pirone)    | top    |             nan |       2022 |          73 |      2021 |              4 |           nan |         1 |          4 | False    |
| enel1                    | jng    |             nan |       2024 |          60 |      2021 |              4 |           nan |         2 |         18 | False    |
| erasus                   | jng    |              21 |       2021 |          48 |      2021 |              2 |           nan |         2 |         11 | True     |
| grevthar                 | mid    |              22 |       2026 |          29 |      2021 |             11 |            37 |         5 |        195 | True     |
| hugato                   | jng    |              18 |       2024 |          55 |      2021 |             12 |            40 |         3 |         39 | True     |
| kennedys                 | top    |              20 |       2021 |          49 |      2021 |              2 |           nan |         1 |          2 | False    |
| klyon                    | sup    |             nan |       2021 |          52 |      2021 |             10 |            32 |         1 |         10 | False    |
| mousty                   | jng    |              21 |       2023 |          67 |      2021 |              4 |           nan |         1 |          4 | False    |
| netuno                   | bot    |              18 |       2026 |          74 |      2021 |             21 |            30 |         4 |        170 | True     |
| pilot (elvis vergara)    | mid    |              22 |       2026 |          68 |      2021 |             20 |            50 |         3 |         78 | False    |
| redentor                 | sup    |              24 |       2022 |          29 |      2021 |              6 |           nan |         1 |          6 | False    |
| reversed                 | top    |              21 |       2024 |          56 |      2021 |              2 |           nan |         1 |          2 | False    |
| skb                      | top    |             nan |       2024 |          41 |      2021 |              6 |           nan |         2 |         10 | False    |
| taara                    | bot    |              21 |       2026 |          80 |      2021 |              2 |           nan |         1 |          2 | False    |
| asta (wyllian adriano)   | jng    |              21 |       2021 |          74 |      2022 |             12 |            38 |         1 |         12 | False    |
| betao                    | top    |              21 |       2024 |          56 |      2022 |              2 |           nan |         3 |         26 | True     |
| brance                   | bot    |              18 |       2026 |          95 |      2022 |             33 |            47 |         4 |        169 | True     |
| cavalo                   | sup    |              21 |       2026 |          66 |      2022 |             18 |            67 |         3 |         76 | True     |
| disamis                  | jng    |              19 |       2026 |          68 |      2022 |             44 |            73 |         5 |        273 | True     |
| flare (luiz felipe lobo) | bot    |              21 |       2024 |          64 |      2022 |             36 |            79 |         1 |         36 | False    |
| goot                     | jng    |              21 |       2024 |          70 |      2022 |             29 |            70 |         2 |         76 | True     |
| kick (joao rosas)        | sup    |              22 |       2024 |          59 |      2022 |             16 |            27 |         1 |         16 | False    |
| mido                     | sup    |              22 |       2023 |          43 |      2022 |              2 |           nan |         1 |          2 | False    |
| muja                     | mid    |              20 |       2022 |          67 |      2022 |              2 |           nan |         1 |          2 | False    |
| ninjakiwi                | bot    |              19 |       2025 |          37 |      2022 |             25 |            87 |         3 |        108 | True     |
| telas                    | sup    |              18 |       2026 |          41 |      2022 |              1 |           nan |         1 |          1 | False    |
| ayu (andrey saraiva)     | sup    |              18 |       2023 |          83 |      2023 |             39 |            71 |         4 |        231 | True     |
| drakehero                | jng    |              20 |       2026 |          49 |      2023 |              4 |           nan |         4 |         61 | True     |
| guigs                    | sup    |              24 |       2026 |          91 |      2023 |              6 |           nan |         2 |         26 | False    |
| juliera                  | bot    |              23 |       2026 |          74 |      2023 |             32 |            36 |         1 |         32 | False    |
| momochi                  | sup    |              19 |       2026 |          36 |      2023 |              1 |           nan |         2 |         47 | False    |
| rav3n                    | bot    |              23 |       2024 |          79 |      2023 |             24 |            25 |         1 |         24 | False    |
| reaper (matheus silva)   | bot    |              20 |       2025 |          38 |      2023 |              4 |           nan |         1 |          4 | False    |
| samkz                    | jng    |              20 |       2026 |          66 |      2023 |              2 |           nan |         2 |          6 | False    |
| scamber                  | sup    |              23 |       2026 |          63 |      2023 |             16 |            23 |         4 |         87 | True     |
| scary (artur queiroz)    | jng    |             nan |       2026 |          58 |      2023 |             24 |            47 |         3 |         79 | True     |
| zay                      | sup    |              19 |       2026 |          59 |      2023 |             48 |            58 |         2 |         64 | True     |
| dioge (diogenes barbosa) | mid    |              22 |       2026 |          81 |      2024 |             18 |            19 |         1 |         18 | False    |
| forlin                   | top    |              20 |       2026 |          62 |      2024 |              1 |           nan |         1 |          1 | False    |
| fuuu                     | mid    |              21 |       2026 |          34 |      2024 |             45 |            56 |         3 |        106 | True     |
| kojima                   | bot    |              20 |       2026 |          52 |      2024 |             18 |            49 |         1 |         18 | False    |
| leandrinn                | bot    |              20 |       2025 |          53 |      2024 |             12 |            48 |         1 |         12 | False    |
| leleko                   | mid    |              25 |       2026 |          62 |      2024 |             63 |            54 |         1 |         63 | False    |
| levizin                  | jng    |              21 |       2026 |          21 |      2024 |             12 |            20 |         1 |         12 | False    |
| makes                    | top    |              20 |       2026 |          74 |      2024 |             36 |            56 |         1 |         36 | False    |
| stiner                   | jng    |              19 |       2026 |          66 |      2024 |              8 |            32 |         1 |          8 | False    |
| supercleber              | top    |              21 |       2026 |          70 |      2024 |             44 |            74 |         1 |         44 | False    |
| toucouille               | mid    |              23 |       2024 |          85 |      2024 |              8 |            94 |         1 |          8 | False    |
| uzent                    | sup    |              19 |       2026 |          67 |      2024 |              2 |           nan |         2 |         46 | False    |
| xyno                     | top    |              17 |       2025 |          56 |      2024 |              8 |            16 |         2 |         83 | False    |
| curse (rai yamada)       | jng    |              20 |       2026 |          84 |      2025 |             41 |            53 |         2 |        118 | True     |
| curty                    | top    |              19 |       2024 |          59 |      2025 |             10 |            45 |         2 |         49 | True     |
| kaze (lucas fe)          | mid    |              19 |       2025 |          79 |      2025 |             35 |            78 |         2 |        108 | True     |
| kisee                    | mid    |              22 |       2026 |          78 |      2025 |             33 |            25 |         1 |         33 | False    |
| mago                     | mid    |              21 |       2025 |          46 |      2025 |             11 |            28 |         2 |         23 | True     |
| marvin                   | bot    |              20 |       2026 |          50 |      2025 |             30 |            14 |         2 |         35 | True     |
| morttheus                | bot    |              23 |       2024 |          79 |      2025 |             62 |            52 |         2 |        133 | True     |
| rabelo                   | bot    |              21 |       2026 |          40 |      2025 |             35 |            47 |         2 |         84 | True     |
| snaker                   | bot    |              23 |       2021 |          52 |      2025 |             51 |            19 |         2 |         66 | True     |
| tatu (pedro seixas)      | jng    |              19 |       2024 |          77 |      2025 |             54 |            68 |         2 |        133 | True     |
