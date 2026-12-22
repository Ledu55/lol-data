# lol-data

Coleta e análise aberta de dados de League of Legends: solo queue e flex pela Riot API (servidor BR) e cenário
profissional pelo Oracle's Elixir, Leaguepedia e gol.gg. O código, os relatórios e um dataset anonimizado estão aqui
para que qualquer pessoa possa refazer as contas e **contestar as conclusões**.

## Estudos

Cada estudo tem um relatório em `reports/`, gerado pelo comando indicado. Os comandos de uma palavra rodam como
`python -m lolflex <comando>`; os de módulo, como `python -m lolflex.<módulo>`.

| Estudo | Pergunta e achado principal | Comando | Relatório |
|---|---|---|---|
| 1. Flex × solo | Os Master+ da flex são piores que os da solo? **Confirmada em parte**: em mediana, um Master+ da flex é Diamante II na solo, mas rende o esperado para esse elo. | ver o estudo | [docs/estudo-flex.md](docs/estudo-flex.md) |
| 2. Carreira do micaO | Como mudou o estilo, se crescia nos playoffs dos títulos, como foi a queda e se "sempre morre aos 20 minutos". | `micao` | [micao.md](reports/micao.md) |
| Doran no Mundial 2026 | Como o top da T1 se compara aos outros tops do Main Event, fase a fase. | `-m lolflex.doran` | [doran.md](reports/doran.md) |
| Outliers do Mundial 2026 | O que saiu da curva desde 2016? Rumble, 3 vitórias em 20 escolhas, é o único caso que passa em todos os testes. | `-m lolflex.worlds relatorio` | [worlds2026.md](reports/worlds2026.md) |
| A nota pro de 2026 | A nota do vídeo "Quem carregou?" aplicada às partidas profissionais de 2026. | `-m lolflex.nota_pro` | [nota_pro2026.md](reports/nota_pro2026.md) |
| Zest | O CBLOL perdeu o melhor top da sua história? 2ª maior nota composta entre 98 temporadas de tops desde 2016. Inclui a nota de rota e o counter pick. | `-m lolflex.zest relatorio`, `zest_rota`, `zest_counter` | [zest.md](reports/zest.md), [zest_nota_rota.md](reports/zest_nota_rota.md) |
| Feisty | A outra perda da LØS: 1º de 95 meios da liga brasileira na nota composta. | `-m lolflex.feisty` | [feisty.md](reports/feisty.md) |
| Solo × pro | Há campeões que só funcionam na solo queue? A vitória na solo explica só 3,9% da presença no competitivo. | `-m lolflex.elos`, `patches`, `solopro` | [solopro.md](reports/solopro.md) |
| Viradas | O que faz um time atrás no ouro aos 15 minutos ganhar na solo queue? | `-m lolflex.viradas` | export para o vídeo |
| T1 nos Mundiais 2023–2026 | O time e a dupla Oner × Keria. Começado. | `-m lolflex.t1` | export para o vídeo |
| Estreantes do CBLOL | Quem estreou na liga no ano e de onde veio. 23 estreantes em 2026, 10 deles veteranos de fora. | `estreantes --ano 2026` | [estreantes_cblol_2026.md](reports/estreantes_cblol_2026.md) |
| A geração recente do CBLOL | Quem sobe da base e quem se firma? Ir bem na base dá a chance; firmar acompanha vagas, jogos recebidos, vitórias e idade. | `geracao` | [geracao_cblol.md](reports/geracao_cblol.md) |
| Potencial da geração | Os jovens de 2026 podem formar times melhores? Comparação por idade desde 2016, parecidos do passado, internacionais e força da liga. | `-m lolflex.potencial` | [potencial.md](reports/potencial.md) |
| LØS 2027 | O que o time ganha e perde com as peças novas, contra quem sai, rota a rota. | `-m lolflex.los2027` | [los2027.md](reports/los2027.md) |
| Mids do CBLOL 2024–2026 | Brasileiros contra imports na mesma rota. 13 das 33 vagas de titular foram de imports, que chegaram com muito mais jogos de liga (mediana de 277, contra 0). | `-m lolflex.mid_br` | [mid_br.md](reports/mid_br.md) |
| Ninja Kiwi | O que mudou na solo queue de um jogador depois do bootcamp na Coreia? No Brasil, 51% de vitória antes e 74% depois, com 31 seguidas na volta. | `-m lolflex.ninjakiwi` | export para o vídeo |
| Rota principal por elo | Quem joga do quê em cada elo do servidor BR. Suporte é a rota principal de 23% dos jogadores do Ferro ao Diamante e de 15% dos Desafiantes. | `-m lolflex.rotas` | export para o vídeo |
| Suporte na solo queue | O que fazem os suportes que mais vencem: draft, nível 2, ganks, roaming, visão, objetivos e lutas, em 16.133 timelines. No high elo, quem cumpre os cinco itens do checklist vence 61%; um ou nenhum, 37%. | `-m lolflex.suporte` | export para o vídeo |
| Os 10 primeiros minutos | O que separa a solo queue Mestre+ do Brasil do CBLOL? São 15,6 abates contra 4,2 até os 10 minutos, mas as mortes explicam só um terço da distância de CS do mid, que abre desde as primeiras ondas. | `-m lolflex.dez_minutos` | export para o vídeo |
| Ângulos (exploração) | Fatos candidatos para o dossiê de ângulos do repositório dos vídeos (`npm run angulos`): contrastes, efeitos, outliers e distribuições nos dados já baixados, sem API. Ex.: com o mesmo ouro no mesmo minuto, quem pega o 1º dragão vence 6,1 pontos acima do esperado. | `-m lolflex.angulos objetivos` (uma vez), `fatos --consulta-arquivo <txt> --saida <id>` | `LOLFLEX_EXPORT/angulos/<id>.json` |

