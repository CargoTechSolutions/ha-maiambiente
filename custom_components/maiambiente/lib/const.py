"""Shared constants: waste streams, legend colours and labels.

The labels stay in Portuguese on purpose - they are what the user sees in Home
Assistant, and Maiambiente serves a Portuguese municipality.
"""

VERSION = "1.0.2"

# exact RGB values read off the calendar's own legend
PALETTE = {
    "vidro": (91, 160, 50),
    "embalagens": (252, 186, 8),
    "papel": (15, 128, 195),
    "alimentares": (147, 89, 84),
    "jardim": (171, 210, 155),
    "indiferenciados": (178, 178, 178),
    "sem_recolha": (227, 5, 19),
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

# streams that are actual collections (sem_recolha is an exception marker)
FLUXOS = [f for f in LABELS if f != "sem_recolha"]

# fallback MDI icon, for when the bin images are not used
MDI = {
    "vidro": "mdi:bottle-wine-outline",
    "embalagens": "mdi:recycle-variant",
    "papel": "mdi:newspaper-variant-outline",
    "alimentares": "mdi:food-apple-outline",
    "jardim": "mdi:leaf",
    "indiferenciados": "mdi:trash-can-outline",
    "sem_recolha": "mdi:calendar-remove-outline",
}

TEAL = (4, 94, 99)  # dark green of the month bars (the grid anchor)
TOL = 30  # maximum L1 distance to a palette colour
THROTTLE = 1.5  # seconds between requests (the server 403s on bursts)
BASE = "https://servicos.maiambiente.pt/cal{year}"
UA = (
    f"Mozilla/5.0 (compatible; ha-maiambiente/{VERSION}; "
    "+https://github.com/CargoTechSolutions/ha-maiambiente)"
)
