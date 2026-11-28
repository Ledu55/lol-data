# Campeões que só funcionam na solo queue

Solo: 12,960 partidas da fila 420 (Master+ BR, patches 16.19–16.21), 171 campeões com ≥150 partidas. Pro: 1,630 jogos de 31 ligas do Oracle's Elixir nos patches 16.17, 16.18, 16.19, 16.20 (9,857 no ano inteiro). Gerado por `python -m lolflex.solopro`.

## 1. Força na solo × presença no pro

- Vitória ajustada na solo explica **3.9%** da presença no pro (R²); a inclinação é negativa (-3.37, p = 0.009; Spearman -0.15). No ano inteiro, 6.0%.
- A popularidade na solo (taxa de escolha) explica 4.2%.

## 2. A conta do ruído

- Margem de 95% de uma taxa de vitória: ±9.8% com 100 partidas, ±3.1% com 1000.
- Dispersão entre campeões: observada 2.67%, ruído 2.17%, verdadeira 1.56%. O ruído é 66% da variância observada.
- Especialistas (≥5 partidas e ≥50% das partidas do jogador no campeão): 13.3% das escolhas; correlação da vitória com e sem eles: 0.92.

## 3. Os dois cantos

Só na solo: vitória ajustada no quartil de cima (≥50.6%) e presença abaixo da mediana (4.2%). Só no pro: presença no quartil de cima e vitória no de baixo.

| canto | campeão | rota | partidas solo | vitória solo (±IC) | ajustada | presença pro | escolhas pro (janela / ano) |
|:--|:--|:--|--:|--:|--:|--:|--:|
| só solo | Thresh | UTILITY | 1710 | 53.9% ±2.4% | 52.4% | 4.1% | 53 / 241 |
| só solo | Sona | UTILITY | 1044 | 53.1% ±3.0% | 51.5% | 0.2% | 2 / 17 |
| só solo | Rek'Sai | JUNGLE | 235 | 57.9% ±6.3% | 51.5% | 0.2% | 4 / 168 |
| só solo | Xerath | MIDDLE | 666 | 53.8% ±3.8% | 51.5% | 0.8% | 4 / 61 |
| só solo | Udyr | JUNGLE | 625 | 53.8% ±3.9% | 51.4% | 0.6% | 4 / 31 |
| só solo | Quinn | JUNGLE | 771 | 53.2% ±3.5% | 51.4% | 0.0% | 0 / 6 |
| só solo | Talon | JUNGLE | 1304 | 52.2% ±2.7% | 51.2% | 0.2% | 2 / 10 |
| só solo | Fiora | TOP | 699 | 52.9% ±3.7% | 51.2% | 3.0% | 23 / 94 |
| só solo | Kog'Maw | BOTTOM | 539 | 53.4% ±4.2% | 51.2% | 1.2% | 16 / 105 |
| só solo | Ekko | JUNGLE | 1480 | 52.0% ±2.5% | 51.2% | 1.1% | 7 / 31 |
| só solo | Darius | TOP | 861 | 52.3% ±3.3% | 51.0% | 1.4% | 11 / 63 |
| só solo | Twitch | BOTTOM | 748 | 52.4% ±3.6% | 51.0% | 0.2% | 4 / 12 |
| só solo | Master Yi | JUNGLE | 784 | 52.3% ±3.5% | 51.0% | 0.2% | 0 / 5 |
| só solo | Nunu & Willump | JUNGLE | 234 | 55.1% ±6.4% | 51.0% | 0.9% | 0 / 13 |
| só solo | Urgot | TOP | 278 | 54.3% ±5.9% | 50.9% | 0.3% | 0 / 28 |
| só solo | Zyra | UTILITY | 363 | 52.9% ±5.1% | 50.8% | 0.9% | 8 / 80 |
| só solo | Kayn | JUNGLE | 1475 | 51.3% ±2.6% | 50.7% | 0.4% | 3 / 12 |
| só solo | Janna | UTILITY | 1290 | 51.3% ±2.7% | 50.7% | 0.0% | 0 / 11 |
| só solo | Fiddlesticks | JUNGLE | 292 | 53.1% ±5.7% | 50.7% | 0.1% | 1 / 8 |
| só solo | Zilean | UTILITY | 565 | 51.9% ±4.1% | 50.7% | 0.9% | 4 / 15 |
| só solo | Kled | TOP | 216 | 53.7% ±6.6% | 50.6% | 3.5% | 30 / 111 |
| só pro | Cassiopeia | MIDDLE | 304 | 43.1% ±5.6% | 48.4% | 69.3% | 218 / 1132 |
| só pro | Lee Sin | JUNGLE | 1699 | 48.3% ±2.4% | 49.0% | 48.8% | 325 / 1308 |
| só pro | Lucian | BOTTOM | 1328 | 48.3% ±2.7% | 49.1% | 47.7% | 348 / 1433 |
| só pro | Ezreal | BOTTOM | 1768 | 46.7% ±2.3% | 47.9% | 42.5% | 340 / 2567 |
| só pro | Akali | MIDDLE | 1242 | 47.7% ±2.8% | 48.8% | 39.7% | 188 / 1062 |
| só pro | Caitlyn | BOTTOM | 1722 | 46.8% ±2.4% | 48.0% | 37.7% | 260 / 1305 |
| só pro | K'Sante | TOP | 542 | 44.5% ±4.2% | 48.1% | 33.4% | 357 / 2067 |
| só pro | Karma | UTILITY | 1649 | 48.5% ±2.4% | 49.1% | 32.1% | 260 / 1510 |
| só pro | Wukong | JUNGLE | 944 | 47.8% ±3.2% | 48.9% | 32.0% | 308 / 1886 |
| só pro | Bard | UTILITY | 759 | 46.6% ±3.5% | 48.6% | 31.8% | 256 / 1773 |
| só pro | Ambessa | TOP | 598 | 45.0% ±4.0% | 48.1% | 29.9% | 320 / 2012 |
| só pro | Naafiri | JUNGLE | 545 | 45.7% ±4.2% | 48.5% | 23.5% | 192 / 1078 |
| só pro | Milio | UTILITY | 1385 | 48.1% ±2.6% | 48.9% | 23.1% | 343 / 1153 |

