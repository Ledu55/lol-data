# Outliers do Mundial 2026

Gerado por `python -m lolflex.worlds relatorio` (no WSL: `wsl.sh -m lolflex.worlds relatorio`). Plano em `lol-content/canais/tira-a-prova/producoes/o-jogador-que-quebrou-as-estatisticas-do-worlds/pesquisa/plano-busca.md`.

## Resumo

- Só um candidato passa no teste de acaso e em todos os testes: **Rumble**, 3 vitórias em 20 escolhas (15,0%), com 19 bans. É a pior taxa de vitória de um campeão com 8+ escolhas em um Main Event de Mundial desde 2016.
- O jogador mais fora da curva é **Zest (LØS)**: 23,7% do ouro do time e 9,79 CS/min. Nas duas, é o top mais distante dos outros tops da mesma edição desde 2016. O CS/min também é o maior de um top em número bruto (o 2º é Wunder 2018, 9,71); a parcela do ouro não, porque os tops de 2026 ficaram com pouco ouro (o bruto é 16º). É o único jogador que passa no teste de acaso, mas cai em dois testes: tem 10 jogos (o corte de 12 o tira) e, nos 4 jogos contra times das quartas, fica em 3º.
- Times, paradoxos, perfil único, jogo único e série: nada passa no teste de acaso ou é 1º da história.

## Dados

- Oracle's Elixir baixado de novo em 27/11/2026, com a final de 14/11. Main Event de 2026: 76 jogos.
- Ficam de fora a qualificatória regional da LPL (17 a 19/09) e o Play-in (15 a 18/10), que o CSV marca como `WLDs`.
  O Main Event de cada ano começa em: 2016 29/09, 2017 05/10, 2018 10/10, 2019 12/10, 2020 03/10, 2021 11/10, 2022 07/10, 2023 19/10, 2024 03/10, 2025 15/10, 2026 23/10.
- Conferência com o gol.gg (lista própria com a final, `data/golgg/worlds2026_main_ids.json`): os 76 jogos casam pelos 10 campeões, sem nenhuma divergência em abates, mortes, assistências e nomes.
- Os jogos `partial` do Oracle's Elixir (sem números aos 15 nem multiabates) caem todos fora do Main Event: o histórico é completo.
- Corte: 8 jogos no Main Event para jogador e time (45 jogadores em 2026, 9 por rota), 8 escolhas para campeão.

## Método

Fixado antes de olhar resultados (ver o plano). Cada número é comparado com os pares da mesma edição: jogador com a mesma rota, time com os times, campeão com 50%. O z é a distância à média dos outros, em desvios padrão dos outros.

- Jogador, 17 métricas: KDA, participação em abates, mortes por jogo, abates por jogo, dano por minuto, parcela do dano do time, dano recebido por minuto, parcela do ouro do time, CS por minuto, placar de visão por minuto, wards destruídas por minuto, ouro de vantagem aos 15, XP de vantagem aos 15, CS de vantagem aos 15, participação no primeiro abate, dano por ouro ganho, dano em torres por minuto.
- Time, 17 métricas: vitórias, ouro de vantagem aos 15, abates do time por minuto, abates no jogo por minuto, mortes do time por minuto, duração do jogo, primeiro abate, primeiro dragão, primeira torre, primeiro arauto, dragões por jogo, barões por jogo, saldo de torres, dano por minuto, visão por minuto, wards destruídas por minuto, diferença de ouro gasto.
- Campeão: taxa de vitória (z binomial contra 50%) e presença (escolhas + bans por jogo).
- Paradoxo: vitórias do time contra as esperadas pelo ouro aos 15; composto do jogador contra a vitória do time.
- Perfil único: distância (em desvios) à campanha mais parecida de outro jogador da rota, de 2016 a 2026, em parcela do dano do time, parcela do ouro do time, participação em abates, dano recebido por minuto, placar de visão por minuto, wards destruídas por minuto, mortes por jogo, ouro de vantagem aos 15, participação no primeiro abate, dano em torres por minuto.
- Jogo único e série (3+ jogos): z na edição e na rota; para vencer, 1º entre todos de 2016 a 2026.

