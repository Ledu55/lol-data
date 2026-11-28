# Zest: o CBLOL perdeu o melhor top da sua história?

Gerado por `python -m lolflex.zest relatorio` (no WSL: `wsl.sh -m lolflex.zest relatorio`). Fonte: Oracle's Elixir, com o Zest filtrado pelo `playerid` (houve outro "Zest" em 2016-2018). Liga brasileira: CBLOL de 2016 a 2024 e em 2026; LTA Sul em 2025, que teve também times latinos. CBLOL 2026 inclui Copa, splits e mata-mata.

## Resumo

- Entre 98 temporadas de tops na liga brasileira desde 2016 (20+ jogos), o Zest 2026 tem a **2ª maior nota composta**. À frente, só Wizer 2019 (KaBuM! Esports), com 25 jogos; o Zest fez a dele em 96.
- Sorteando os jogos dele com reposição, fica em 1º em 4% das vezes e entre 2º e 3º em 90%.
- Em número bruto, sem comparar com a temporada, tem o maior dano por minuto, o maior CS por minuto e o maior dano em torres de um top na história da liga.
- O ouro alto é dele, não só da LØS: desde 2023 foi o top com a maior parcela do ouro da liga em 6 de 8 competições com 10+ jogos, em 5 times diferentes, e nunca ficou abaixo de 3º.
- A LØS dava ao top 2,4 pontos percentuais de ouro a mais que a média dos outros times, tirando do caçador e do meio. E dependia do top para vencer um pouco mais que a maioria (2ª de 8, colada em Leviatan e Vivo Keyd), mas vencia mais que os outros times com o top na frente e também com ele atrás.
- No Mundial, as 5 vitórias da LØS no Main Event são o recorde de um time brasileiro desde 2016 (o máximo anterior era 2). O Zest foi o top brasileiro com a melhor nota no Main Event (ver ressalva de amostra).

## 1. Contra os tops do CBLOL

Nota composta = média dos desvios contra os outros tops do mesmo ano em ouro de vantagem aos 15, XP de vantagem aos 15, CS de vantagem aos 15, KDA, dano por minuto, parcela do dano. Fixada antes de ver os resultados.

![nota composta](zest/1_cblol_composto.png)

| # | Top | Ano | Time | Jogos | Vitórias | Nota |
|--:|---|--:|---|--:|--:|--:|
| 1 | Wizer | 2019 | KaBuM! Esports | 25 | 17 | 3,27 |
| 2 | **Zest** | 2026 | LØS | 96 | 62 | 2,71 |
| 3 | Parang | 2020 | KaBuM! Esports | 27 | 17 | 2,31 |
| 4 | Parang | 2022 | KaBuM! Esports | 53 | 32 | 1,80 |
| 5 | fNb | 2024 | RED Canids | 64 | 39 | 1,35 |
| 6 | fNb | 2021 | Vorax Liberty | 48 | 30 | 1,34 |
| 7 | SkyBart | 2016 | Operation Kino e-Sports | 39 | 18 | 1,32 |
| 8 | Parang | 2021 | Flamengo MDL | 44 | 27 | 1,32 |
| 9 | Yang | 2018 | Vivo Keyd | 52 | 29 | 1,29 |
| 10 | Guigo | 2024 | Vivo Keyd Stars | 71 | 45 | 1,26 |

Sensibilidade ao corte de jogos:

- 20+ jogos: Zest 2º de 98; 1º é Wizer 2019.
- 40+ jogos: Zest 1º de 53.
- 60+ jogos: Zest 1º de 11.

Métrica a métrica (posto entre as temporadas, contra a própria temporada e em número bruto):

| Métrica | Zest 2026 | Desvios | Posto relativo | Posto bruto |
|---|--:|--:|--:|--:|
| ouro de vantagem aos 15 | +566 | +2,59 | 3º | 3º |
| XP de vantagem aos 15 | +430 | +2,52 | 4º | 2º |
| CS de vantagem aos 15 | 14,59 | +2,83 | 2º | 3º |
| KDA | 3,33 | +1,01 | 17º | 24º |
| dano por minuto | 727 | +3,46 | 2º | 1º |
| parcela do dano | 26,0% | +3,86 | 1º | 10º |
| parcela do ouro | 22,5% | +2,04 | 8º | 46º |
| CS por minuto | 9,28 | +2,01 | 9º | 1º |
| participação em abates | 56,2% | +0,91 | 23º | 68º |
| mortes por jogo | 2,62 | -0,68 | 28º | 35º |
| dano recebido por minuto | 839 | -0,24 | 56º | 20º |
| dano em torres por minuto | 361 | +2,26 | 4º | 1º |
| visão por minuto | 1,28 | -0,26 | 60º | 7º |