Nos **estreantes**, estreante é quem jogou o CBLOL no ano e nenhuma partida de primeira divisão brasileira antes
(CBLOL até 2024, LTA South e LTA em 2025) com nenhum apelido. Na **geração**, cada jogador é comparado em percentil com os
da mesma rota no mesmo torneio e ano do Oracle's Elixir, incluindo CBLOL Academy e Circuito Desafiante.

### Suporte na solo queue

`rotas coletar` baixa o Desafiante e o Grão-Mestre inteiros e uma amostra do Mestre do servidor BR; o Ferro ao Diamante vem de
`lolflex.elos`. `suporte coletar` baixa as timelines dessas partidas e `suporte analisar` gera o export. As etapas `valor`
(quanto vale cada objetivo em ouro, por regressão logística) e `checklist` refazem só a sua parte.

- **Classes:** encantador, iniciador ou poke, em `lolflex/suporte_classes.csv`. É classificação nossa: conteste à vontade.
- **Luta:** grupo de 3 ou mais abates com até 20 segundos entre um e o seguinte, a partir dos 10 minutos.
- **Limites:** é associação, não causa. Com o jogo ganho é mais fácil cumprir o checklist, e por isso ele não prova que cada
  item aumenta a chance de vitória. A API não dá a posição das sentinelas: o lugar é o do suporte, pela timeline.
- Os dados brutos têm PUUIDs e ficam fora do Git ([CONTRIBUTING.md](CONTRIBUTING.md)): para refazer, é preciso uma chave da Riot.

### Exploração para os ângulos

`lolflex/angulos.py` não é um estudo: é o primeiro olhar sobre uma ideia de vídeo. `fatos` escolhe as receitas pelas
palavras da ideia (`objetivos`: causa ou consequência de dragão, Vastilarvas, Arauto, Barão, torre, 1º abate e alma, com linha
de base de ouro por minuto; `viradas`; `campeoes`; e `relatorios`, que traz tabelas dos relatórios de `reports/` que casam com a
ideia) ou usa `--tema`. Cada fato tem valor, n, fonte e cuidados, e o JSON leva o catálogo do que o repositório tem. `objetivos`
precisa de `data/angulos_objetivos.parquet` e `data/angulos_ouro_minuto.parquet`, extraídos do `lol.sqlite` por
`wsl.sh -m lolflex.angulos objetivos` (alguns minutos, sem API). Os fatos são descritivos: o ângulo escolhido vira estudo, com
relatório, antes de virar vídeo.

## Como contestar

