"""Constantes partilhadas: fluxos, cores da legenda e etiquetas."""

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
