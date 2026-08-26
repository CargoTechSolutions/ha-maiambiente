#!/usr/bin/env python3
"""
maiambiente-recolha — calendário de recolha de resíduos da Maia, em JSON e iCalendar.

Sem login e sem OCR. Só precisa da Pillow (e do requests, se for buscar à net).

    python3 cli/maiambiente_recolha.py --procurar "Duarte Pacheco"
    python3 cli/maiambiente_recolha.py --rua "Rua Engenheiro Duarte Pacheco (Cidade Da Maia (Maia))" \
            --numero "Biblioteca da Maia" \
            --json recolha.json --ics recolha.ics
    python3 cli/maiambiente_recolha.py --pdf calendario.pdf --ano 2026

A pesquisa de arruamento ignora "de/da/das": procure "Vieira Carvalho",
não "Vieira de Carvalho".
"""

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

# APPEND, never insert(0): that directory holds calendar.py (the Home Assistant
# platform), which would shadow the stdlib `calendar` module for everything
# imported afterwards - including requests, by way of email.utils.
sys.path.append(
    str(Path(__file__).resolve().parent.parent / "custom_components" / "maiambiente")
)

from lib import LABELS, Cliente, assinatura, ler_calendario, para_ics


def main() -> None:
    ap = argparse.ArgumentParser(description="Calendário de recolha da Maiambiente")
    ap.add_argument(
        "--rua", help='arruamento, sem "de/da/das" (ex.: "Vieira Carvalho")'
    )
    ap.add_argument(
        "--numero", help='número de polícia tal como listado (ex.: "76, 1")'
    )
    ap.add_argument("--procurar", help="lista arruamentos que contenham este texto")
    ap.add_argument("--pdf", help="usa um PDF já descarregado em vez de ir à net")
    ap.add_argument("--ano", type=int, default=dt.date.today().year)
    ap.add_argument("--json", help="grava o resultado em JSON")
    ap.add_argument("--ics", help="grava um ficheiro .ics")
    ap.add_argument("--guardar-pdf", help="grava o PDF descarregado")
    ap.add_argument(
        "--se-mudou",
        metavar="JSON",
        help="só reescreve se a chave de cache do PDF diferir da que "
        "está neste JSON (para a verificação periódica)",
    )
    args = ap.parse_args()

    if args.procurar:
        for a in Cliente(args.ano).arruamentos(args.procurar):
            print(a)
        return

    if args.pdf:
        pdf = Path(args.pdf).read_bytes()
    else:
        if not args.rua:
            ap.error("indique --rua (e --numero) ou --pdf")
        cli = Cliente(args.ano)
        ruas = cli.arruamentos(args.rua)
        if not ruas:
            sys.exit(
                f"nenhum arruamento encontrado para {args.rua!r} "
                '(experimente sem "de/da/das")'
            )
        rua = args.rua if args.rua in ruas else (ruas[0] if len(ruas) == 1 else None)
        if rua is None:
            print(
                "arruamentos possíveis:",
                *["  " + r for r in ruas],
                sep="\n",
                file=sys.stderr,
            )
            sys.exit("indique --rua com o nome exato")
        numeros = cli.numeros(rua)
        if not args.numero:
            print(f"{rua}: " + ", ".join(n["numero"] for n in numeros), file=sys.stderr)
            sys.exit("indique --numero")
        alvo = next((n for n in numeros if n["numero"] == args.numero), None) or next(
            (
                n
                for n in numeros
                if n["numero"].split(",")[0].strip() == str(args.numero).strip()
            ),
            None,
        )
        if alvo is None:
            sys.exit(
                f"número {args.numero!r} não existe em {rua}. Disponíveis: "
                + ", ".join(n["numero"] for n in numeros)
            )
        pdf = cli.pdf(alvo["idcal"], alvo["idunico"], rua, alvo["numero"])
        if args.guardar_pdf:
            Path(args.guardar_pdf).write_bytes(pdf)

    meta = assinatura(pdf)
    if args.se_mudou:
        try:
            antigo = json.loads(Path(args.se_mudou).read_text("utf8"))
        except Exception:
            antigo = {}
        if antigo.get("cache_key") and antigo["cache_key"] == meta.get("png"):
            print(f"calendário inalterado ({meta['png']})", file=sys.stderr)
            return

    eventos, avisos = ler_calendario(pdf, args.ano)
    for a in avisos:
        print("AVISO:", a, file=sys.stderr)

    saida = {
        "ano": args.ano,
        "morada": meta.get("morada"),
        "circuitos": meta.get("circuitos"),
        "cache_key": meta.get("png"),
        "periodo": [min(eventos).isoformat(), max(eventos).isoformat()],
        "recolhas": [
            {
                "data": d.isoformat(),
                "dia": d.strftime("%a"),
                "fluxos": eventos[d],
                "descricao": [LABELS[f] for f in eventos[d]],
            }
            for d in sorted(eventos)
        ],
    }
    if args.json:
        Path(args.json).write_text(
            json.dumps(saida, ensure_ascii=False, indent=1), "utf8"
        )
    if args.ics:
        Path(args.ics).write_text(para_ics(eventos), "utf8")
    if not args.json and not args.ics:
        print(json.dumps(saida, ensure_ascii=False, indent=1))
    else:
        print(
            f"{len(eventos)} dias com recolha, {saida['periodo'][0]} a "
            f"{saida['periodo'][1]}",
            file=sys.stderr,
        )


if __name__ == "__main__":
    main()