Posto de 98. Em mortes, 1º é quem morre menos.

![dano por minuto](zest/2_cblol_dpm.png)

![CS por minuto](zest/3_cblol_cspm.png)

O ponto fraco: KDA e participação em abates ficam no meio da tabela. É um top de rota e de dano, não de luta em grupo.

## 2. Ele mesmo, de 2022 a 2026

Cada temporada contra os tops da mesma liga no mesmo ano (10+ jogos). Ligas de níveis diferentes: o posto mostra domínio dentro da liga, não força absoluta.

![carreira](zest/4_carreira_ouro.png)

| Ano | Liga | Time | Jogos | Vitórias | Posto na nota | Posto no ouro | Ouro | CS/min | Ouro aos 15 |
|--:|---|---|--:|--:|--:|--:|--:|--:|--:|
| 2021 | KeSPA Cup | Gen.G Global Academy | 3 | 1 | 3º de 3 | 2º | 23,0% | 6,62 | -677 |
| 2022 | LCK | Gen.G | 2 | 2 | 5º de 13 | 12º | 20,6% | 9,38 | -769 |
| 2022 | LCKC | Gen.G Global Academy | 72 | 39 | 5º de 11 | 5º | 23,3% | 8,58 | +66 |
| 2023 | LCKC | Gen.G Global Academy | 64 | 22 | 5º de 15 | 1º | 24,4% | 8,77 | +238 |
| 2024 | EM | Dark Passage | 14 | 6 | 1º de 31 | 1º | 24,7% | 8,96 | +787 |
| 2024 | TCL | Dark Passage | 33 | 19 | 2º de 15 | 3º | 23,2% | 8,56 | +545 |
| 2025 | EM | Bushido Wildcats | 9 | 4 | 1º de 30 | 1º | 24,8% | 8,71 | +732 |
| 2025 | LFL | GameWard | 20 | 6 | 1º de 12 | 1º | 23,7% | 8,14 | +3 |
| 2025 | TCL | Bushido Wildcats | 27 | 18 | 1º de 15 | 2º | 23,4% | 8,57 | +508 |
| 2026 | CBLOL | LØS | 96 | 62 | 1º de 15 | 1º | 22,5% | 9,28 | +566 |
| 2026 | EWC | LØS | 19 | 12 | 2º de 17 | 1º | 23,5% | 8,97 | +368 |
| 2026 | WLDs | LØS | 10 | 5 | 2º de 10 | 1º | 23,7% | 9,79 | +201 |

KeSPA Cup 2021 e LCK 2022 (2 jogos como reserva da Gen.G) são amostras mínimas.

## 3. Jogador ou sistema?

Divisão do ouro no CBLOL 2026, LØS contra a média dos outros times:

| | top | caçador | meio | atirador | suporte |
|---|--:|--:|--:|--:|--:|
| LØS | 22,5% | 18,8% | 20,5% | 27,4% | 10,8% |
| média da liga | 20,2% | 20,5% | 21,8% | 27,1% | 10,4% |

- Ouro do top por time: LØS 22,5%, LOUD 22,2%; o resto entre 18,4% e 21,5%.
- Dependência do top: quanto a chance de vencer sobe a cada mil de ouro de vantagem do top aos 15 (logística por time, 30+ jogos). LØS 0,63, 2ª maior de 8; vai de 0,22 (LOUD) a 1,19 (paiN Gaming). Com cerca de 90 jogos por time, diferenças como 0,61 e 0,63 não se distinguem: só a paiN se destaca.
- A LØS venceu 71% dos jogos com o Zest na frente aos 15 (72) e 46% com ele atrás (24). Nos outros times: 60% e 36%. A LØS vencia mais nos dois casos: era um time forte, não um time de um homem só.
- Leitura: o volume de ouro é um traço dele (repete em 5 times).A LØS escolheu alimentar esse traço, e o top dela devolvia em dano o ouro que recebia (o maior dano por minuto de um top na história da liga). O resultado do top pesava na LØS um pouco mais que na média, mas a LØS também vencia quase metade dos jogos com ele atrás aos 15.

