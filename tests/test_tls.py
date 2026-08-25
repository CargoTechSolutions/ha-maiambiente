"""Guards for the pinned TLS intermediate.

These are offline tests. They exist because the failure they catch is silent:
the pinned certificate simply expires one day and every install stops being
able to reach Maiambiente, with nothing in the repo having changed.
"""

import datetime as dt
import pathlib
import ssl
import sys
import unittest

# APPEND, never insert(0) - see the note in test_calendario.py.
sys.path.append(
    str(
        pathlib.Path(__file__).resolve().parent.parent
        / "custom_components"
        / "maiambiente"
    )
)

from lib import tls

# how much warning we want before the pinned certificate stops working
MARGEM = dt.timedelta(days=60)


def _certificados():
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.load_verify_locations(cadata=tls.INTERMEDIATE_PEM)
    return ctx.get_ca_certs()


class TestIntermediario(unittest.TestCase):
    def test_pem_e_valido_e_unico(self):
        certs = _certificados()
        self.assertEqual(len(certs), 1, "esperava exatamente um certificado fixado")

    def test_e_o_intermediario_certo(self):
        (cert,) = _certificados()
        subject = {k: v for rdn in cert["subject"] for k, v in rdn}
        issuer = {k: v for rdn in cert["issuer"] for k, v in rdn}
        self.assertEqual(subject["commonName"], "GlobalSign GCC R6 AlphaSSL CA 2025")
        # tem de encadear numa root que já é de confiança em qualquer bundle
        self.assertEqual(issuer["organizationalUnitName"], "GlobalSign Root CA - R6")

    def test_nao_esta_perto_de_expirar(self):
        (cert,) = _certificados()
        expira = dt.datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z")
        restam = expira - dt.datetime.now()
        self.assertGreater(
            restam,
            MARGEM,
            f"o intermediário fixado em lib/tls.py expira a {expira:%Y-%m-%d} "
            f"({restam.days} dias): refrescar já, antes que as instalações "
            f"deixem de falar com a Maiambiente. Ver a docstring de lib/tls.py.",
        )

    def test_contexto_mantem_verificacao_ligada(self):
        ctx = tls.tls_context()
        self.assertEqual(ctx.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(ctx.check_hostname)


if __name__ == "__main__":
    unittest.main()
