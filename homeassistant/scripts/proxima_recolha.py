#!/usr/bin/env python3
"""
proxima_recolha.py — lê o recolha.json produzido pelo maiambiente_recolha.py
e imprime, em JSON, o estado atual para o Home Assistant.

  python3 proxima_recolha.py /config/recolha_lixo/recolha.json

Saída:
{
 "descricao": "Papel e cartão",
 "data": "2026-08-25", "dias": 0, "quando": "hoje",
 "fluxos": ["papel"],
 "hoje": ["Papel e cartão"], "amanha": ["Resíduos alimentares"],
 "proximas": [...],                       # as 8 recolhas seguintes
 "por_fluxo": {"papel": "2026-08-25", ...},   # próxima data de cada fluxo
 "avisos": ["2026-12-25: Não haverá recolha"]  # apenas os dos próximos 30 dias
}

A recolha é a partir das 14:00, por isso o contentor põe-se de manhã: o campo
`quando` já considera "hoje" até essa hora e passa a apontar o dia seguinte
depois de a recolha ter passado (parametrizável com --hora).
"""

import argparse
import datetime as dt
import json


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ficheiro")
    ap.add_argument("--hora", default="14:00", help="hora da recolha (default 14:00)")
    a = ap.parse_args()

    dados = json.load(open(a.ficheiro, encoding="utf8"))
    hh, mm = (int(x) for x in a.hora.split(":"))
    agora = dt.datetime.now()
    hoje = agora.date()
    # depois da hora da recolha, o dia de hoje deixa de contar como "próxima"
    corte = hoje if agora.time() < dt.time(hh, mm) else hoje + dt.timedelta(days=1)

    rec = [r for r in dados["recolhas"] if "sem_recolha" not in r["fluxos"]]
    futuras = [r for r in rec if dt.date.fromisoformat(r["data"]) >= corte]
    por_dia = {r["data"]: r for r in dados["recolhas"]}

    if not futuras:
        print(
            json.dumps(
                {
                    "descricao": "sem dados",
                    "data": None,
                    "dias": None,
                    "erro": "calendário esgotado — voltar a correr o "
                    "maiambiente_recolha.py",
                },
                ensure_ascii=False,
            )
        )
        return

    p = futuras[0]
    d = dt.date.fromisoformat(p["data"])
    dias = (d - hoje).days
    quando = {0: "hoje", 1: "amanhã"}.get(dias, f"em {dias} dias")

    por_fluxo = {}
    for r in futuras:
        for f in r["fluxos"]:
            por_fluxo.setdefault(f, r["data"])

    avisos = [
        f"{r['data']}: {', '.join(r['descricao'])}"
        for r in dados["recolhas"]
        if "sem_recolha" in r["fluxos"]
        and 0 <= (dt.date.fromisoformat(r["data"]) - hoje).days <= 30
    ]

    def desc(dia):
        r = por_dia.get(dia.isoformat())
        return r["descricao"] if r else []

    print(
        json.dumps(
            {
                "descricao": ", ".join(p["descricao"]),
                "data": p["data"],
                "dias": dias,
                "quando": quando,
                "fluxos": p["fluxos"],
                "hoje": desc(hoje),
                "amanha": desc(hoje + dt.timedelta(days=1)),
                "proximas": [
                    {"data": r["data"], "descricao": ", ".join(r["descricao"])}
                    for r in futuras[:8]
                ],
                "por_fluxo": por_fluxo,
                "avisos": avisos,
                "circuitos": dados.get("circuitos"),
                "atualizado": agora.isoformat(timespec="seconds"),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