**Teste de acaso.** Com 9 jogadores por rota e 170 comparações (17 métricas, 5 rotas, alto e baixo), alguém sai extremo por sorte. Embaralho as partidas entre jogadores da mesma rota 1000 vezes, mantendo quantos jogos cada um jogou, e corrijo pelo conjunto das comparações (Westfall-Young). Passa com p corrigido abaixo de 0,05. O mesmo para times. Para campeões, sorteio cada campanha como moeda de 50%. O z sozinho não serve como régua aqui: com 8 pares, o acaso puro já produz |z| de 6 a 10 em alguma métrica.

**Testes de robustez** (passa se seguir 1º, ou último, a 2+ desvios): amostra (cortes de 5, 8 e 12 jogos; sem o melhor jogo; intervalo de 95% por reamostragem que não alcança o 2º), adversários (só contra os 8 times das quartas, com 4+ jogos; ajuste pelo que cada adversário cede na rota), campeão (sem o mais jogado; descontado o que o mesmo campeão rende na rota em 2026, em todas as ligas) e posição (já é a régua do método). Campeão tem testes adaptados: cortes e uma vitória a mais; vitórias esperadas pela força dos dois times sem os jogos do campeão; sem o time que mais o escolheu; rota a rota e o resto do mundo.

A correção de acaso vale dentro de cada família (jogadores, times, campeões, perfil). Somando as famílias, o p do Rumble ficaria perto de 0,1; o do Zest continua no mínimo medível.

## Top 5

### 1. Rumble, o campeão que mais perdeu

![Rumble](worlds2026/1_rumble.png)

- 3/20 vitórias, 19 bans, presença de 51,3% dos jogos. z -3.13; o acaso dá |z| ≥ 3.00 em 5% das vezes entre os 41 campeões: p = 0.045.
- Na história: o 2º pior é Nautilus 2020 (2/13).
- Escolhido por 12 times; mais vezes pela Karmine Corp. Times e resultados: Anyone's Legend 0/1; CTBC Flying Oyster 1/3; Dplus Kia 0/1; Gen.G 1/2; Hanwha Life Esports 0/1; Invictus Gaming 0/2; Karmine Corp 1/4; LYON 0/2; LØS 0/1; T1 0/1; Team Secret Whales 0/1; Top Esports 0/1.

| Teste | Variante | Resultado | Passa |
|---|---|---|:-:|
| amostra | corte de 5 escolhas | 1º, z -3,13 | sim |
| amostra | corte de 8 escolhas | 1º, z -3,13 | sim |
| amostra | corte de 12 escolhas | 1º, z -3,13 | sim |
| amostra | com uma vitória a mais | z -2,68 | sim |
| adversários | esperadas pela força dos times: 7.8 vitórias | z -2,69 | sim |
| campeão | sem o time que mais o escolheu (Karmine Corp, 4) | z -3,00 | sim |
| posição | top: 3/20 | z -3,13 | — |
| posição | resto do mundo em 2026: 1171/2208 | — | — |

### 2. Zest, o top que ficou com o ouro do time

![Zest](worlds2026/2_zest.png)

- Parcela do ouro do time: 23,7% em 10 jogos; o 2º de 2026 é 369 (Top Esports) (20,8%). z +5.85.
- Na história da rota: 1º de 98 campanhas (em z da edição). Seguem Zeus (T1) 2023 (25,1%), Breathe (Royal Never Give Up) 2022 (24,4%).
- Em número bruto, sem comparar com a edição: 16º; o recorde é Flandre (EDward Gaming) 2021 (25,9%).
- Acaso: p 0.0010 sozinho, **0.001 corrigido** pela varredura (passa).
- Robustez: passa em 8 de 10.

| Teste | Variante | Resultado | Passa |
|---|---|---|:-:|
| amostra | corte de 5 jogos | 1º, z +4,37 | sim |
| amostra | corte de 8 jogos | 1º, z +5,85 | sim |
| amostra | corte de 12 jogos | fica de fora | **não** |
| amostra | sem o melhor jogo dele | 1º, z +4,79 | sim |
| amostra | intervalo de 95% (0.218 a 0.26) contra o 2º | — | sim |
| adversários | só contra times das quartas | 3º, z +0,72 | **não** |
| adversários | ajustado pelo que cada adversário cede na rota | 1º, z +4,39 | sim |
| campeão | sem o campeão mais jogado (Jayce, 2 jogos) | 1º, z +5,06 | sim |
| campeão | acima do que o mesmo campeão rende na rota em 2026 (todas as ligas) | 1º, z +4,76 | sim |
| posição | só contra os top (régua do método) | 1º, z +5,85 | sim |

