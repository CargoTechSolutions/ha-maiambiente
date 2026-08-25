"""TLS chain repair for servicos.maiambiente.pt.

The Maiambiente servers are misconfigured: they present only the leaf
certificate and omit the intermediate that links it to the trusted root.

    leaf   CN = *.maiambiente.pt
    ---- missing link: GlobalSign GCC R6 AlphaSSL CA 2025 ----
    root   GlobalSign Root CA - R6          (in every CA bundle)

Browsers paper over this by fetching the missing intermediate from the URL in
the certificate's Authority Information Access extension. Python does not, so
`requests` fails with CERTIFICATE_VERIFY_FAILED and nothing works.

Supplying the intermediate ourselves fixes it without weakening anything: the
chain still has to terminate at the GlobalSign root that is already trusted,
and the leaf still has to be valid for the host. This is the opposite of
`verify=False` — verification stays fully on.

Refreshing the pinned certificate
---------------------------------
Valid until 2027-05-21. If Maiambiente ever renews under a different
intermediate, the handshake starts failing again and this constant has to be
refreshed from the AIA URL embedded in the leaf:

    openssl s_client -connect servicos.maiambiente.pt:443 \\
            -servername servicos.maiambiente.pt </dev/null 2>/dev/null \\
        | openssl x509 -noout -text | grep -A2 'Authority Information Access'
    curl -s <the CA Issuers URL> | openssl x509 -inform DER -outform PEM

The real fix belongs on their side — the server should send the full chain.
"""

import ssl

