"""Consulta pública da Maiambiente (servicos.maiambiente.pt/calYYYY/).

Encadeamento:
    arruamento -> número de polícia (idcal/idunico) -> circuito -> PDF anual

Notas apanhadas na prática:
  * a pesquisa de arruamento ignora as preposições: "Monte Cruzes" encontra
    "Rua Monte Cruzes (Milheirós)", "Monte das Cruzes" não encontra nada;
  * vários pedidos seguidos devolvem 403 — daí o intervalo mínimo entre pedidos;
  * o calendário é do CIRCUITO, não da morada: moradas do mesmo circuito
    recebem exatamente o mesmo PDF.
"""
import re
import time

from .const import BASE, THROTTLE, UA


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