## 4. Teste do grupo (flex)

Vitória contra time sem grupo × contra time com grupo de 3+ (5,868 partidas de flex).

| conjunto | contra solto | contra organizado | queda (±IC) |
|:--|--:|--:|--:|
| so_solo | 55.5% (n=2630) | 47.9% (n=2509) | 7.5 p.p. ±2.7 |
| so_pro | 54.7% (n=2320) | 45.1% (n=2278) | 9.6 p.p. ±2.9 |
| resto | 54.6% (n=19011) | 46.0% (n=17515) | 8.6 p.p. ±1.0 |
| todos | 54.7% (n=23961) | 46.1% (n=22302) | 8.6 p.p. ±0.9 |

Queda dos só-solo menos a do resto: -1.1 p.p. ±2.9.

## 5. O relógio

Duração média: solo 28.4 min, pro 30.3 min.

| conjunto | menos de 25 min | 25 a 32 min | 32 min ou mais |
|:--|--:|--:|--:|
| partidas solo | 27.6% | 46.4% | 26.0% |
| partidas pro | 18.0% | 47.7% | 34.2% |
| vitória so_solo | 53.4% | 52.4% | 52.6% |
| vitória so_pro | 48.9% | 46.6% | 46.7% |
| vitória resto | 49.6% | 50.1% | 50.0% |

## 6. Todos os elos

Partidas de `python -m lolflex.elos` (solo, todos os elos, patches 16.21 (936), 16.22 (2350), 16.23 (4315)). Campeões com ≥80 partidas na faixa. Correlação entre a vitória ajustada na faixa e a presença no pro.

| faixa | partidas | campeões | r | R² | p | ruído | vitória só-solo | vitória só-pro |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| Ferro e Bronze | 1,572 | 67 | -0.06 | 0.4% | 0.620 | 88% | 50.3% | 49.6% |
| Prata e Ouro | 1,518 | 72 | -0.08 | 0.6% | 0.509 | 90% | 50.9% | 51.3% |
| Platina e Esmeralda | 1,661 | 85 | -0.10 | 1.0% | 0.370 | 88% | 50.6% | 47.8% |
| Diamante | 1,324 | 66 | -0.00 | 0.0% | 1.000 | 100% | 51.3% | 46.9% |
| Mestre+ | 1,526 | 80 | -0.03 | 0.1% | 0.773 | 81% | 49.3% | 47.4% |

Quem melhora com o elo aparece mais no pro? r = +0.18 (p = 0.387, Spearman +0.24, 24 campeões com ≥80 partidas em todas as faixas).

