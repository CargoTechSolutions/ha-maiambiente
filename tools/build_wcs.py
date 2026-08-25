#!/usr/bin/env python3
"""
Gera waste_collection_schedule/service/Maiambiente.py a partir da biblioteca.

O waste_collection_schedule espera um ficheiro por serviço em `service/`, por
isso a biblioteca (que na integração própria vive em vários módulos) é
concatenada num só. Correr sempre que a biblioteca mudar:

    python3 tools/build_wcs.py
"""
import pathlib
import re

RAIZ = pathlib.Path(__file__).resolve().parent.parent
LIB = RAIZ / "custom_components" / "maiambiente" / "lib"
DESTINO = RAIZ / "waste_collection_schedule" / "service" / "Maiambiente.py"

CABECALHO = '''"""
Maiambiente (Maia, Portugal) — leitura do calendário anual de recolha.

GERADO por tools/build_wcs.py a partir de custom_components/maiambiente/lib/.
Não editar à mão: editar a biblioteca e voltar a gerar.
"""
'''


def limpar(caminho: pathlib.Path) -> str:
    txt = caminho.read_text("utf8")
    txt = re.sub(r'^"""(?:.|\n)*?"""\n', "", txt, count=1)      # docstring do módulo
    txt = re.sub(r"^from \.\w*[^\n]*\n", "", txt, flags=re.M)   # imports relativos
    txt = re.sub(r"^from \. import[^\n]*\n", "", txt, flags=re.M)
    return txt.strip() + "\n"


def main() -> None:
    partes = [CABECALHO]
    for nome in ("const.py", "consulta.py", "calendario.py"):
        partes.append(f"\n# {'-' * 30} {nome}\n")
        partes.append(limpar(LIB / nome))
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_text("".join(partes), "utf8")
    print(f"escrito {DESTINO.relative_to(RAIZ)} ({DESTINO.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
