import argparse
import logging

from . import collect, estreantes, export, features, geracao, golgg, leaguepedia, micao, perf, pro, score, studies, test_a, test_bc


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    ap = argparse.ArgumentParser(prog="python -m lolflex")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("leagues", help="coleta Master/GM/Challenger das duas filas")
    p = sub.add_parser("ranks", help="coleta o elo de cada jogador nas duas filas")
    p.add_argument("--refresh", action="store_true")
    p = sub.add_parser("matches", help="coleta partidas recentes de uma amostra")
    p.add_argument("--sample", type=int, default=500, help="nº de jogadores (0 = todos)")
    p.add_argument("--per-queue", type=int, default=20)
    p.add_argument("--since-days", type=int, default=120)
    p.add_argument("--timelines", action="store_true", help="também baixa timelines (2x requisições)")
    p.add_argument("--group", choices=sorted(collect.GROUPS), default="all",
                   help="flex-only: só partidas de solo dos Master+ só da flex")
    p = sub.add_parser("test-a", help="análise de elo cruzado")
    p.add_argument("--min-games", type=int, default=20)
    sub.add_parser("features", help="extrai métricas das partidas")
    sub.add_parser("score", help="treina o score e agrega por jogador")
    sub.add_parser("test-bc", help="testes B e C com o score")
    sub.add_parser("studies", help="estudos complementares (lobbies, grupos, conversão de elo...)")
    sub.add_parser("perf", help="avaliação de desempenho de jogadores (alimenta o vídeo)")
    sub.add_parser("export-public", help="gera o dataset público anonimizado (zip)")
    p = sub.add_parser("pro-download", help="baixa os CSVs do Oracle's Elixir (cenário profissional)")
    p.add_argument("--years", type=int, nargs="+", default=list(range(2016, 2027)))
    p.add_argument("--refresh", action="store_true")
    sub.add_parser("pro-build", help="filtra CBLOL e LCK dos CSVs baixados")
    p = sub.add_parser("lp-career", help="carreira de um jogador pelos scoreboards do Leaguepedia")
    p.add_argument("link", nargs="?", default="MicaO", help="nome da página do jogador no Leaguepedia")
    sub.add_parser("micao", help="estudo 2: a carreira do micaO (reports/micao.md)")
    p = sub.add_parser("estreantes", help="estreantes de um ano do CBLOL pelo Leaguepedia")
    p.add_argument("--ano", type=int, default=2026)
    sub.add_parser("geracao", help="a geração recente do CBLOL: quem ficou e quem saiu (percentis)")
    p = sub.add_parser("golgg-career", help="partidas de um jogador pelo gol.gg (dano e timeline)")
    p.add_argument("--id", type=int, default=438, help="ID do jogador no gol.gg")
    p.add_argument("--name", default="micaO", help="nome do jogador como aparece no gol.gg")

    a = ap.parse_args()
    if a.cmd == "leagues":
        collect.collect_leagues()
    elif a.cmd == "ranks":
        collect.collect_ranks(a.refresh)
    elif a.cmd == "matches":
        collect.collect_matches(a.sample or None, a.per_queue, a.since_days, a.timelines, a.group)
    elif a.cmd == "test-a":
        print(test_a.run(a.min_games))
    elif a.cmd == "features":
        print(f"{len(features.build())} linhas")
    elif a.cmd == "score":
        print(f"{len(score.build())} jogador-fila com score")
    elif a.cmd == "test-bc":
        print(test_bc.run())
    elif a.cmd == "studies":
        print(studies.run())
    elif a.cmd == "perf":
        print(perf.run())
    elif a.cmd == "export-public":
        print(export.build())
    elif a.cmd == "pro-download":
        pro.download(a.years, a.refresh)
    elif a.cmd == "pro-build":
        print(f"{len(pro.build())} linhas jogador-partida")
    elif a.cmd == "lp-career":
        print(leaguepedia.run(a.link))
    elif a.cmd == "estreantes":
        print(estreantes.run(a.ano))
    elif a.cmd == "geracao":
        print(geracao.run())
    elif a.cmd == "micao":
        print(micao.run())
    elif a.cmd == "golgg-career":
        print(golgg.run(a.id, a.name))


if __name__ == "__main__":
    main()
