# O dano do Duduhh em 2026: dele ou do time?

Gerado por `python -m lolflex.duduhh`. Ver o docstring do módulo.

## A. Divisão do dano em 2026 (% do dano do time)

| position   |   LØS |   liga |   diferença |
|:-----------|------:|-------:|------------:|
| top        |  26   |   23.1 |         2.9 |
| jng        |  15.1 |   16.4 |        -1.3 |
| mid        |  23.3 |   24.4 |        -1.1 |
| bot        |  26.8 |   28.2 |        -1.4 |
| sup        |   8.9 |    7.9 |         1   |

## B. Quando top e mid puxam o dano, o atirador fica com menos?

112 temporadas de atirador (15+ jogos), 2016-2026. *topmid* = parcela de dano do top + mid do mesmo time, nos mesmos jogos. Spearman topmid × dano do atirador: -0.56. Reta: a cada 1 p.p. a mais de top+mid, o atirador perde 0.48 p.p.

| quartil topmid   |   temporadas |   topmid |   dano_atirador |
|:-----------------|-------------:|---------:|----------------:|
| Q1 (menos)       |           28 |     45.9 |            29.1 |
| Q2               |           28 |     48.4 |            27.7 |
| Q3               |           28 |     49.9 |            27.5 |
| Q4 (mais)        |           28 |     52.6 |            25.9 |

**Duduhh 2026:** top+mid da LØS com 49.3% do dano (mais que 50% das temporadas da história); ele ficou com 26.8%, contra 27.5% esperados pela reta. Resíduo -0.7 p.p., acima de 37% das temporadas.

**Atiradores de 2026, pelo resíduo** (dano real − esperado pelo top+mid, em p.p.):

| chave                 |   jogos |   topmid |   dano |   esperado |   residuo |
|:----------------------|--------:|---------:|-------:|-----------:|----------:|
| hena                  |      28 |     47   |   30.7 |       28.6 |       2.1 |
| trigger (kim eui-joo) |      25 |     47.2 |   29.9 |       28.5 |       1.4 |
| ceo                   |      45 |     49   |   28.3 |       27.6 |       0.7 |
| morttheus             |      71 |     46.2 |   29.5 |       29   |       0.5 |
| bao (jeong hyeon-woo) |      55 |     46.1 |   29.1 |       29   |       0.1 |
| jeskla                |      24 |     48.9 |   27.7 |       27.7 |      -0   |
| rabelo                |      49 |     47.2 |   27.8 |       28.5 |      -0.7 |
| ayu (andrey saraiva)  |      85 |     46.3 |   28.2 |       28.9 |      -0.7 |
| duduhh                |      86 |     49.3 |   26.8 |       27.5 |      -0.7 |
| snaker                |      15 |     47   |   27.6 |       28.6 |      -1   |
| bull                  |      48 |     46.9 |   26.7 |       28.7 |      -1.9 |

## C. Os campeões que ele jogou

Parcela de dano esperada = média dos outros atiradores de 2026 com o mesmo campeão. Nos 77 jogos com campeão que outros também jogaram: esperado 29.1%, real 27.2%.

| champion   |   jogos |   dano |   outros |   jogos_outros |
|:-----------|--------:|-------:|---------:|---------------:|
| Corki      |      13 |   27.2 |     29.1 |             42 |
| Ezreal     |      12 |   31.6 |     32.5 |             70 |
| Sivir      |       8 |   27.6 |     30.3 |             30 |
| Lucian     |       8 |   32.2 |     32.5 |             36 |
| Caitlyn    |       6 |   22.8 |     29.1 |             32 |
| Yunara     |       5 |   23.8 |     28.3 |             46 |
| Viktor     |       4 |   28.5 |     28.3 |              6 |
| Tristana   |       3 |   25.8 |    nan   |            nan |
| Aphelios   |       3 |   24.6 |     27.1 |              5 |
| Jhin       |       2 |   20.9 |     23.4 |             40 |
| Kai'Sa     |       2 |   30.1 |     25.1 |             21 |
| Ashe       |       2 |   23.2 |     25.1 |             29 |
| Senna      |       2 |   25.8 |     27.5 |              3 |
| Varus      |       2 |   23.8 |     28.4 |             29 |
| Locke      |       1 |   23.4 |     11.5 |              1 |
| Jinx       |       1 |   23.3 |     27.1 |              3 |
| Akali      |       1 |   20.9 |    nan   |            nan |
| Kog'Maw    |       1 |   26.6 |    nan   |            nan |
| Kalista    |       1 |   32.1 |     25.4 |             11 |
| Mel        |       1 |   24   |     26.4 |              3 |
| Taliyah    |       1 |   25.1 |    nan   |            nan |
| Syndra     |       1 |   18.5 |     26   |              4 |
| Seraphine  |       1 |   14.6 |    nan   |            nan |
| Ornn       |       1 |   13   |    nan   |            nan |
| Xayah      |       1 |   16.6 |     26.9 |             17 |
| Yasuo      |       1 |   30.8 |    nan   |            nan |
| Zeri       |       1 |   24   |     25.6 |              6 |
| Ziggs      |       1 |   30.4 |     31.5 |              8 |

## D. Eficiência e nota sem as métricas de parcela

*eficiência* = % do dano ÷ % do ouro (1,0 = devolve em dano o que recebe em ouro). *nota sem parcelas* = média dos percentis sem % dano, % ouro e participação em abates (KDA, mortes/jogo, dano/min, CS/min, ouro@15, CS@15, XP@15, visão/min).

| chave                 | time            |   jogos |   nota |   nota_sem_parcelas |   eficiencia |
|:----------------------|:----------------|--------:|-------:|--------------------:|-------------:|
| morttheus             | RED Canids      |      71 |  84.3  |               86.36 |         1.05 |
| duduhh                | LØS             |      86 |  61.98 |               69.32 |         0.97 |
| ayu (andrey saraiva)  | FURIA           |      85 |  68.6  |               69.32 |         1.03 |
| ceo                   | Vivo Keyd Stars |      45 |  61.98 |               61.36 |         1    |
| hena                  | paiN Gaming     |      28 |  59.5  |               61.36 |         1.15 |
| trigger (kim eui-joo) | paiN Gaming     |      25 |  58.68 |               57.95 |         1.06 |
| bao (jeong hyeon-woo) | Fluxo W7M       |      55 |  55.37 |               52.27 |         1.07 |
| bull                  | LOUD            |      48 |  37.19 |               40.91 |         1.01 |
| snaker                | Leviatan        |      15 |  47.93 |               37.5  |         0.96 |
| rabelo                | LOUD            |      49 |  38.84 |               36.36 |         1.05 |
| jeskla                | Vivo Keyd Stars |      24 |  25.62 |               27.27 |         1.07 |
