"""Registro dos drops entregues pelo Discord."""

import csv
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from config_log import logger


ARQUIVO_HISTORICO = Path(__file__).with_name("historico_drops.csv")
FUSO_DROPS = ZoneInfo("America/Sao_Paulo")
CABECALHO = ("Jogador", "item", "raridade", "data", "hora")


def registrar_drop(jogador: str, nome_item: str, raridade: str, momento: datetime) -> None:
    horario_local = momento.astimezone(FUSO_DROPS)
    registro = (
        jogador,
        nome_item,
        raridade,
        horario_local.strftime("%d/%m/%Y"),
        horario_local.strftime("%H:%M:%S"),
    )
    try:
        with ARQUIVO_HISTORICO.open("a", encoding="utf-8", newline="") as arquivo:
            escritor = csv.writer(arquivo)
            if arquivo.tell() == 0:
                escritor.writerow(CABECALHO)
            escritor.writerow(registro)
    except OSError:
        # O jogador já recebeu o drop. O registro completo permite recuperar a linha.
        logger.exception("Falha ao gravar em %s. Registro: %r", ARQUIVO_HISTORICO, registro)
    else:
        logger.debug("Drop de %s registrado em %s.", jogador, ARQUIVO_HISTORICO)
