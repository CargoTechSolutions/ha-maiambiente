"""
Maiambiente (Maia, Portugal) — leitura do calendário anual de recolha.

GERADO por tools/build_wcs.py a partir de custom_components/maiambiente/lib/.
Não editar à mão: editar a biblioteca e voltar a gerar.
"""

# ------------------------------ const.py
VERSION = "1.0.0"

# RGB exatos lidos da legenda do calendário
PALETTE = {
    "vidro":           (91, 160, 50),
    "embalagens":      (252, 186, 8),
    "papel":           (15, 128, 195),
    "alimentares":     (147, 89, 84),
    "jardim":          (171, 210, 155),
    "indiferenciados": (178, 178, 178),
    "sem_recolha":     (227, 5, 19),
}

LABELS = {
    "vidro": "Vidro",
    "embalagens": "Embalagens de plástico e metal",
    "papel": "Papel e cartão",
    "alimentares": "Resíduos alimentares",
    "jardim": "Resíduos de jardim",
    "indiferenciados": "Resíduos indiferenciados",
    "sem_recolha": "Não haverá recolha",
}

# fluxos que são mesmo recolhas (sem_recolha é uma marca de exceção)
FLUXOS = [f for f in LABELS if f != "sem_recolha"]

# ícone MDI de recurso, quando não se usam as imagens dos contentores
MDI = {
    "vidro": "mdi:bottle-wine-outline",
    "embalagens": "mdi:recycle-variant",
    "papel": "mdi:newspaper-variant-outline",
    "alimentares": "mdi:food-apple-outline",
    "jardim": "mdi:leaf",
    "indiferenciados": "mdi:trash-can-outline",
    "sem_recolha": "mdi:calendar-remove-outline",
}

TEAL = (4, 94, 99)   # verde-escuro das barras dos meses (âncora da grelha)
TOL = 30          # distância L1 máxima a uma cor da paleta
THROTTLE = 1.5    # segundos entre pedidos (o servidor devolve 403 em rajada)
BASE = "https://servicos.maiambiente.pt/cal{year}"
UA = "Mozilla/5.0 (compatible; ha-maiambiente/%s; +https://github.com/)" % VERSION

# ------------------------------ consulta.py
import re
import time



class MaiambienteError(Exception):
    """Erro a falar com a Maiambiente."""


