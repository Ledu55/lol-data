"""Rumble no Mundial 2026: 3 vitórias em 20 escolhas, a pior campanha de um campeão desde 2016 (reports/worlds2026.md).
Por que afundou? Patch, quem escolheu, contra quem, e como ia antes (o campeão mais jogado do Zest no CBLOL).
Short derivado do vídeo zest. Rode no WSL: wsl.sh -m lolflex.rumble [explorar|exportar]
"""
import sys

import pandas as pd

from .worlds import INICIO_MAIN, OE_DIR

CAMPEAO = "Rumble"


def carregar() -> pd.DataFrame:
    d = pd.read_csv(OE_DIR / "2026.csv", low_memory=False)
    d["mundial"] = (d["league"] == "WLDs") & (d["date"] >= INICIO_MAIN[2026])
    return d


def jogadores(d: pd.DataFrame) -> pd.DataFrame:
    """Linhas de jogador com o rival da mesma rota (campeão e jogador) e o ouro de vantagem aos 15."""
    p = d[d["position"].isin(["top", "jng", "mid", "bot", "sup"])].copy()
    riv = p[["gameid", "position", "side", "champion", "playername", "teamname"]].rename(
        columns={"side": "side_r", "champion": "champ_r", "playername": "jogador_r", "teamname": "time_r"})
    p = p.merge(riv, on=["gameid", "position"])
    return p[p["side"] != p["side_r"]]


def explorar() -> None:
    d = carregar()
    p = jogadores(d)
    r = p[p["champion"] == CAMPEAO]
    pd.set_option("display.width", 200)
    pd.set_option("display.max_rows", 200)
    print("Rumble 2026 por rota:", r.groupby("position")["result"].agg(["count", "mean"]).to_string(), sep="\n")
    r = r[r["position"] == "top"]
    m = r[r["mundial"]]
    f = r[~r["mundial"]]
    print(f"\nMundial (Main Event): {int(m['result'].sum())}/{len(m)}  ·  fora: {int(f['result'].sum())}/{len(f)} = {f['result'].mean():.3f}")
    print(f"gd15 Mundial {m['golddiffat15'].mean():.0f}  fora {f['golddiffat15'].mean():.0f}")
    print(f"csd15 Mundial {m['csdiffat15'].mean():.1f}  fora {f['csdiffat15'].mean():.1f}")
    for col in ("golddiffat20", "golddiffat25"):
        if col in r:
            print(f"{col} Mundial {m[col].mean():.0f} (n={m[col].notna().sum()})  fora {f[col].mean():.0f}")
    print(f"duração (min) Mundial {m['gamelength'].mean() / 60:.1f}  fora {f['gamelength'].mean() / 60:.1f}")
    frente_m, frente_f = m["golddiffat15"] > 0, f["golddiffat15"] > 0
    print(f"à frente aos 15 e perdeu: Mundial {int((frente_m & (m['result'] == 0)).sum())}/{int(frente_m.sum())}"
          f"  fora {(frente_f & (f['result'] == 0)).sum() / frente_f.sum():.2f}")
    # O time inteiro: ouro de vantagem do time aos 15 e 25 nos jogos com Rumble.
    tmr = d[d["position"] == "team"].merge(r[["gameid", "teamname", "mundial"]].rename(columns={"mundial": "m_"}), on=["gameid", "teamname"])
    for onde, x in (("Mundial", tmr[tmr["m_"]]), ("fora", tmr[~tmr["m_"]])):
        print(f"time {onde}: gd15 {x['golddiffat15'].mean():.0f}  gd25 {x['golddiffat25'].mean():.0f}  à frente aos 25: {(x['golddiffat25'] > 0).mean():.2f}")
    print("\nPor patch (fora e Mundial):")
    print(r.groupby(["patch", "mundial"])["result"].agg(["count", "mean"]).to_string())
    print("\nJogos do Mundial:")
    print(m[["date", "patch", "teamname", "playername", "champ_r", "jogador_r", "time_r", "golddiffat15", "result"]].sort_values("date").to_string(index=False))
    print("\nRivais no Mundial:", m["champ_r"].value_counts().to_dict())
    # Os mesmos tops, com outros campeões, no Mundial: o problema era o campeão ou quem o jogava?
    tops_m = p[p["mundial"] & (p["position"] == "top")]
    quem = m["playername"].unique()
    outros = tops_m[tops_m["playername"].isin(quem) & (tops_m["champion"] != CAMPEAO)]
    print(f"\nOs {len(quem)} tops que jogaram Rumble no Mundial, com outros campeões: {int(outros['result'].sum())}/{len(outros)} = {outros['result'].mean():.3f}, gd15 {outros['golddiffat15'].mean():.0f}")
    # Dos tops do Mundial no geral.
    print(f"Todos os tops do Mundial: gd15 médio por definição 0; vitória 0.5")
    # Pick e ban: presença por fase do Mundial.
    tm = d[d["position"] == "team"]
    bans = tm[[f"ban{i}" for i in range(1, 6)]].eq(CAMPEAO).any(axis=1)
    tm = tm.assign(banido=bans)
    jogos_m = tm[tm["mundial"]].groupby("gameid")["banido"].any()
    print(f"\nBanido em {int(jogos_m.sum())} de {len(jogos_m)} jogos do Mundial")
    # Zest no CBLOL 2026 com Rumble.
    z = r[(r["playername"] == "Zest")]
    print("\nZest de Rumble em 2026:", z.groupby("league")["result"].agg(["count", "sum", "mean"]).to_string(), f"gd15 {z['golddiffat15'].mean():.0f}", sep="\n")
    # Rumble no CBLOL 2026 sem o Zest.
    c = r[(r["league"] == "CBLOL") & (r["playername"] != "Zest")]
    print(f"Rumble no CBLOL sem o Zest: {int(c['result'].sum())}/{len(c)}")
    # Liga a liga, fora do Mundial.
    lg = f.groupby("league")["result"].agg(["count", "mean"]).sort_values("count", ascending=False)
    print("\nPor liga, fora do Mundial (10+):", lg[lg["count"] >= 10].to_string(), sep="\n")


