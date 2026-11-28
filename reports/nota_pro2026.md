# A nota do "Quem carregou?" nas partidas profissionais de 2026

Gerado por `python -m lolflex.nota_pro` (no WSL: `wsl.sh -m lolflex.nota_pro`). Fonte: Oracle's Elixir 2026, 9951 jogos de 44 competições.

## Método

O mesmo do vídeo (`lolflex/score.py`): por rota, regressão logística que prevê a vitória pelas métricas do jogador; nota da partida = 10 × chance de vitória, calculada fora da amostra; nota do jogador = média com 10 partidas "fantasmas" na média geral. Duas notas: a **completa** e a **de rota** (só o começo de jogo contra o rival direto).

Diferenças forçadas pelos dados: o modelo é retreinado nos jogos profissionais (os pesos da solo queue não se aplicam), sem solo kills, maior vantagem de CS e de nível; "dano a objetivos" vira dano a torres. Ninguém pode comparar estes números com as notas do vídeo.

| Rota | Acerto da completa (AUC) | Acerto da de rota (AUC) | Pesos maiores da completa |
|---|--:|--:|---|
| top | 0.98 | 0.68 | kda +3.86, gold_pm_diff +3.27, dmg_share -1.58, cs_pm_diff -1.44 |
| caçador | 0.99 | 0.78 | gold_pm_diff +3.89, kda +3.73, dmg_share -1.54, cs_pm_diff -1.04 |
| meio | 0.98 | 0.74 | gold_pm_diff +3.35, kda +3.13, dmg_share -1.47, cs_pm_diff -1.27 |
| atirador | 0.99 | 0.77 | gold_pm_diff +4.00, kda +2.39, obj_dmg_pm +1.68, dmg_share -1.46 |
| suporte | 0.99 | 0.75 | gold_pm_diff +4.88, kda +1.81, dmg_share -1.49, dmg_pm +1.10 |

Como no vídeo, a nota completa lê o placar: acerta o vencedor quase sempre. A de rota depende menos do resultado.

**Lobby.** A nota compara cada um com quem estava no mesmo jogo. Nota de CBLOL e nota de LCK não estão na mesma régua: o mesmo jogador vale mais contra adversários mais fracos. O Mundial é o único lobby comum.

## Zest

| Recorte | Jogos | Vitórias | Nota completa | Posto entre os tops | Nota de rota | Posto entre os tops |
|---|--:|--:|--:|--:|--:|--:|
| Temporada inteira (todas as ligas) | 125 | 63% | 5,87 | 50º de 191 | 5,46 | 24º de 191 |
| CBLOL | 96 | 65% | 5,77 | 2º de 5 | 5,53 | 1º de 5 |
| Mundial (Main Event) | 10 | 50% | 4,82 | 5º de 9 | 5,01 | 6º de 9 |

Entre todos os 955 jogadores de qualquer rota com 40+ jogos em 2026, a nota completa do Zest é a 221ª.

**Separando do placar.** A nota completa segue a vitória; por isso vale olhar vitórias e derrotas em separado:

- Nas vitórias, nota média 8,82; a dos tops em vitórias é 8,78.
- Nas derrotas, 1,00; a dos tops em derrotas é 1,22.

## Mundial: o único lobby comum

Tops do Main Event com 8+ jogos, nota completa (ordem) e de rota:

| Top | Time | | Jogos | Vitórias | Nota | Nota de rota |
|---|---|---|--:|--:|--:|--:|
| Bin | Bilibili Gaming | Mundial | 19 | 74% | 6,55 | 5,19 |
| Kiin | Gen.G | Mundial | 15 | 73% | 6,14 | 5,33 |
| 369 | Top Esports | Mundial | 10 | 50% | 5,07 | 5,08 |
| Doran | T1 | Mundial | 13 | 62% | 5,02 | 4,55 |
| **Zest** | LØS | Mundial | 10 | 50% | 4,82 | 5,01 |
| TheShy | Invictus Gaming | Mundial | 13 | 54% | 4,65 | 4,89 |
| Canna | Karmine Corp | Mundial | 11 | 55% | 4,55 | 5,35 |
| Dhokla | LYON | Mundial | 14 | 43% | 3,94 | 4,62 |
| Myrwn | Movistar KOI | Mundial | 8 | 25% | 3,64 | 5,19 |