class Cliente:
    """Sessão com throttle. Usa requests se existir, senão urllib."""

    def __init__(self, year, throttle=THROTTLE, timeout=60):
        self.year = year
        self.throttle = throttle
        self.timeout = timeout
        self._ultimo = 0.0
        try:
            import requests
            self._sess = requests.Session()
            self._sess.headers["User-Agent"] = UA
        except ImportError:                                   # pragma: no cover
            self._sess = None

    # ------------------------------------------------------------------ HTTP
    def _esperar(self):
        delta = time.monotonic() - self._ultimo
        if delta < self.throttle:
            time.sleep(self.throttle - delta)
        self._ultimo = time.monotonic()

    def _pedido(self, url, data=None, params=None):
        self._esperar()
        if self._sess is not None:
            r = self._sess.post(url, data=data, timeout=self.timeout) if data \
                else self._sess.get(url, params=params, timeout=self.timeout)
            if r.status_code == 403:
                raise MaiambienteError(
                    "403 do servidor — demasiados pedidos seguidos; aumente o throttle")
            r.raise_for_status()
            return r.content, r.headers.get("content-type", "")
        # fallback sem requests
        import urllib.parse
        import urllib.request
        if params:
            url = url + "?" + urllib.parse.urlencode(params)
        body = urllib.parse.urlencode(data).encode() if data else None
        req = urllib.request.Request(url, data=body, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return resp.read(), resp.headers.get("content-type", "")

    def _ajax(self, data):
        raw, _ = self._pedido(BASE.format(year=self.year) + "/ajax_refresh.php",
                              data=data)
        return raw.decode("utf-8", "replace")

    # ------------------------------------------------------------------- API
    def arruamentos(self, keyword):
        """Arruamentos que contenham `keyword` (sem "de/da/das")."""
        html = self._ajax({"keyword": keyword, "type": f"arruamento{self.year}",
                           "freguesia": "", "tipoarruamento": ""})
        return [m.group(1) for m in re.finditer(r"set_item\d*\([^)]*'([^']*)'\)", html)]

    def numeros(self, arruamento):
        """Números de polícia do arruamento, com idcal/idunico de cada um."""
        html = self._ajax({"keyword": arruamento,
                           "type": f"numeropolicia{self.year}",
                           "freguesia": "", "tipoarruamento": ""})
        out = []
        for m in re.finditer(r'href="([^"]*)"[^>]*>([^<]*)<', html):
            qs = dict(re.findall(r"([^?=&]+)=([^&]*)", m.group(1)))
            if not qs.get("idcal"):
                continue
            out.append({"numero": m.group(2).strip(),
                        "idcal": qs["idcal"], "idunico": qs.get("idunico", "")})
        return out

    def circuitos(self, arruamento, numero):
        """Códigos de circuito da morada (A=alimentares, E=embalagens, ...)."""
        html = self._ajax({"keyword": arruamento, "type": "circuito",
                           "numeropolicia": numero,
                           "freguesia": "", "tipoarruamento": ""})
        m = re.search(r"set_circuito\('([^']*)'", html)
        return [c.strip() for c in m.group(1).split(",")] if m else []

    def pdf(self, idcal, idunico, arruamento, numero):
        """PDF do calendário anual da morada."""
        raw, ctype = self._pedido(
            BASE.format(year=self.year) + f"/cal{self.year}.php",
            params={"idcal": idcal, "idunico": idunico,
                    "type": f"logcircuito{self.year}",
                    "morada": arruamento, "numeropolicia": numero})
        if "pdf" not in ctype:
            raise MaiambienteError(f"a resposta não é um PDF ({ctype})")
        return raw


# ---------------------------------------------------- atalhos de conveniência
def procurar_arruamento(keyword, year, cliente=None):
    return (cliente or Cliente(year)).arruamentos(keyword)


def procurar_numeros(arruamento, year, cliente=None):
    return (cliente or Cliente(year)).numeros(arruamento)


def obter_circuitos(arruamento, numero, year, cliente=None):
    return (cliente or Cliente(year)).circuitos(arruamento, numero)


def descarregar_pdf(idcal, idunico, arruamento, numero, year, cliente=None):
    return (cliente or Cliente(year)).pdf(idcal, idunico, arruamento, numero)

# ------------------------------ calendario.py
import datetime as dt
import io
import re
import struct
import zlib
from collections import Counter

from PIL import Image, ImageChops


# blocos de mês na imagem: 3 linhas x 4 colunas, grupo mais à direita = Jan/Fev/Mar
MONTH_GRID = [[10, 7, 4, 1],
              [11, 8, 5, 2],
              [12, 9, 6, 3]]

_IMG_RE = re.compile(rb"/Subtype\s*/Image(?:.{0,600}?)>>\s*stream\r?\n", re.S)


class CalendarioError(Exception):
    """O PDF não tem o formato esperado."""


# ------------------------------------------------------------- PDF -> imagens
def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def _wrap_png(idat, w, h):
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)   # 8 bpc, tipo 2 = RGB
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", idat) + _chunk(b"IEND", b""))


def imagens_do_pdf(pdf_bytes):
    """Imagens RGB do PDF (só o caso /FlateDecode + /Predictor 15 + DeviceRGB)."""
    for m in _IMG_RE.finditer(pdf_bytes):
        # limita a leitura do dicionário a ESTE objeto: apanhar o /Length do
        # objeto anterior trunca o stream e a imagem sai corrompida
        ini = pdf_bytes.rfind(b" obj", 0, m.start())
        head = pdf_bytes[ini if ini >= 0 else max(0, m.start() - 600):m.end()]

        def val(key, default=None):
            g = re.search((r"/%s\s+(\d+)" % key).encode(), head)
            return int(g.group(1)) if g else default

        w, h = val("Width"), val("Height")
        if not w or not h or val("BitsPerComponent", 8) != 8:
            continue
        if (b"/FlateDecode" not in head or b"/DeviceRGB" not in head
                or re.search(rb"/Predictor\s+15", head) is None):
            continue
        length = val("Length")
        if length:
            raw = pdf_bytes[m.end():m.end() + length]
        else:
            raw = pdf_bytes[m.end():pdf_bytes.find(b"endstream", m.end())]
        try:
            yield Image.open(io.BytesIO(_wrap_png(raw, w, h))).convert("RGB")
        except Exception:
            continue