def estilo() -> None:
    """Como o Rumble jogava e o que o time fazia em volta: Mundial contra o resto do ano (mesmo campeão, mesma rota)."""
    d = carregar()
    p = jogadores(d)
    r = p[(p["champion"] == CAMPEAO) & (p["position"] == "top")].copy()
    r["min"] = r["gamelength"] / 60
    r["dpm"] = r["damagetochampions"] / r["min"]
    r["torres_pm"] = r["damagetotowers"] / r["min"]
    r["kp"] = (r["kills"] + r["assists"]) / r["teamkills"].replace(0, pd.NA)
    r["ka25"] = r["killsat25"] + r["assistsat25"]
    tm = d[d["position"] == "team"].merge(r[["gameid", "teamname", "mundial"]].rename(columns={"mundial": "m_"}), on=["gameid", "teamname"])
    tm["grubs_saldo"] = tm["void_grubs"] - tm["opp_void_grubs"]
    tm["drag_saldo"] = tm["dragons"] - tm["opp_dragons"]
    tm["torres_saldo"] = tm["towers"] - tm["opp_towers"]
    tm["placas_saldo"] = tm["turretplates"] - tm["opp_turretplates"]
    tm["abates25_saldo"] = tm["killsat25"] - tm["opp_killsat25"]
    tm["abates15_saldo"] = tm["killsat15"] - tm["opp_killsat15"]
    jog = ["dpm", "damageshare", "earnedgoldshare", "kp", "deaths", "deathsat15", "deathsat25", "ka25", "torres_pm", "damagetakenperminute"]
    tim = ["firstdragon", "drag_saldo", "grubs_saldo", "firstherald", "firsttower", "placas_saldo", "torres_saldo", "barons", "opp_barons",
           "abates15_saldo", "abates25_saldo", "firstblood"]
    pd.set_option("display.width", 200)
    print("JOGADOR (média)", r.groupby("mundial")[jog].mean().T.round(3).to_string(), sep="\n")
    print("\nTIME (média)", tm.groupby("m_")[tim].mean().T.round(3).to_string(), sep="\n")
    # Referência: todos os tops do Mundial.
    t = p[p["mundial"] & (p["position"] == "top")].copy()
    t["dpm"] = t["damagetochampions"] / (t["gamelength"] / 60)
    print(f"\nTops do Mundial (todos): dpm {t['dpm'].mean():.0f}, damageshare {t['damageshare'].mean():.3f}, mortes {t['deaths'].mean():.2f}")


