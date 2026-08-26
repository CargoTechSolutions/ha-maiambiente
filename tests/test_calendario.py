"""Testes do leitor do calendário, sobre um PDF sintético."""

import datetime as dt
import pathlib
import sys
import unittest

# APPEND, never insert(0): custom_components/maiambiente holds a calendar.py
# (the HA platform), which would shadow the stdlib `calendar` module for
# everything imported afterwards - including requests, via email.utils.
sys.path.append(
    str(
        pathlib.Path(__file__).resolve().parent.parent
        / "custom_components"
        / "maiambiente"
    )
)
sys.path.append(str(pathlib.Path(__file__).resolve().parent))

from fixtures import desenhar, para_pdf
from lib.calendario import (
    CalendarioError,
    assinatura,
    ler_calendario,
    para_ics,
    texto_do_pdf,
)

ANO = 2026

# um circuito realista: um fluxo por dia, vidro à quinta uma vez por mês
SEMANAL = {
    0: ["indiferenciados"],
    1: ["papel"],
    2: ["alimentares"],
    3: [],
    4: ["embalagens"],
    5: ["alimentares"],
    6: [],
}
DUPLOS = {
    dt.date(ANO, 12, 23): ["alimentares", "embalagens"],
    dt.date(ANO, 12, 29): ["papel", "vidro"],
}
SEM_RECOLHA = {dt.date(ANO, 12, 25)}
VIDRO = {
    dt.date(ANO, m, 1) + dt.timedelta(days=(3 - dt.date(ANO, m, 1).weekday()) % 7 + 21)
    for m in range(1, 13)
}


def horario(d):
    if d.year != ANO:
        return []
    if d in DUPLOS:
        return DUPLOS[d]
    if d in SEM_RECOLHA:
        return ["sem_recolha"]
    if d in VIDRO:
        return ["vidro"]
    return SEMANAL[d.weekday()]


class TestCalendario(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pdf = para_pdf(desenhar(ANO, horario), "abcdef123456_2026.png AD2.07_2026")

    def test_le_o_horario_todo(self):
        eventos, avisos = ler_calendario(self.pdf, ANO)
        self.assertEqual(avisos, [])
        esperado = {
            d: horario(d)
            for d in (dt.date(ANO, 1, 1) + dt.timedelta(days=i) for i in range(365))
            if horario(d)
        }
        obtido = {d: sorted(v) for d, v in eventos.items() if d.year == ANO}
        self.assertEqual(obtido, {d: sorted(v) for d, v in esperado.items()})

    def test_dias_com_dois_fluxos(self):
        eventos, _ = ler_calendario(self.pdf, ANO)
        for d, fluxos in DUPLOS.items():
            self.assertEqual(sorted(eventos[d]), sorted(fluxos), d)

    def test_dia_sem_recolha(self):
        eventos, _ = ler_calendario(self.pdf, ANO)
        self.assertEqual(eventos[dt.date(ANO, 12, 25)], ["sem_recolha"])

    def test_domingo_e_quinta_sem_circulo(self):
        eventos, _ = ler_calendario(self.pdf, ANO)
        self.assertNotIn(dt.date(ANO, 8, 30), eventos)  # domingo
        self.assertNotIn(dt.date(ANO, 8, 6), eventos)  # quinta sem vidro

    def test_assinatura(self):
        meta = assinatura(self.pdf)
        self.assertEqual(meta["png"], "abcdef123456_2026.png")
        self.assertIn("AD2.07_2026", meta["circuitos"])

    def test_texto_nao_descomprime_o_bitmap(self):
        """O extractor de texto tem de ignorar os streams de imagem.

        Descomprimi-los custa dezenas de megabytes e faz o regex de texto
        encontrar milhões de falsos positivos dentro do ruído binário. Num PDF
        real de 960 KB isso chegou a 1,2 GB e 20 segundos, e era o que punha o
        Home Assistant a ser morto pelo OOM killer.
        """
        txt = texto_do_pdf(self.pdf)
        self.assertIn("abcdef123456_2026.png", txt)
        self.assertLess(
            len(txt),
            20_000,
            f"o texto extraído tem {len(txt)} chars: o bitmap voltou a ser "
            "descomprimido",
        )

    def test_ics(self):
        eventos, _ = ler_calendario(self.pdf, ANO)
        ics = para_ics(eventos)
        self.assertTrue(ics.startswith("BEGIN:VCALENDAR"))
        self.assertIn("SUMMARY:Papel e cartão", ics)
        self.assertEqual(
            ics.count("BEGIN:VEVENT"), sum(len(v) for v in eventos.values())
        )

    def test_pdf_invalido(self):
        with self.assertRaises(CalendarioError):
            ler_calendario(b"%PDF-1.4\nnada aqui\n", ANO)


class TestCircuitoComDomingo(unittest.TestCase):
    """Um circuito que recolha aos domingos não pode partir o alinhamento."""

    def test_todos_os_dias(self):
        pdf = para_pdf(
            desenhar(ANO, lambda d: ["indiferenciados"] if d.year == ANO else [])
        )
        eventos, _ = ler_calendario(pdf, ANO)
        do_ano = [d for d in eventos if d.year == ANO]
        self.assertEqual(len(do_ano), 365)


if __name__ == "__main__":
    unittest.main()