def texto_do_pdf(pdf_bytes):
    """Texto dos content streams — chega para o nome do PNG e os circuitos."""
    out = []
    for m in re.finditer(rb"stream\r?\n", pdf_bytes):
        fim = pdf_bytes.find(b"endstream", m.end())
        try:
            data = zlib.decompress(pdf_bytes[m.end():fim])
        except Exception:
            continue
        if b"Tj" not in data and b"TJ" not in data:
            continue
        for t in re.finditer(rb"\((?:\\.|[^\\()])*\)", data):
            s = re.sub(rb"\\([()\\])", rb"\1", t.group(0)[1:-1])
            out.append(s.decode("latin-1"))
    return "\n".join(out)


def assinatura(pdf_bytes):
    """
    Identificação do calendário.

    `png` é o nome do bitmap embutido (ex.: 20502edbd9f2_2026.png). Como o
    calendário é do circuito, esse nome funciona como chave de cache: se não
    mudou, o calendário não mudou e não é preciso reprocessar nada.
    """
    txt = texto_do_pdf(pdf_bytes)
    png = re.search(r"([0-9a-f]{6,}_\d{4}\.png)", txt)
    circ = re.findall(r"[A-Z]{1,2}\d+\.\d+_\d{4}", txt)
    morada = re.search(r"^(.+?,\s*\d.*)$", txt, re.M)
    return {"png": png.group(1) if png else None,
            "circuitos": sorted(set(circ)) or None,
            "morada": morada.group(1).strip() if morada else None}


# ------------------------------------------------------------ leitura da grelha
def classificar(cor, _cache={}):
    """Nome do fluxo cuja cor está a menos de TOL (distância L1), ou None."""
    v = _cache.get(cor)
    if v is None:
        melhor, d = None, TOL
        for nome, c in PALETTE.items():
            dd = abs(cor[0] - c[0]) + abs(cor[1] - c[1]) + abs(cor[2] - c[2])
            if dd < d:
                melhor, d = nome, dd
        v = _cache[cor] = melhor
    return v


def _mascara(im):
    """Imagem 'L' a 255 onde o pixel é uma cor da paleta."""
    w, h = im.size
    acc = Image.new("L", (w, h), 0)
    for c in PALETTE.values():
        r, g, b = ImageChops.difference(im, Image.new("RGB", (w, h), c)).split()
        s = ImageChops.add(ImageChops.add(r, g), b)       # L1, satura em 255
        acc = ImageChops.lighter(acc, s.point(lambda v: 255 if v < TOL else 0))
    return acc


def _componentes(mask, margem_esq):
    """Componentes ligados, por corridas de bytes (regex em C) + union-find."""
    w, h = mask.size
    data = mask.tobytes()
    pai = [0]

    def raiz(x):
        while pai[x] != x:
            pai[x] = pai[pai[x]]
            x = pai[x]
        return x

    def unir(a, b):
        ra, rb = raiz(a), raiz(b)
        if ra != rb:
            pai[max(ra, rb)] = min(ra, rb)

    corrida = re.compile(b"\xff+")
    ant, caixas = [], {}
    for y in range(h):
        linha = data[y * w:(y + 1) * w]
        atual = []
        for m in corrida.finditer(linha, margem_esq):
            x0, x1 = m.start(), m.end() - 1
            lbl = None
            for px0, px1, plbl in ant:
                if px1 < x0:
                    continue
                if px0 > x1:
                    break
                if lbl is None:
                    lbl = plbl
                else:
                    unir(lbl, plbl)
            if lbl is None:
                lbl = len(pai)
                pai.append(lbl)
            atual.append((x0, x1, lbl))
            cx = caixas.get(lbl)
            if cx is None:
                caixas[lbl] = [x0, y, x1, y]
            else:
                cx[0] = min(cx[0], x0)
                cx[2] = max(cx[2], x1)
                cx[3] = y
        ant = atual

    final = {}
    for lbl, (x0, y0, x1, y1) in caixas.items():
        r = raiz(lbl)
        f = final.get(r)
        if f is None:
            final[r] = [x0, y0, x1, y1]
        else:
            f[0] = min(f[0], x0); f[1] = min(f[1], y0)
            f[2] = max(f[2], x1); f[3] = max(f[3], y1)
    return list(final.values())