def _taxa(x: pd.DataFrame) -> dict:
    return {"jogos": int(len(x)), "vitorias": int(x["result"].sum()), "taxa": round(float(x["result"].mean()), 3)}


def exportar() -> None:
    from .procedencia import gravar_export
    from .worlds import CORTE, campeoes, nulo_campeao, tabelas

    d = carregar()
    p = jogadores(d)
    r = p[(p["champion"] == CAMPEAO) & (p["position"] == "top")]
    m, f = r[r["mundial"]], r[~r["mundial"]]
    tm = d[d["position"] == "team"]
    jogos_m = tm[tm["mundial"]].groupby("gameid")[[f"ban{i}" for i in range(1, 6)]].apply(lambda x: x.eq(CAMPEAO).any().any())

    # História: campanhas de campeão com CORTE+ escolhas no Main Event, de 2016 a 2026.
    pg, tmw = tabelas()
    c = campeoes(pg, tmw)
    c = c[c["escolhas"] >= CORTE].sort_values(["taxa", "escolhas"], ascending=[True, False])
    piores = [{"ano": int(x.ano), "campeao": x.champion, "vitorias": int(x.vitorias), "escolhas": int(x.escolhas),
               "taxa": round(float(x.taxa), 3)} for x in c.head(5).itertuples()]
    c26 = c[c["ano"] == 2026]
    z = float(c26.loc[c26["champion"] == CAMPEAO, "z_taxa"].iloc[0])
    p_acaso = float((nulo_campeao(campeoes(pg, tmw).query("ano == 2026")) >= abs(z)).mean())

    tmr = tm.merge(r[["gameid", "teamname", "mundial"]].rename(columns={"mundial": "m_"}), on=["gameid", "teamname"])
    def ouro(x, quem):
        return {"gd15": round(float(x["golddiffat15"].mean())), "gd20": round(float(x["golddiffat20"].mean())),
                "gd25": round(float(x["golddiffat25"].mean())), "quem": quem}
    quem = m["playername"].unique()
    tops_m = p[p["mundial"] & (p["position"] == "top")]
    outros = tops_m[tops_m["playername"].isin(quem) & (tops_m["champion"] != CAMPEAO)]
    patch_m = m["patch"].iloc[0]
    mesmo_patch = f[f["patch"] == patch_m]
    frente_m, frente_f = m["golddiffat15"] > 0, f["golddiffat15"] > 0
    z_ = r[r["playername"] == "Zest"]

    out = {
        "fonte": "Oracle's Elixir 2026 (todas as ligas); Main Event do Mundial a partir de 23/10/2026; história desde 2016 (lolflex.worlds)",
        "mundial": {**_taxa(m), "bans": int(jogos_m.sum()), "jogos_do_mundial": int(len(jogos_m)), "times": int(m["teamname"].nunique()),
                    "z": round(z, 2), "p_acaso": round(p_acaso, 3),
                    "aviso": "p corrigido entre os campeões do Mundial 2026; somando jogadores e times, fica perto de 0,1 (reports/worlds2026.md)"},
        "piores_da_historia": piores,
        "fora_do_mundial": _taxa(f),
        "mesmo_patch_fora": {**_taxa(mesmo_patch), "patch": f"{float(patch_m):.2f}"},
        "mesmos_tops_outros_campeoes": {**_taxa(outros), "tops": int(len(quem))},
        "esperadas_pela_forca_dos_times": {"vitorias": 7.8, "fonte": "teste de adversários em reports/worlds2026.md"},
        "rota": {"mundial": ouro(m, "top com Rumble contra o top rival"), "fora": ouro(f, "top com Rumble contra o top rival")},
        "time": {"mundial": ouro(tmr[tmr["m_"]], "time com Rumble"), "fora": ouro(tmr[~tmr["m_"]], "time com Rumble")},
        "na_frente_aos_15_e_perdeu": {"mundial": int((frente_m & (m["result"] == 0)).sum()), "mundial_de": int(frente_m.sum()),
                                      "fora_parcela": round(float((frente_f & (f["result"] == 0)).sum() / frente_f.sum()), 3)},
        "rivais": m["champ_r"].value_counts().to_dict(),
        "zest": {liga: _taxa(x) for liga, x in z_.groupby("league")},
        "jogos": [{"data": str(x.date)[:10], "time": x.teamname, "jogador": x.playername, "rival": x.champ_r,
                   "time_rival": x.time_r, "gd15": int(x.golddiffat15), "vitoria": int(x.result)} for x in m.sort_values("date").itertuples()],
    }
    # Como o Rumble jogava e o que o time fazia em volta (Mundial; fora = o mesmo campeão no resto do ano).
    tops_todos = p[p["mundial"] & (p["position"] == "top")]
    tmm, tmf = tmr[tmr["m_"]], tmr[~tmr["m_"]]
    out["estilo"] = {
        "parcela_do_dano": {"mundial": round(float(m["damageshare"].mean()), 3), "fora": round(float(f["damageshare"].mean()), 3),
                            "tops_do_mundial": round(float(tops_todos["damageshare"].mean()), 3)},
        "mortes_ate_15": {"mundial": round(float(m["deathsat15"].mean()), 2), "fora": round(float(f["deathsat15"].mean()), 2)},
        "primeiro_dragao": {"mundial": round(float(tmm["firstdragon"].mean()), 2), "fora": round(float(tmf["firstdragon"].mean()), 2)},
        "saldo_de_dragoes": {"mundial": round(float((tmm["dragons"] - tmm["opp_dragons"]).mean()), 2), "fora": round(float((tmf["dragons"] - tmf["opp_dragons"]).mean()), 2)},
        "baroes": {"mundial_time": int(tmm["barons"].sum()), "mundial_rival": int(tmm["opp_barons"].sum()),
                   "jogos_com_barao_rival": int((tmm["opp_barons"] > 0).sum()), "jogos": int(len(tmm)),
                   "fora_time": round(float(tmf["barons"].mean()), 2), "fora_rival": round(float(tmf["opp_barons"].mean()), 2)},
        "saldo_de_torres": {"mundial": round(float((tmm["towers"] - tmm["opp_towers"]).mean()), 2), "fora": round(float((tmf["towers"] - tmf["opp_towers"]).mean()), 2)},
        "saldo_de_abates_aos_25": {"mundial": round(float((tmm["killsat25"] - tmm["opp_killsat25"]).mean()), 2),
                                   "fora": round(float((tmf["killsat25"] - tmf["opp_killsat25"]).mean()), 2)},
    }
    gravar_export("rumble_mundial.json", out, extra={"janela": "Oracle's Elixir 2026; Mundial desde 2016"}, indent=1, allow_nan=False)
    print(f"z {z:.2f} p {p_acaso:.3f}; piores: {piores}")


if __name__ == "__main__":
    {"explorar": explorar, "estilo": estilo, "exportar": exportar}[sys.argv[1] if len(sys.argv) > 1 else "explorar"]()
