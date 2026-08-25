"""Constantes da integração."""
from datetime import timedelta

DOMAIN = "maiambiente"
PLATFORMS = ["sensor", "binary_sensor", "calendar"]

CONF_RUA = "rua"
CONF_NUMERO = "numero"
CONF_IDCAL = "idcal"
CONF_IDUNICO = "idunico"
CONF_HORA = "hora"

DEFAULT_HORA = "14:00"          # a Maiambiente recolhe a partir das 14h

# de quanto em quanto tempo o coordinator acorda (o cálculo é local e barato)
UPDATE_INTERVAL = timedelta(hours=1)
# de quanto em quanto tempo se vai mesmo buscar o PDF outra vez
REFRESH_PDF = timedelta(days=30)

STORAGE_VERSION = 1
STORAGE_KEY = "maiambiente_{entry_id}"

ICON_URL = "/api/maiambiente/icons"