def _agrupar(vals, tol):
    vals = sorted(vals)
    g = [[vals[0]]]
    for v in vals[1:]:
        if v - g[-1][-1] <= tol:
            g[-1].append(v)
        else:
            g.append([v])
    return [sum(x) / len(x) for x in g]


def _mediana(v):
    v = sorted(v)
    return v[len(v) // 2]


def _barras_dos_meses(im):
    """
    Caixas das 12 barras verde-escuras com o nome do mês.

    São a âncora da grelha: dizem em que banda (linha de blocos) e em que grupo
    (coluna de blocos) está cada mês, sem depender de haver círculos. Assim o
    alinhamento não se estraga em circuitos que não recolham a algum dia da
    semana.
    """
    w, h = im.size
    r, g, b = ImageChops.difference(im, Image.new("RGB", (w, h), TEAL)).split()
    mask = ImageChops.add(ImageChops.add(r, g), b).point(
        lambda v: 255 if v < 40 else 0)
    barras = []
    for x0, y0, x1, y1 in _componentes(mask, 0):
        bw, bh = x1 - x0 + 1, y1 - y0 + 1
        if bh < h * 0.2 or bh > h * 0.45 or bw > bh * 0.25 or bw < 15:
            continue
        barras.append((x0, y0, x1, y1))
    if len(barras) != 12:
        raise CalendarioError(
            f"esperava 12 barras de mês, encontrei {len(barras)}")
    bandas = sorted({b[1] for b in barras})
    grupos = sorted({b[0] for b in barras})
    bandas = _agrupar(bandas, 40)
    grupos = _agrupar(grupos, 40)
    if len(bandas) != 3 or len(grupos) != 4:
        raise CalendarioError(
            f"barras em {len(bandas)} bandas x {len(grupos)} grupos")
    out = {}
    for x0, y0, x1, y1 in barras:
        br = min(range(3), key=lambda i: abs(bandas[i] - y0))
        bc = min(range(4), key=lambda i: abs(grupos[i] - x0))
        out[(br, bc)] = (x0, y0, x1, y1)
    if len(out) != 12:
        raise CalendarioError("barras de mês sobrepostas")
    return out


def _encaixar(valor, candidatos, tol):
    """Ajusta `valor` ao candidato mais próximo, se estiver a menos de `tol`."""
    if not candidatos:
        return valor
    melhor = min(candidatos, key=lambda c: abs(c - valor))
    return melhor if abs(melhor - valor) <= tol else valor


def ler_calendario(pdf_bytes, year):
    """
    Devolve ({datetime.date: [fluxos]}, [avisos]).

    Levanta CalendarioError se a grelha deixar de ser reconhecível — o sinal de
    que a Maiambiente mudou o desenho do calendário.
    """
    im, melhor = None, -1
    for cand in imagens_do_pdf(pdf_bytes):
        cores = cand.getcolors(1 << 20) or []
        score = sum(n for n, c in cores if classificar(c))
        if score > melhor:
            im, melhor = cand, score
    if im is None:
        raise CalendarioError("não encontrei a imagem do calendário no PDF")

    w, h = im.size
    margem = int(w * 0.05)                      # coluna da legenda, à esquerda
    circulos = []
    for x0, y0, x1, y1 in _componentes(_mascara(im), margem):
        ww, hh = x1 - x0 + 1, y1 - y0 + 1
        if ww < 25 or hh < 25 or abs(ww - hh) > 10:
            continue
        circulos.append(((x0 + x1) / 2.0, (y0 + y1) / 2.0))
    if len(circulos) < 100:
        raise CalendarioError(f"só detetei {len(circulos)} círculos — o formato mudou?")

    barras = _barras_dos_meses(im)
    altura_barra = _mediana([b[3] - b[1] + 1 for b in barras.values()])
    # na barra cabem 7 linhas de dias com uma margem igual em cima e em baixo
    passo_barra = altura_barra * 0.1435

    linhas = _agrupar([c[1] for c in circulos], 15)
    colunas = _agrupar([c[0] for c in circulos], 15)

    def passo(vals, referencia):
        difs = [d for d in (vals[i + 1] - vals[i] for i in range(len(vals) - 1))
                if referencia * 0.85 < d < referencia * 1.15]
        return _mediana(difs) if difs else referencia

    row_pitch = passo(linhas, passo_barra)
    col_pitch = passo(colunas, passo_barra)

    rad = int(col_pitch * 0.30)                 # quadrado inscrito no círculo
    area = (2 * rad + 1) ** 2

    def amostra(cx, cy):
        """Fluxos presentes na célula (cada um com >=15% dos pixels), ou []."""
        if not (rad <= cx < w - rad and rad <= cy < h - rad):
            return []
        cnt = Counter()
        for n, cor in (im.crop((cx - rad, cy - rad, cx + rad + 1,
                                cy + rad + 1)).getcolors(1 << 16) or []):
            f = classificar(cor)
            if f:
                cnt[f] += n
        tot = sum(cnt.values())
        if tot < area * 0.25:                   # célula branca: sem recolha
            return []
        return [k for k, v in cnt.most_common() if v / tot >= 0.15]

    eventos, avisos = {}, []
    for (br, bc), (bx0, by0, _bx1, by1) in sorted(barras.items()):
        month = MONTH_GRID[br][bc]
        # linha 0 (segunda) e coluna da semana 0, ancoradas na barra do mês e
        # depois encaixadas nos círculos que realmente existem
        y_seg = _encaixar(by0 + ((by1 - by0 + 1) - 6 * row_pitch) / 2.0,
                          linhas, row_pitch * 0.4)
        x_sem0 = _encaixar(bx0 - col_pitch, colunas, col_pitch * 0.4)

        primeiro = dt.date(year, month, 1)
        segunda = primeiro - dt.timedelta(days=primeiro.weekday())
        for row in range(7):                                  # seg..dom
            cy = int(round(y_seg + row * row_pitch))
            for semana in range(6):                           # no máximo 6 semanas
                fluxos = amostra(int(round(x_sem0 - semana * col_pitch)), cy)
                if not fluxos:
                    continue
                d = segunda + dt.timedelta(days=7 * semana + row)
                if d not in eventos or len(fluxos) > len(eventos[d]):
                    eventos[d] = fluxos
    if not eventos:
        raise CalendarioError("não extraí nenhuma recolha do calendário")
    return eventos, avisos


# ------------------------------------------------------------------ exportação
def para_ics(eventos, nome="Recolha de resíduos (Maiambiente)", hora="14:00"):
    """iCalendar com um evento por fluxo e por dia."""
    hh, mm = (int(x) for x in hora.split(":"))
    agora = dt.datetime.now(dt.timezone.utc)
    linhas = ["BEGIN:VCALENDAR", "VERSION:2.0",
              "PRODID:-//ha-maiambiente//PT", "CALSCALE:GREGORIAN",
              f"X-WR-CALNAME:{nome}", "X-WR-TIMEZONE:Europe/Lisbon"]
    for d in sorted(eventos):
        for f in eventos[d]:
            cab = ["BEGIN:VEVENT", f"UID:{d:%Y%m%d}-{f}@maiambiente",
                   f"DTSTAMP:{agora:%Y%m%dT%H%M%SZ}"]
            if f == "sem_recolha":
                linhas += cab + [
                    f"DTSTART;VALUE=DATE:{d:%Y%m%d}",
                    f"DTEND;VALUE=DATE:{d + dt.timedelta(days=1):%Y%m%d}",
                    f"SUMMARY:{LABELS[f]}", "END:VEVENT"]
            else:
                s = dt.datetime.combine(d, dt.time(hh, mm))
                linhas += cab + [
                    f"DTSTART;TZID=Europe/Lisbon:{s:%Y%m%dT%H%M%S}",
                    f"DTEND;TZID=Europe/Lisbon:{s + dt.timedelta(hours=1):%Y%m%dT%H%M%S}",
                    f"SUMMARY:{LABELS[f]}", f"CATEGORIES:{f}", "END:VEVENT"]
    linhas.append("END:VCALENDAR")
    return "\r\n".join(linhas) + "\r\n"