| | campeão | Ferro e Bronze | Prata e Ouro | Platina e Esmeralda | Diamante | Mestre+ | por faixa |
|:--|:--|--:|--:|--:|--:|--:|--:|
| sobe | Locke | 49.8% | 50.0% | 50.3% | 50.1% | 50.2% | +0.09 p.p. |
| sobe | Ashe | 50.5% | 50.0% | 49.8% | 50.1% | 50.5% | +0.01 p.p. |
| sobe | Pantheon | 50.2% | 49.8% | 49.3% | 50.1% | 50.0% | -0.01 p.p. |
| sobe | Yunara | 50.9% | 50.2% | 50.7% | 50.1% | 50.7% | -0.06 p.p. |
| sobe | Sylas | 51.1% | 49.8% | 49.2% | 50.1% | 50.4% | -0.10 p.p. |
| sobe | Akali | 51.3% | 50.3% | 49.7% | 50.1% | 50.8% | -0.12 p.p. |
| sobe | Kai'Sa | 50.6% | 50.1% | 49.4% | 50.1% | 50.0% | -0.12 p.p. |
| sobe | Yasuo | 50.7% | 50.4% | 49.5% | 50.1% | 50.3% | -0.12 p.p. |
| sobe | Jinx | 51.2% | 49.7% | 49.8% | 50.1% | 50.4% | -0.13 p.p. |
| sobe | Yone | 51.1% | 50.5% | 49.6% | 50.1% | 50.3% | -0.19 p.p. |
| desce | Lux | 52.0% | 50.7% | 49.7% | 50.1% | 48.6% | -0.75 p.p. |
| desce | Seraphine | 52.3% | 49.9% | 49.8% | 50.1% | 49.0% | -0.63 p.p. |
| desce | Malphite | 51.5% | 50.8% | 49.8% | 50.1% | 48.9% | -0.59 p.p. |
| desce | Caitlyn | 51.3% | 50.7% | 48.1% | 50.1% | 49.1% | -0.51 p.p. |
| desce | Kayn | 51.4% | 51.2% | 50.3% | 50.1% | 49.5% | -0.49 p.p. |
| desce | Ekko | 51.4% | 49.9% | 49.7% | 50.1% | 49.0% | -0.46 p.p. |
| desce | Ezreal | 50.8% | 49.1% | 48.2% | 50.1% | 48.3% | -0.41 p.p. |
| desce | Jhin | 51.5% | 49.7% | 49.2% | 50.1% | 49.3% | -0.41 p.p. |
| desce | Twitch | 51.1% | 49.6% | 49.7% | 50.1% | 49.0% | -0.35 p.p. |
| desce | Jax | 50.3% | 50.6% | 49.6% | 50.1% | 49.0% | -0.32 p.p. |

## 7. O que o pro valoriza

Campeões com ≥20 escolhas no pro. Janela 16.17, 16.18, 16.19, 16.20 (1,630 jogos) e ano inteiro (9,857).

| teste | janela | ano |
|:--|:--|:--|
| Flexível (≥2 rotas com ≥10%): presença média flex × uma rota | 10.2% × 21.4% (20 de 101 flex; dif -11.1 p.p. ±4.6) | 8.6% × 15.8% (49 de 148 flex; dif -7.2 p.p. ±4.4) |
| Escolhas fora da rota principal × presença | r = -0.26 (R² 6.6%, p = 0.010, 101 campeões) | r = -0.28 (R² 8.1%, p = 0.000, 148 campeões) |
| Vitória na solo × banimento no pro | r = -0.21 (R² 4.3%, p = 0.006, 171 campeões) | r = -0.27 (R² 7.2%, p = 0.000, 171 campeões) |
| Vitória na solo × escolha no pro | r = -0.15 (R² 2.1%, p = 0.056, 171 campeões) | r = -0.18 (R² 3.3%, p = 0.017, 171 campeões) |
| Parte da presença que é banimento: só-solo / só-pro / todos | 46.8% / 53.6% / 49.7% | 47.2% / 51.3% / 49.7% |
| Ruído na vitória do pro | 66% | 56% |
| Vitória no pro (ajustada) × presença no pro | r = +0.01 (R² 0.0%, p = 0.950, 101 campeões) | r = +0.16 (R² 2.7%, p = 0.046, 148 campeões) |
| Vitória no pro × vitória na solo | r = +0.25 (R² 6.4%, p = 0.010, 101 campeões) | r = +0.08 (R² 0.7%, p = 0.328, 147 campeões) |
| Escolhido na 1ª rodada do time (1ª a 3ª escolha) × presença | r = +0.79 (R² 62.7%, p = 0.000, 101 campeões) | r = +0.73 (R² 53.0%, p = 0.000, 148 campeões) |
| Modelo com as quatro medidas juntas: R² | 62.7% | 54.5% |