Fora do Mundial: 96 jogos no CBLOL 2026 com 9,28 CS/min e 22,5% do ouro. O padrão é do time na temporada, não de 10 jogos. Campeões no Mundial: Jayce 2, K'Sante 1, Gnar 1, Kennen 1, Rumble 1, Tristana 1, Aurora 1, Ambessa 1, Renekton 1.

### 3. Jojopyun, o pior início de jogo de um mid

![Jojopyun](worlds2026/3_jojopyun.png)

- Xp de vantagem aos 15: -689 em 8 jogos; o 2º de 2026 é Rookie (Invictus Gaming) (-252). z -4.15.
- Na história da rota: 1º de 99 campanhas (em z da edição). Seguem HongQ (CTBC Flying Oyster) 2025 (-510), Nemesis (Fnatic) 2019 (-165).
- Em número bruto, sem comparar com a edição: 1º; o 2º é HongQ (CTBC Flying Oyster) 2025 (-510).
- Acaso: p 0.0020 sozinho, **0.141 corrigido** pela varredura (não passa).
- Robustez: passa em 9 de 10.

| Teste | Variante | Resultado | Passa |
|---|---|---|:-:|
| amostra | corte de 5 jogos | 1º, z -2,96 | sim |
| amostra | corte de 8 jogos | 1º, z -4,15 | sim |
| amostra | corte de 12 jogos | fica de fora | **não** |
| amostra | sem o melhor jogo dele | 1º, z -3,26 | sim |
| amostra | intervalo de 95% (-1.13e+03 a -300) contra o 2º | — | sim |
| adversários | só contra times das quartas | 1º, z -3,03 | sim |
| adversários | ajustado pelo que cada adversário cede na rota | 1º, z -3,90 | sim |
| campeão | sem o campeão mais jogado (Cassiopeia, 2 jogos) | 1º, z -5,06 | sim |
| campeão | acima do que o mesmo campeão rende na rota em 2026 (todas as ligas) | 1º, z -4,56 | sim |
| posição | só contra os mid (régua do método) | 1º, z -4,15 | sim |

### 4. Oner, o caçador que quase não deu dano

![Oner](worlds2026/4_oner.png)

- Parcela do dano do time: 11,9% em 13 jogos; o 2º de 2026 é Inspired (LYON) (15,9%). z -6.84.
- Na história da rota: 1º de 100 campanhas (em z da edição). Seguem Peanut (Hanwha Life Esports) 2025 (13,1%), Broxah (Fnatic) 2019 (12,1%).
- Em número bruto, sem comparar com a edição: 8º; o recorde é Blank (SK Telecom T1) 2017 (9,5%).
- Acaso: p 0.0050 sozinho, **0.434 corrigido** pela varredura (não passa).
- Robustez: passa em 10 de 10.

| Teste | Variante | Resultado | Passa |
|---|---|---|:-:|
| amostra | corte de 5 jogos | 1º, z -3,69 | sim |
| amostra | corte de 8 jogos | 1º, z -6,84 | sim |
| amostra | corte de 12 jogos | 1º, z -5,68 | sim |
| amostra | sem o melhor jogo dele | 1º, z -6,42 | sim |
| amostra | intervalo de 95% (0.107 a 0.132) contra o 2º | — | sim |
| adversários | só contra times das quartas | 1º, z -5,73 | sim |
| adversários | ajustado pelo que cada adversário cede na rota | 1º, z -3,03 | sim |
| campeão | sem o campeão mais jogado (Lee Sin, 3 jogos) | 1º, z -8,03 | sim |
| campeão | acima do que o mesmo campeão rende na rota em 2026 (todas as ligas) | 1º, z -6,06 | sim |
| posição | só contra os jng (régua do método) | 1º, z -6,84 | sim |

### 5. Keria, o suporte que saía na frente

![Keria](worlds2026/5_keria.png)

- Ouro de vantagem aos 15: +258 em 13 jogos; o 2º de 2026 é Meiko (Invictus Gaming) (+103). z +3.81.
- Na história da rota: 1º de 100 campanhas (em z da edição). Seguem Keria (T1) 2021 (+354), Hang (Top Esports) 2025 (+169).
- Em número bruto, sem comparar com a edição: 11º; o recorde é Lehends (Griffin) 2019 (+493).
- Acaso: p 0.0460 sozinho, **0.998 corrigido** pela varredura (não passa).
- Robustez: passa em 9 de 10.