Ordem pela nota de rota:

1. Canna (5,35), 2. Kiin (5,33), 3. Bin (5,19), 4. Myrwn (5,19), 5. 369 (5,08), 6. Zest (5,01), 7. TheShy (4,89), 8. Dhokla (4,62), 9. Doran (4,55)

Entre os 45 jogadores do Main Event com 8+ jogos, de qualquer rota: 25º na nota completa e 27º na de rota.

## Temporada: os tops com mais nota em 2026

Tops com 40+ jogos em todas as ligas. Lembrete: cada nota é contra o próprio lobby.

| Top | Time | Liga | Jogos | Vitórias | Nota | Nota de rota |
|---|---|---|--:|--:|--:|--:|
| Chan | Partizan Sangal | EBL | 51 | 84% | 7,83 | 6,12 |
| Midir | T1 Esports Academy Rookies | LAS | 73 | 77% | 7,37 | 5,25 |
| APP | HMBLE | LIT | 68 | 76% | 7,32 | 6,16 |
| Kryze | Solary | LFL | 132 | 72% | 7,11 | 5,36 |
| SLT | Nightbirds | HM | 89 | 75% | 7,04 | 5,87 |
| Carlsen | Galions | LFL | 144 | 71% | 6,95 | 5,19 |
| Robocop | CITA Kaizen | HM | 65 | 75% | 6,93 | 5,37 |
| Steller | MVK Esports Academy | VCS | 56 | 73% | 6,86 | 5,74 |
| NuQ | Frites Esports Club | ROL | 70 | 74% | 6,80 | 5,95 |
| Koala | Karmine Corp Blue Stars | NL | 45 | 76% | 6,78 | 5,22 |
| Jauny | SDM Tigres | LRN | 69 | 65% | 6,75 | 5,32 |
| Maged | Anubis Gaming | AL | 65 | 77% | 6,73 | 5,10 |

Ligas principais, melhor top de cada uma pela nota completa:

| Top | Time | Liga | Jogos | Vitórias | Nota | Nota de rota |
|---|---|---|--:|--:|--:|--:|
| Kiin | Gen.G | LCK | 143 | 73% | 6,71 | 5,49 |
| Bin | Bilibili Gaming | LPL | 166 | 71% | 6,72 | 5,25 |
| Canna | Karmine Corp | LEC | 160 | 64% | 6,10 | 5,23 |
| Morgan | Team Liquid | LCS | 108 | 63% | 6,11 | 5,49 |
| **Zest** | LØS | CBLOL | 125 | 63% | 5,87 | 5,46 |
| Pun | Team Secret Whales | LCP | 113 | 66% | 6,05 | 5,27 |

## CBLOL 2026

Todos com 40+ jogos no CBLOL, as 10 maiores notas completas:

| Jogador | Time | | Jogos | Vitórias | Nota | Nota de rota |
|---|---|---|--:|--:|--:|--:|
| Tatu (caçador) | FURIA | CBLOL | 79 | 70% | 6,89 | 5,63 |
| JoJo (suporte) | FURIA | CBLOL | 85 | 66% | 6,53 | 5,24 |
| Ayu (atirador) | FURIA | CBLOL | 85 | 66% | 6,25 | 5,40 |
| Guigo (top) | FURIA | CBLOL | 85 | 66% | 6,21 | 4,92 |
| Ackerman (suporte) | LØS | CBLOL | 96 | 65% | 6,16 | 5,68 |
| Tutsz (meio) | FURIA | CBLOL | 85 | 66% | 6,08 | 5,28 |
| Feisty (meio) | LØS | CBLOL | 96 | 65% | 6,02 | 5,75 |
| Duduhh (atirador) | LØS | CBLOL | 96 | 65% | 5,93 | 5,11 |
| Kaze (meio) | RED Canids | CBLOL | 46 | 59% | 5,92 | 4,98 |
| Curse (caçador) | LØS | CBLOL | 67 | 70% | 5,87 | 5,07 |

Zest: 11º de 29 no CBLOL entre todas as rotas.