Na média, 60% das escolhas são da 1ª rodada (3 de 5). Ser escolhido cedo é parte do que "prioridade" quer dizer: o teste mostra que presença é prioridade de draft, não explica de onde ela vem.

Mais banidos na janela: Nocturne (1068 bans, 163 escolhas, solo 49.4%), Cassiopeia (912 bans, 218 escolhas, solo 48.4%), Vi (781 bans, 275 escolhas, solo 49.9%), Jarvan IV (511 bans, 369 escolhas, solo 49.6%), Syndra (488 bans, 381 escolhas, solo 50.7%), Olaf (486 bans, 274 escolhas, solo 51.3%), Orianna (485 bans, 337 escolhas, solo 49.4%), Lee Sin (470 bans, 325 escolhas, solo 49.0%), Akali (459 bans, 188 escolhas, solo 48.8%), Lucian (430 bans, 348 escolhas, solo 49.1%).

## 8. O ciclo de balanceamento

Notas de patch oficiais de 2026 (357 mudanças de campeão, `python -m lolflex.patches`). Presença no pro num patch × mudança no patch seguinte: 3,114 casos campeão × patch em 18 transições (119 nerfs, 123 buffs).

| presença no pro no patch anterior | casos | nerf no seguinte | buff no seguinte |
|:--|--:|--:|--:|
| 0% | 358 | 1.4% | 3.1% |
| até 5% | 1,417 | 3.0% | 4.7% |
| 5 a 20% | 658 | 2.3% | 4.7% |
| 20 a 50% | 530 | 6.4% | 2.3% |
| 50 a 80% | 139 | 12.9% | 1.4% |
| 80% ou mais | 12 | 41.7% | 0.0% |

- Regressão logística: presença → nerf, coef. +3.31 (p = 1.1e-16); → buff, -2.48 (p = 0.0018). Com a vitória no pro junto (1,524 casos com ≥10 escolhas): presença +3.89 (p = 1.1e-12), vitória no pro -1.80 (p = 0.24).
- 18 de 153 nerfs citam o pro, o competitivo ou a elite no texto da Riot.
- Nerfs até 16.19 × vitória na solo de outubro: r = -0.25 (p = 0.001, 171 campeões). Só os nerfs com presença ≥20% no pro: r = -0.18 (p = 0.018, 171 campeões).
- Presença no ano × vitória na solo: inclinação -0.0156 (p = 0.001); com os nerfs no modelo, -0.0118 (p = 0.017). Cada nerf: -0.20 p.p. (p = 0.011).
- Nerfs no ano por campeão: só-solo 0.38 (0.00 com presença ≥20%), só-pro 1.08 (0.77), todos 0.75.

Textos da Riot que citam o pro:

- 16.3 Vi (buff): "Vi certainly does not stand for victory anywhere but pro play. We'd like to make her much more successful for the average League player without indexing too hard into her strengths in tightly coordinated environments, which means we're aiming to play up her self-sufficiency and long-term brawling."
- 16.4 Rumble (nerf): "Rumble is not in pro jail. I repeat, Rumble is not in pro jail! After fixing a long-standing bug that substantially reduced his damage when played on the red team and associated follow-up, he's just a very strong champion at almost all levels of play once players get over his steep learning curve. As a result, we're looking to bring him to a more appropriate power level so we're making him more susceptible to aggressive laners and worse at simply equalizing away poor wave states."
- 16.4 Samira (buff): "Samira is already a solid performer every way we can measure it, so this change isn't meant to be a significant buff. Instead, this change is more an acknowledgement that Bloodthirster should be competitive with Endless Hunger and shouldn't heal her for less just due to some rules text."
- 16.5 Varus (nerf): "Oh, Varus. Look, canonically you’re kinda three people at once, so having three times the balance changes of other champions is only fair, right? We’re nerfing Varus’s lethality build as it’s the most pro-dominant ADC in the current patch. However, because on-hit Varus in bot lane is weak, we’re compensating AD on-hit Varus to keep that build afloat."
- 16.6 Pyke (nerf): "Pyke has often toed the line around being strong enough to be worth playing in most skill brackets and being overbearing in Elite levels of play. Recently, he's crossed that line and is due for a power reduction. We want to keep his ability to strongly punish squishy lanes and deal tons of damage at the drop of a hat, so for this patch's nerf we're making him more easily counter-attacked when he makes a mistake or gets caught by a well-placed engage."
- 16.9 Taliyah (buff): "Taliyah is in the same spot as Gragas (RIP Phase Rush), except she was also taken down a notch from the pro mid meta in her last nerf. We don't expect her to be able to utilize the changes as well as a lot of her competition, so we're walking back our last hit to her, while also making sure she doesn't approach sub-2:30 clears."
- 16.10 Ashe (nerf): "As one of our premier utility ADCs, Ashe is pumping out a bit too much damage. We’re giving her a minor nerf to her Q damage so she can’t have the best of both worlds."
- 16.11 Quinn (buff): "Quinngle (or Qungle [Kwun-gle]?) has been pretty popular and fun, even in a weak state. We know a lot of you will pick up more tricks and mastery over time, so for now we're just making sure her clear speed is more competitive without changing burst or dueling. This should help our trusty ranger more regularly undertake dangerous missions deep in enemy territory, whether she's looking for camps or champs."
- 16.12 Orianna (nerf): "Often called League's "perfect champ," Orianna in recent years has been doing it all and more: dominating lane, protecting allies, and outputting extremely reliable damage in teamfights. As the highest pro priority in recent patches, we feel like too much of her power is in early lane dominance. She should still show up - just more situationally and for 3k elo shockwaves rather than early game bullying."
- 16.13 Cassiopeia (nerf): "Cassiopeia has risen to the top of pro play presence, even before our 26.12 nerfs to her major competition. We would like to preserve some of her unique strengths, like her rewarding laning and slippery speed, but she should have a less gigantic health bar for when opponents actually lock her down!"
- 16.13 Sion (nerf): "Sion has been resilient in both solo queue and pro play for a long time, so we're weakening some of his reliable early lane power and resource access without decimating his core tank fantasy."
- 16.15 Naafiri (nerf): "Naafiri remains a hot topic in the meta, both for solo queue and pro play. While we are quite happy with how many people have taken her up since her rework, she’s still on the strong end, especially when she really gets the ball rolling with back-to-back-to-back ultimates."
- 16.18 Cassiopeia (nerf): "Cassio has always scaled with skill, but this year has propelled her to new heights of pro play dominance despite being weaker for average players. These adjustments should tap down her laning power, especially in pro where defensive purchases are valued more than raw AP, while giving her back some scaling power. It will still be critical to use empowered E's, but raising her floor lets us be a bit more flexible with tuning."
- 16.18 Syndra (nerf): "Our MSI changes were effective at pulling her to the forefront of pro play for the first time in years, but unfortunately she's too performant in specific solo queue settings. Our data shows that W damage is a meaningfully larger share of damage in the tiers where she's stronger than desired, so this should help tap her down while still preserving her core fantasies. Her passive is also now better breakpointed to increase reliance on Lost Chapter in early-mid levels, nerfing her higher winrate builds that make do with less mana investment."
- 16.18 Zeri (nerf): "Zeri has been slowly climbing in winrate with the recent Runaan's Hurricane and Yun Tal Wildarrows buffs. She now sits very high in winrate compared to her historical resting, which is worrying for a champ that is so skill intensive. As she has also begun showing up in pro, we expect she has a high chance of becoming meta dominant, so we are pulling some power out of her burst and waveclear."
- 16.19 Nocturne (nerf): "Nocturne has been a popular and powerful jungler in both pro and solo-queue for a while, so we're hitting the map presence and dueling power he benefits from through his ultimate."
- 16.19 Rumble (nerf): "At higher levels of play, we've seen Rumble continue to take over games, even after our changes earlier this year designed to hit his power in lane. Here, we're making some modifications to his passive that's much more elite-skewed, while giving Rumble in the Jungle some compensation."
- 16.20 Ambessa (nerf): "Ambessa has been too reliable in her late game output for players with high mastery in all brackets, but especially pro-play."
- 16.20 Ashe (nerf): "Ashe is one of the premier marksmen in pro play at the moment, and we're seeing her output too much raw damage given her position as the highest utility marksman in the game."
- 16.20 K'Sante (nerf): "Warding off this warden from being as reliable as a blind pick in coordinated play - hurting early mana and consistent W damage reduction, which should be skewed for elite audiences."
- 16.20 Yunara (nerf): "Yunara is the leading candidate for "handshake hyperscaler do nothing" and we want to avoid that becoming the dominant meta, especially heading into worlds."
- 16.22 Corki (buff): "We were cautious about Corki’s power level going into Worlds, but now (like Azir and Orianna), he has some more space to be better for everyone."
- 16.22 Rumble (nerf): "Similar to Corki, Rumble was tuned for pro play. This change should help out the average rumble a bit more than pros when they catch back up to the patch cycle."
- 16.23 Bard (buff): "Bard has been in a pretty weak state after pro focused nerfs earlier this year, and has stopped building AP entirely. So, we're giving him a little boost to his Q base damage and ratio."
- 16.23 Ezreal (buff): "Ezreal has been underperforming at most ranks this entire year, despite still being very meta in pro play. Now that we are in the post pro play season, we're giving him a few buffs to help him succeed more in your games at home."
- 16.23 K'Sante (ajuste): "K'Sante is another staple in pro play at Worlds, but he isn't nearly as performant for everyone else, especially in late game where he falls off a cliff unlike most tanks."
- 16.23 Vi (buff): "Now that the pro season is over, we want to give Vi a little more strength to boost her numbers in the rest of the ladder."

