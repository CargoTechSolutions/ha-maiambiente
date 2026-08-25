"""
Gera um calendário sintético igual em geometria ao da Maiambiente.

Serve para testar o leitor sem publicar o PDF de uma morada real: desenha-se um
calendário com um horário conhecido e verifica-se que o leitor devolve
exatamente esse horário.
"""

from __future__ import annotations

import datetime as dt
import struct
import zlib

from PIL import Image, ImageDraw

W, H = 2303, 1547
BANDAS = (35, 528, 1021)  # topo das barras dos meses
GRUPOS = (549, 1061, 1505, 2017)  # esquerda das barras dos meses
ALTURA_BARRA, LARGURA_BARRA = 474, 55
PASSO = 68.0
RAIO = 31
TEAL = (4, 94, 99)
MONTH_GRID = [[10, 7, 4, 1], [11, 8, 5, 2], [12, 9, 6, 3]]

PALETTE = {
    "vidro": (91, 160, 50),
    "embalagens": (252, 186, 8),
    "papel": (15, 128, 195),
    "alimentares": (147, 89, 84),
    "jardim": (171, 210, 155),
    "indiferenciados": (178, 178, 178),
    "sem_recolha": (227, 5, 19),
}


def desenhar(year: int, horario) -> Image.Image:
    """
    `horario(data) -> lista de fluxos` (lista vazia = sem recolha nesse dia).
    """
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)

    # legenda à esquerda (tem de ser ignorada pelo leitor)
    for i, cor in enumerate(PALETTE.values()):
        d.ellipse([40, 60 + i * 120, 90, 110 + i * 120], fill=cor)

    for br, banda in enumerate(BANDAS):
        for bc, grupo in enumerate(GRUPOS):
            mes = MONTH_GRID[br][bc]
            d.rounded_rectangle(
                [grupo, banda, grupo + LARGURA_BARRA - 1, banda + ALTURA_BARRA - 1],
                radius=27,
                fill=TEAL,
            )
            y_seg = banda + (ALTURA_BARRA - 6 * PASSO) / 2
            x_sem0 = grupo - PASSO
            primeiro = dt.date(year, mes, 1)
            segunda = primeiro - dt.timedelta(days=primeiro.weekday())
            for linha in range(7):
                cy = y_seg + linha * PASSO
                for semana in range(6):
                    dia = segunda + dt.timedelta(days=7 * semana + linha)
                    fluxos = horario(dia)
                    if not fluxos:
                        continue
                    cx = x_sem0 - semana * PASSO
                    caixa = [cx - RAIO, cy - RAIO, cx + RAIO, cy + RAIO]
                    if len(fluxos) == 1:
                        d.ellipse(caixa, fill=PALETTE[fluxos[0]])
                    else:  # dia com dois fluxos: meio e meio
                        d.pieslice(caixa, 180, 360, fill=PALETTE[fluxos[0]])
                        d.pieslice(caixa, 0, 180, fill=PALETTE[fluxos[1]])
                    # o número do dia, a preto, tem de ser ignorado
                    d.rectangle([cx - 11, cy - 7, cx + 11, cy + 7], fill=(0, 0, 0))
    return im


def _chunks_png(im: Image.Image) -> bytes:
    import io

    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=False)
    dados, i, idat = buf.getvalue(), 8, b""
    while i < len(dados):
        n = struct.unpack(">I", dados[i : i + 4])[0]
        tag = dados[i + 4 : i + 8]
        if tag == b"IDAT":
            idat += dados[i + 8 : i + 8 + n]
        i += 12 + n
    return idat


def para_pdf(im: Image.Image, texto: str = "") -> bytes:
    """
    Embrulha a imagem num PDF com o mesmo filtro que a Maiambiente usa
    (/FlateDecode + /Predictor 15), que é exatamente um IDAT de PNG.
    """
    idat = _chunks_png(im)
    conteudo = zlib.compress(
        (
            f"BT /F1 8 Tf 20 20 Td ({texto}) Tj ET\nq {W} 0 0 {H} 0 0 cm /Im0 Do Q\n"
        ).encode("latin-1")
    )
    objs = [
        b"<</Type /Catalog /Pages 2 0 R>>",
        b"<</Type /Pages /Kids [3 0 R] /Count 1>>",
        (
            f"<</Type /Page /Parent 2 0 R /MediaBox [0 0 {W} {H}] "
            f"/Resources <</XObject <</Im0 5 0 R>> /Font <</F1 6 0 R>>>> "
            f"/Contents 4 0 R>>"
        ).encode(),
        b"<</Length %d /Filter /FlateDecode>>\nstream\n" % len(conteudo)
        + conteudo
        + b"\nendstream",
        (
            f"<</Type /XObject /Subtype /Image /Width {W} /Height {H} "
            f"/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode "
            f"/DecodeParms <</Predictor 15 /Colors 3 /BitsPerComponent 8 "
            f"/Columns {W}>> /Length {len(idat)}>>\nstream\n"
        ).encode()
        + idat
        + b"\nendstream",
        b"<</Type /Font /Subtype /Type1 /BaseFont /Helvetica>>",
    ]
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for i, o in enumerate(objs, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for off in offsets:
        out += b"%010d 00000 n \n" % off
    out += b"trailer\n<</Size %d /Root 1 0 R>>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objs) + 1,
        xref,
    )
    return bytes(out)
