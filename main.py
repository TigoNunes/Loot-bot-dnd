"""Comandos de Discord para sorteio e consulta das regras de loot."""

import os
from collections.abc import Callable, Mapping
from datetime import datetime, timezone

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

from config_log import logger
from Drop_itens import DropItens, ResultadoDrop
from historico import registrar_drop


client = commands.Bot(command_prefix="!", intents=discord.Intents.all())
sorteador = DropItens()

RARIDADES: list[app_commands.Choice[str]] = [
    app_commands.Choice(name=nome, value=nome)
    for nome in ("Comum", "Incomum", "Raro", "Lendário")
]


def nome_para_historico(item: Mapping[str, object]) -> str:
    match item["Tipo de item"]:
        case "Ouro":
            return f"{item['Quantidade']} de ouro"
        case "Acessório":
            return str(item["Acessório"])
        case _:
            return str(item["Nome"])


def formatar_resposta(comando: str, item: Mapping[str, object], raridade: str) -> str:
    if comando == "ouro":
        return f"Parabéns! você encontrou {item['Quantidade']} de ouro {raridade}(a)\n"

    if comando == "armadura":
        descricao = "uma armadura"
    elif comando == "acessorio":
        descricao = f"um(a) {item['Acessório']}"
    else:
        descricao = f"um(a) {item['Tipo de item']}"

    # A categoria já está no anúncio. O campo "Tipo" do CSV descreve o equipamento.
    detalhes = [f"{campo}: {valor}" for campo, valor in item.items() if campo != "Tipo de item"]
    anuncio = f"Parabéns! você encontrou {descricao} {raridade}(a)"
    return "\n".join([anuncio, *detalhes]) + "\n"


async def executar_sorteio(
    interaction: discord.Interaction,
    comando: str,
    sortear: Callable[[str | None], ResultadoDrop | None],
    escolha: app_commands.Choice[str] | None,
) -> None:
    raridade_pedida = escolha.value if escolha is not None else None
    jogador = interaction.user.name
    logger.debug("/%s chamado por %s. Raridade solicitada: %s.", comando, jogador, raridade_pedida)
    resultado = sortear(raridade_pedida)
    if resultado is None:
        alvo = "o ouro" if comando == "ouro" else "o item"
        await interaction.response.send_message(f"Não foi possível sortear {alvo} com essa raridade.")
        return

    item, raridade = resultado
    nome_item = nome_para_historico(item)
    momento = datetime.now(timezone.utc)
    await interaction.response.send_message(formatar_resposta(comando, item, raridade))
    logger.info("/%s entregou %s (%s) a %s.", comando, nome_item, raridade, jogador)
    # Só entram no histórico drops cuja resposta foi aceita pelo Discord.
    registrar_drop(jogador, nome_item, raridade, momento)


@client.event
async def on_ready() -> None:
    logger.info("Bot conectado como %s.", client.user)
    try:
        comandos = await client.tree.sync()
    except discord.DiscordException:
        logger.exception("Falha ao sincronizar os comandos com o Discord.")
    else:
        logger.info("%d comandos sincronizados.", len(comandos))


@client.tree.command(name="loot", description="Sorteia um item, podendo escolher a raridade (opcional).")
@app_commands.describe(raridade="Escolha a raridade do item (opcional)")
@app_commands.choices(raridade=RARIDADES)
async def loot(
    interaction: discord.Interaction, raridade: app_commands.Choice[str] | None = None
) -> None:
    await executar_sorteio(interaction, "loot", sorteador.drop_random, raridade)


@client.tree.command(name="armadura", description="Sorteia uma armadura pela raridade escolhida (opcional).")
@app_commands.describe(raridade="Escolha a raridade da armadura (opcional)")
@app_commands.choices(raridade=RARIDADES)
async def armadura(
    interaction: discord.Interaction, raridade: app_commands.Choice[str] | None = None
) -> None:
    await executar_sorteio(interaction, "armadura", sorteador.drop_armadura, raridade)


@client.tree.command(name="arma", description="Sorteia uma arma pela raridade escolhida (opcional).")
@app_commands.describe(raridade="Escolha a raridade da arma (opcional)")
@app_commands.choices(raridade=RARIDADES)
async def arma(
    interaction: discord.Interaction, raridade: app_commands.Choice[str] | None = None
) -> None:
    await executar_sorteio(interaction, "arma", sorteador.drop_arma, raridade)


@client.tree.command(name="consumivel", description="Sorteia um consumível pela raridade escolhida (opcional).")
@app_commands.describe(raridade="Escolha a raridade do consumível (opcional)")
@app_commands.choices(raridade=RARIDADES)
async def consumivel(
    interaction: discord.Interaction, raridade: app_commands.Choice[str] | None = None
) -> None:
    await executar_sorteio(interaction, "consumivel", sorteador.drop_consumivel, raridade)


@client.tree.command(name="ouro", description="Sorteia uma quantidade de ouro pela raridade escolhida (opcional).")
@app_commands.describe(raridade="Escolha a raridade do ouro (opcional)")
@app_commands.choices(raridade=RARIDADES)
async def ouro(
    interaction: discord.Interaction, raridade: app_commands.Choice[str] | None = None
) -> None:
    await executar_sorteio(interaction, "ouro", sorteador.drop_ouro, raridade)


@client.tree.command(name="acessorio", description="Sorteia um acessório pela raridade escolhida (opcional).")
@app_commands.describe(raridade="Escolha a raridade do acessório (opcional)")
@app_commands.choices(raridade=RARIDADES)
async def acessorio(
    interaction: discord.Interaction, raridade: app_commands.Choice[str] | None = None
) -> None:
    await executar_sorteio(interaction, "acessorio", sorteador.drop_acessorio, raridade)


@client.tree.command(name="valores", description="Mostra a Tabela de valores dos itens por raridade.")
async def valores(interaction: discord.Interaction) -> None:
    logger.info("/valores consultado por %s.", interaction.user.name)
    await interaction.response.send_message(
        "Tabela de valores:\n"
        "Comum: 2d20\n"
        "Incomum: 4d20\n"
        "Raro: 6d20\n"
        "Lendário: 8d20\n"
        "Divino: 10d20\n"
    )


@client.tree.command(name="raridades", description="Mostra os bônus de raridade de cada item.")
async def raridades(interaction: discord.Interaction) -> None:
    logger.info("/raridades consultado por %s.", interaction.user.name)
    await interaction.response.send_message(
        "Você pode escolher a raridade no comando ou deixar o bot sortear.\n\n"
        "Comum — equipamento sem bônus de raridade. Ouro de 1 a 100.\n"
        "Incomum — bônus de +1. Ouro de 101 a 200.\n"
        "Raro — bônus de +2. Ouro de 201 a 300.\n"
        "Lendário — bônus de +3. Ouro de 301 a 400.\n\n"
        "Nas armas, o bônus vale para acerto e dano. Nas armaduras, ele aumenta a classe de armadura (CA).\n"
        "Armas, armaduras e acessórios raros ganham uma habilidade escolhida pelo mestre. "
        "Nos lendários, você combina com o mestre uma habilidade específica para seu personagem.\n"
        "Nos consumíveis, a raridade define o efeito. Por exemplo, uma poção de cura comum "
        "recupera 2d4+2 de vida e uma lendária recupera 10d4+20."
    )


if __name__ == "__main__":
    load_dotenv()
    token = os.getenv("TOKEN_BOT")
    if not token:
        logger.error("TOKEN_BOT ausente. Verifique o arquivo .env.")
        raise SystemExit(1)
    logger.info("Iniciando conexão com o Discord...")
    client.run(token, log_handler=None)