# GlobalSign GCC R6 AlphaSSL CA 2025
#   issuer:      OU = GlobalSign Root CA - R6, O = GlobalSign, CN = GlobalSign
#   valid:       2025-05-21 .. 2027-05-21
#   sha256:      A8:83:55:92:31:F8:38:8D:AF:35:CE:41:C8:10:10:40:
#                AE:8F:D9:B6:56:43:42:47:B9:47:5A:F5:92:CC:08:CA
#   source:      http://secure.globalsign.com/cacert/gsgccr6alphasslca2025.crt
INTERMEDIATE_PEM = """\
-----BEGIN CERTIFICATE-----
MIIFjTCCA3WgAwIBAgIRAIN9TriekS/nLK07x2kt3CAwDQYJKoZIhvcNAQELBQAw
TDEgMB4GA1UECxMXR2xvYmFsU2lnbiBSb290IENBIC0gUjYxEzARBgNVBAoTCkds
b2JhbFNpZ24xEzARBgNVBAMTCkdsb2JhbFNpZ24wHhcNMjUwNTIxMDIzNjUyWhcN
MjcwNTIxMDAwMDAwWjBVMQswCQYDVQQGEwJCRTEZMBcGA1UEChMQR2xvYmFsU2ln
biBudi1zYTErMCkGA1UEAxMiR2xvYmFsU2lnbiBHQ0MgUjYgQWxwaGFTU0wgQ0Eg
MjAyNTCCASIwDQYJKoZIhvcNAQEBBQADggEPADCCAQoCggEBAJ/oiu0Bviq52UUE
ADbFWmgu3rC7KDSMoorLN1Wd03McG3Z1aP71DlPCE33838r72Dfuj5M9LXfiQLJp
Au6MwNExmKOzothw4x0zGf5oBYyrCMGm3fBpLPafwYQ3MchBOWMTbf83rKUPLH48
KCJ0MnU8GUl8oA/J81wIvbbKPuNrFf6hvJDccjzc4NyxLz3A89zjV2g5whCg5O0u
9YX4Zxk9JHuc/LvllOJO4waAYLjbWBJkz3rV3ts1SmSYnJqmyRTIjXwQgRvhEYqt
DbRskt0W7M6cPwCze3GTBN2UHNpHkMs3YmVxku68I0aOQn5+uz//fDROP3z1Z/7I
APteRtECAwEAAaOCAV8wggFbMA4GA1UdDwEB/wQEAwIBhjAdBgNVHSUEFjAUBggr
BgEFBQcDAQYIKwYBBQUHAwIwEgYDVR0TAQH/BAgwBgEB/wIBADAdBgNVHQ4EFgQU
xbSTj28r3B5Iv7cQMIXO0bK7SC0wHwYDVR0jBBgwFoAUrmwFo5MT4qLn4tcc1sfw
f8hnU6AwewYIKwYBBQUHAQEEbzBtMC4GCCsGAQUFBzABhiJodHRwOi8vb2NzcDIu
Z2xvYmFsc2lnbi5jb20vcm9vdHI2MDsGCCsGAQUFBzAChi9odHRwOi8vc2VjdXJl
Lmdsb2JhbHNpZ24uY29tL2NhY2VydC9yb290LXI2LmNydDA2BgNVHR8ELzAtMCug
KaAnhiVodHRwOi8vY3JsLmdsb2JhbHNpZ24uY29tL3Jvb3QtcjYuY3JsMCEGA1Ud
IAQaMBgwCAYGZ4EMAQIBMAwGCisGAQQBoDIKAQMwDQYJKoZIhvcNAQELBQADggIB
AB/uvBuZf4CiuSahwiXn4geF52roAH+6jxsEPTXTfb7bbeMDXsYgRRsOTNA70ruZ
Tnz5DfFMuBhNoFhIFb0qR1izdy6VkdKOqFPNF2dOFI1EcnY9l2ory9mrzHqVbrL4
vzUd17FLUVyjTVU7PAv4nxyhnO1GTeT83YlrdRF31NyR6bvZVTEERHmpbWSgeveJ
LRtaMzlGWiLZ8IwkH7o6GH3jp/KPtDW4Npu8w64HrRZdN2pqQhi7+YKwfHM7H+2U
dM1BGN0sjOWMVbMSB9MtCsleS2Mb7TRZEbOHxECJLLIluQypZr7Pol3+hAqrhyKI
k+6y+Da0NeDuWxW59Ku4NvClqW1UFX1SpfNGhzVfp/CH+vPM1tySomx2jE0EnYZu
GwVucXPBsp5nUWqUV9+143glVuS7GTg9hFPjNBInn17HbCoIIQIOzj5Vd9bK3A9U
GxXNpwenDHEalCsD/4eQYDHPhFE7sNe0D/OXu+FAM02VZkARx37Jp4bDdujvgL9P
vZPR3wThvDN1CTU8Bc3xea3yKFAraKcPZLkhReQUAm2VpR+HSJRPlUpYizlF9WkL
h3KcAVCBJWvnOkVwxyU5QJMcnwW95JlOtx+9100GL99jHE5rs3gXp7F4bg8H01QT
9jVOhBBmQ7nQoXuwI0tqal2QUqZz3eeu62CU7xBwtfYR
-----END CERTIFICATE-----
"""

# What to tell the user when even the pinned intermediate no longer helps.
CHAIN_HINT = (
    "TLS verification against servicos.maiambiente.pt failed. Their server "
    "sends an incomplete certificate chain and the intermediate pinned in "
    "lib/tls.py no longer bridges it — it most likely needs refreshing. See "
    "the docstring of that module for how."
)


def tls_context() -> ssl.SSLContext:
    """Default verification, plus the intermediate the server forgets to send."""
    ctx = ssl.create_default_context()
    ctx.load_verify_locations(cadata=INTERMEDIATE_PEM)
    return ctx


def tls_session():
    """A `requests.Session` using :func:`tls_context`, or None without requests."""
    try:
        import requests
        import urllib3
    except ImportError:  # pragma: no cover - urllib fallback path
        return None

    class _Adapter(requests.adapters.HTTPAdapter):
        """Transport adapter that carries our SSL context."""

        def __init__(self, ssl_context, **kwargs):
            self._ssl_context = ssl_context
            super().__init__(**kwargs)

        def init_poolmanager(self, connections, maxsize, block=False, **kwargs):
            self.poolmanager = urllib3.poolmanager.PoolManager(
                num_pools=connections,
                maxsize=maxsize,
                block=block,
                ssl_context=self._ssl_context,
                **kwargs,
            )

    sess = requests.Session()
    sess.mount("https://", _Adapter(tls_context()))
    return sess