| Teste | Variante | Resultado | Passa |
|---|---|---|:-:|
| amostra | corte de 5 jogos | 1º, z +3,41 | sim |
| amostra | corte de 8 jogos | 1º, z +3,81 | sim |
| amostra | corte de 12 jogos | 1º, z +3,05 | sim |
| amostra | sem o melhor jogo dele | 1º, z +3,54 | sim |
| amostra | intervalo de 95% (93.9 a 384) contra o 2º | — | **não** |
| adversários | só contra times das quartas | 1º, z +3,23 | sim |
| adversários | ajustado pelo que cada adversário cede na rota | 1º, z +4,42 | sim |
| campeão | sem o campeão mais jogado (Neeko, 2 jogos) | 1º, z +3,44 | sim |
| campeão | acima do que o mesmo campeão rende na rota em 2026 (todas as ligas) | 1º, z +3,78 | sim |
| posição | só contra os sup (régua do método) | 1º, z +3,81 | sim |

## O que não passou

Jogadores com p corrigido abaixo de 0,2 no teste de acaso:

| Jogador | Métrica | Lado | Valor | p | p corrigido |
|---|---|---|--:|--:|--:|
| Zest (LØS) | CS por minuto | alto | 9,79 | 0.0010 | 0.001 |
| Zest (LØS) | parcela do ouro do time | alto | 23,7% | 0.0010 | 0.001 |
| Isles (LYON) | dano por minuto | baixo | 115,77 | 0.0020 | 0.141 |
| Jojopyun (Movistar KOI) | ouro de vantagem aos 15 | baixo | -751 | 0.0020 | 0.141 |
| Jojopyun (Movistar KOI) | XP de vantagem aos 15 | baixo | -689 | 0.0020 | 0.141 |

- **Times**: o mais extremo é LYON (dano por minuto, baixo), p corrigido 0.27.
- **Paradoxo de time**: o maior desvio entre vitórias reais e esperadas pelo ouro aos 15 é da Gen.G (z +1.64); na história chega a +2.67 (Samsung Galaxy 2017).
- **Paradoxo de jogador**: o maior é Keria (T1) (resíduo 2.48 desvios), 9º de 497 campanhas na história.
- **Perfil único**: Oner (T1) é a campanha de caçador mais distante de qualquer outra desde 2016 (vizinho mais próximo: Peanut (Hanwha Life Esports) 2025), mas o acaso produz distância igual ou maior em 35% das vezes (p 0.35).
- **Jogo único**: nenhum jogo de 2026 é o 1º da história em nenhuma métrica (empates em zero não contam). Os mais altos:

  - Knight (Bilibili Gaming) (Yone): dpm baixo = 184.8, 5º de 8670 (recorde: EMENES (Cloud9) 2023 (K'Sante), 104.6).
  - Zeka (Hanwha Life Esports) (Locke): abates alto = 17, 3º de 8670 (recorde: BeryL (Dplus Kia) 2021 (Pyke), 10).
  - Keria (T1) (Yuumi): wcpm baixo = 0.0272, 4º de 8670 (recorde: PvPStejos (Albus NoX Luna) 2016 (Elise), 0.0423).
  - ON (Bilibili Gaming) (Neeko): csd15 alto = 24, 5º de 8670 (recorde: huhi (100 Thieves) 2022 (Seraphine), 137).
  - Duro (Gen.G) (Lulu): csd15 baixo = -24, 5º de 8670 (recorde: Ming (Royal Never Give Up) 2022 (Yuumi), -137).
  - Keria (T1) (Nautilus): torres_pm alto = 230.9, 3º de 7900 (recorde: Knight (Top Esports) 2020 (Jayce), 665.8).
- **Série**: nenhuma série de 2026 é a 1ª da história; a mais alta é Kiin (Gen.G), KDA numa série de 3 jogos, 6º.

## Decisão

Regra acertada: primeiro sobreviver aos testes, depois a distância para o 2º. Ordem do top 5:

1. Rumble: passa no acaso e em todos os testes adaptados.
2. Zest: passa no acaso com folga, cai em 2 testes de robustez (amostra de 10 jogos e só contra as quartas).
3. Jojopyun: cai no corte de 12 (8 jogos) e fica a um passo do acaso.
4. Oner: passa nos 10 testes de robustez, mas não no acaso.
5. Keria: cai no intervalo de reamostragem e no acaso.

Pela regra, só o Rumble venceu. A escolha final é do usuário.