## 9. O kit dos campeões do pro

Data Dragon 16.20.1, 172 campeões com rota no pro. Correlação de Spearman entre cada característica e a presença no pro no ano, as duas normalizadas dentro da rota. Controle de grupo e avanços são contados por palavras-chave nas descrições: medida aproximada.

| característica | todas as rotas | topo | selva | meio | atirador | suporte |
|:--|--:|--:|--:|--:|--:|--:|
| dificuldade (nota da Riot) | -0.07 (p = 0.355) | +0.22 | -0.37 | +0.05 | -0.34 | +0.04 |
| ataque à distância | -0.10 (p = 0.202) | -0.29 | -0.24 | +0.23 | +0.33 | -0.16 |
| alcance do ataque | -0.04 (p = 0.632) | -0.13 | -0.09 | +0.29 | +0.32 | -0.15 |
| vida no nível 18 | +0.18 (p = 0.015) | +0.20 | +0.28 | +0.04 | +0.23 | +0.19 |
| velocidade de movimento | -0.06 (p = 0.460) | +0.09 | +0.16 | -0.21 | -0.45 | +0.14 |
| habilidades com controle de grupo | +0.12 (p = 0.121) | +0.27 | +0.05 | +0.11 | -0.09 | +0.32 |
| habilidades com avanço | +0.15 (p = 0.055) | +0.19 | +0.24 | -0.01 | +0.14 | +0.17 |
| ordem de lançamento | +0.12 (p = 0.130) | +0.19 | -0.02 | -0.09 | -0.12 | +0.46 |

Os cinco mais presentes de cada rota:

- topo (41 campeões): Rumble (50%, Fighter), Ambessa (40%, Fighter), Jayce (40%, Fighter), K'Sante (30%, Tank), Gnar (29%, Fighter)
- selva (37 campeões): Jarvan IV (57%, Fighter), Nocturne (55%, Fighter), Vi (48%, Fighter), Pantheon (37%, Fighter), Xin Zhao (35%, Fighter)
- meio (35 campeões): Orianna (71%, Mage), Ryze (45%, Mage), Cassiopeia (37%, Mage), Akali (37%, Assassin), Syndra (32%, Mage)
- atirador (27 campeões): Varus (47%, Marksman), Ezreal (45%, Marksman), Lucian (30%, Marksman), Yunara (30%, Marksman), Caitlyn (29%, Marksman)
- suporte (32 campeões): Nautilus (49%, Tank), Karma (42%, Mage), Bard (41%, Support), Lulu (28%, Support), Neeko (26%, Mage)

## Limites

- Solo e pro são momentos parecidos, não iguais: a solo é de outubro (16.19–16.21) e o pro, de setembro e outubro (16.17–16.20).
- A amostra de solo é do high elo brasileiro; o pro, de 31 ligas do mundo.
- A seção 6 é de novembro, com o patch seguinte ao fim do pro: a distância de meta é maior que na solo de outubro. O elo de cada partida é o do jogador da amostra que a trouxe.
- Presença mede prioridade no draft, não vitória. Um campeão pode ser banido por medo e quase nunca jogado.
- Grupos são estimados (≥3 partidas juntos na amostra), e a fila flex já é outra população.
- Os cantos dependem de cortes por quartil; mudam um pouco com outros cortes.
- Seção 8: a direção de cada mudança é automática (números antes e depois) e revisada à mão nos casos mistos (lolflex/patches_revisao.csv). Não inclui micropatches. O Oracle's Elixir termina em 16.20, então as transições vão até 16.21.