1. **Reproduza.** No estudo 1, baixe o [dataset público](DATASET.md) e rode as análises: não é preciso chave da Riot,
   e os relatórios devem sair idênticos aos de `reports/`. Nos estudos do cenário profissional, as fontes são públicas
   (veja [Fontes](#fontes)) e cada relatório diz o recorte usado.
2. **Abra uma issue** com o formulário [Contestar uma conclusão](https://github.com/Ledu55/lol-data/issues/new?template=contestar-conclusao.yml):
   diga qual conclusão, o argumento e, se puder, a evidência (números ou código rodado sobre o dataset).
3. **Mande um PR** com o teste ou a correção. Veja [CONTRIBUTING.md](CONTRIBUTING.md).

Contestações que se sustentarem viram correções nos relatórios e entram no registro abaixo, com link para a issue.

### Registro de correções

Nenhuma até agora.

## Fontes

### Riot API (solo queue e flex)

Partidas e elo do servidor BR, com chave de desenvolvimento (100 req/2 min). A coleta e os passos estão no
[estudo 1](docs/estudo-flex.md#como-refazer). Para refazer sem chave, use o [dataset público](DATASET.md).

### Cenário profissional

Jogos de campeonato rodam em servidores de torneio que a Riot API pública não alcança. Três fontes, cada uma com suas
lacunas:

| Fonte | Comando | Cobre | Cuidados |
|---|---|---|---|
| Oracle's Elixir | `pro-download`, `pro-build` → `data/oe/<ano>.csv` | todas as ligas desde 2016, diferenças aos 10/15 min | sem playoffs do CBLOL de 2016 a 2019; no Mundial, `WLDs` inclui qualificatórias e Play-in |
| Leaguepedia (Cargo API) | `lp-career <página>`, `estreantes` | scoreboards desde 2014, com playoffs; apelidos (`PlayerRedirects`) e ficha (`Players`) | anônimo é bloqueado: crie uma senha de bot em `Special:BotPasswords` e preencha `LEAGUEPEDIA_USER`/`LEAGUEPEDIA_PASSWORD` no `.env`; dano só desde 2020; sem tempos; partidas antigas guardam o nick da época |
| gol.gg | `golgg-career --id <n> --name <nome>` | CBLOL desde 2017 com playoffs, dano e minuto de cada abate | algumas partidas sem tabela completa ou com posição trocada |

As respostas da Leaguepedia e do gol.gg ficam em cache em `data/`, então rodar de novo não repete requisições.

## Ambiente

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   # cole sua RIOT_API_KEY (só para coletar)
```

**No Windows com Smart App Control**, as DLL sem assinatura do pandas são bloqueadas. Rode no WSL com `wsl.sh`, que usa o
ambiente em `~/.venvs/lol-data`: `wsl.exe -d Ubuntu-24.04 -- bash /mnt/e/lol-data/wsl.sh <comando>` para os comandos de uma
palavra (ex.: `wsl.sh estreantes`) ou `wsl.sh -m lolflex.<módulo>` para os que rodam como módulo.

Os dados ficam em `data/` (fora do Git) e os relatórios em `reports/`.

## Export para o repo de conteúdo

Os JSON que os vídeos leem (`perf_data.json`, `zest_data.json`, `solopro_data.json` e outros) são gravados em `LOLFLEX_EXPORT` (`.env`). Sem a variável, ficam em `data/`.

Todo export passa por `lolflex/procedencia.py` (`gravar_export`), que põe no topo do arquivo um bloco `_meta` com a
procedência dos números:

```json
"_meta": {
  "gerado": "2026-11-26T18:02:14+00:00",
  "commit": "f514e91-sujo",
  "comando": "python -m lolflex.solopro",
  "janela": "2013-2026"
}
```

- `gerado`: quando o arquivo saiu (UTC).
- `commit`: o commit curto deste repositório; `-sujo` quando havia mudanças não commitadas, ou seja, o número pode ter vindo
  de código que não está no histórico.
- `comando`: como o export foi chamado, para refazer.
- Campos opcionais que o export sabe sem custo: `janela` (torneio ou anos dos dados) e, no `elo_flex_data.json`, `secoes`
  (quando cada seção foi gravada, porque cada teste grava a sua).

Quem lê o JSON deve ignorar `_meta`. Arquivos gravados antes dele não têm o bloco.

## Licença

Código sob [MIT](LICENSE). Relatórios e dataset sob [CC BY 4.0](LICENSE-DATA).

lol-data não é endossado pela Riot Games e não reflete as opiniões da Riot Games nem de ninguém oficialmente
envolvido na produção ou gestão das propriedades da Riot Games. Riot Games e todas as propriedades associadas são
marcas comerciais ou marcas registradas da Riot Games, Inc.
