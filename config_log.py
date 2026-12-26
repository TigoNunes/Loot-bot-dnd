import logging
import os


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler()],
)

logger = logging.getLogger("loot")
# LOG_LEVEL controla os detalhes do bot sem ativar o debug das bibliotecas.
nivel = os.getenv("LOG_LEVEL", "INFO").upper()
if nivel in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
    logger.setLevel(nivel)
else:
    logger.setLevel(logging.INFO)
    logger.warning("LOG_LEVEL desconhecido (%r). Usando INFO.", nivel)