## 4. No Mundial

![Mundial](zest/5_mundial_br.png)

| Ano | Time | Top | Play-in (vitórias/jogos) | Main Event |
|--:|---|---|--:|--:|
| 2016 | INTZ | Yang | — | 1/6 |
| 2017 | Team oNe eSports | VVvert | 3/9 | — |
| 2018 | KaBuM! Esports | Zantins | 1/5 | — |
| 2019 | Flamengo MDL | Robo | 1/5 | — |
| 2020 | INTZ | Tay | 1/5 | — |
| 2021 | RED Canids | Guigo | 3/9 | — |
| 2022 | LOUD | Robo | 4/10 | — |
| 2023 | LOUD | Robo | 2/6 | — |
| 2024 | paiN Gaming | Wizer | 5/8 | 0/4 |
| 2025 | Vivo Keyd Stars | Boal | — | 2/7 |
| 2026 | FURIA | Guigo | 4/11 | — |
| 2026 | LØS | Zest | — | 5/10 |

Tops brasileiros no Main Event, contra os tops do mesmo Main Event (3+ jogos):

| Ano | Top | Time | Jogos | Nota | Ouro (desvios) | CS/min (desvios) |
|--:|---|---|--:|--:|--:|--:|
| 2026 | Zest | LØS | 10 | +1,22 | +4,72 | +3,74 |
| 2025 | Boal | Vivo Keyd Stars | 7 | -0,05 | -0,74 | -0,55 |
| 2016 | Yang | INTZ | 6 | -0,07 | +2,07 | +0,49 |
| 2024 | Wizer | paiN Gaming | 4 | -0,96 | +1,67 | +0,94 |

Ressalvas: só 4 tops brasileiros têm 3+ jogos de Main Event; o Mundial de 2026 está em `reports/worlds2026.md` (Zest passa no teste de acaso, mas tem 10 jogos e fica em 3º contra os times das quartas). Antes de 2016 não há dados aqui.

## 5. LØS no mata-mata do CBLOL 2026

| Fase | Dia | Adversário | Placar |
|---|---|---|--:|
| Split 1 | 2026-05-10 | Fluxo W7M | 2-3 |
| Split 1 | 2026-05-23 | Vivo Keyd Stars | 3-0 |
| Split 1 | 2026-05-25 | LOUD | 3-2 |
| Split 1 | 2026-05-30 | Fluxo W7M | 3-2 |
| Split 1 | 2026-05-31 | RED Canids | 3-0 |
| Split 1 | 2026-06-06 | FURIA | 1-3 |
| Split 2 | 2026-09-12 | FURIA | 3-1 |
| Split 2 | 2026-09-27 | LOUD | 3-2 |
| Split 2 | 2026-10-10 | FURIA | 3-2 |

## Fatos de fora dos dados (conferir antes de gravar)

- Zest é Kim Dong-min, coreano. Contrato com a LØS até 16/11/2026; liberado para negociar em 7/11.
- Acordo com a NAVI para a LEC 2027 noticiado pela Sheep Esports em 13/11, contrato de um ano; FlyQuest também interessada. Até a busca de 27/11, fontes divergem se é oficial.
- Howling apontado como substituto na LØS, sem anúncio.

Fontes: [Sheep Esports](https://www.sheepesports.com/en/articles/sources-zest-set-to-join-natus-vincere-for-lec-2027/en), [Strafe](https://www.strafe.com/news/read/cblol-2026-champion-zest-reportedly-agrees-to-join-navi-for-lec-2027/), [Mais Esports](https://maisesports.com.br/cblol-2026-los-ja-tem-sul-coreano-na-mira-para-substituir-zest-diz-site), [Leaguepedia](https://lol.fandom.com/wiki/Zest_(Kim_Dong-min)), [Quenty](https://quenty.com.br/resumo/14-novembro-2026/zest-deixou-a-los-para-jogar-na-navi-na-lec-2027-o-que-se-sabe-sobre-o-rumor).
