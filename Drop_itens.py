"""Sorteio de itens dos catálogos e aplicação das regras de raridade."""

import random
from pathlib import Path

import pandas as pd

from config_log import logger


ResultadoDrop = tuple[dict[str, object], str]
PASTA_CATALOGOS = Path(__file__).with_name("csv")
FAIXAS_DE_OURO = {
    "Comum": (1, 100),
    "Incomum": (101, 200),
    "Raro": (201, 300),
    "Lendário": (301, 400),
}
BONUS_POR_RARIDADE = {"Incomum": "+1", "Raro": "+2", "Lendário": "+3"}
HABILIDADES = {
    "Raro": "Efeito genérico escolhido pelo mestre",
    "Lendário": "Efeito específico para seu personagem, negociar com o mestre",
}
DESCRICOES_SEM_HABILIDADE = (
    "Nenhuma, pelo menos agora você tem algo para te enfeitar S2",
    "Nenhuma, mas você pode tentar vender para alguém",
    "Nenhuma, mas pelo menos vc conseguiu algo",
)


def carregar_catalogo(nome_arquivo: str) -> pd.DataFrame:
    caminho = PASTA_CATALOGOS / nome_arquivo
    try:
        catalogo = pd.read_csv(caminho)
        if catalogo.empty or "Nome" not in catalogo.columns:
            raise ValueError("O catálogo precisa ter itens e uma coluna Nome.")
    except (OSError, ValueError):
        logger.exception("Falha ao carregar o catálogo %s.", caminho)
        raise
    logger.debug("Catálogo %s carregado com %d itens.", nome_arquivo, len(catalogo))
    return catalogo


def sortear_linha(catalogo: pd.DataFrame) -> dict[str, object]:
    nome = random.choice(catalogo["Nome"].tolist())
    linha = catalogo.loc[catalogo["Nome"] == nome].iloc[0]
    logger.debug("Item sorteado no catálogo: %s.", nome)
    return {str(coluna): valor for coluna, valor in linha.items()}


class DropItens:
    def __init__(self) -> None:
        self.armaduras = carregar_catalogo("Armaduras.csv")
        self.armas = carregar_catalogo("Armas.csv")
        self.consumiveis = carregar_catalogo("Consumiveis.csv")
        self.acessorios = ["Anel", "Colar", "Capa"]
        logger.info("Catálogos de drops carregados.")

    def sorte(self) -> str:
        """Sorteia a raridade em um d100 com chances de 50%, 25%, 15% e 10%."""
        rolagem = random.randint(1, 100)
        if rolagem <= 50:
            raridade = "Comum"
        elif rolagem <= 75:
            raridade = "Incomum"
        elif rolagem <= 90:
            raridade = "Raro"
        else:
            raridade = "Lendário"
        logger.debug("Rolagem de raridade: %d/100 (%s).", rolagem, raridade)
        return raridade

    def _resolver_raridade(self, raridade: str | None) -> str:
        return self.sorte() if raridade is None else raridade

    def drop_random(self, raridade: str | None = None) -> ResultadoDrop | None:
        """Cada uma das cinco categorias tem a mesma chance de ser sorteada."""
        categoria = random.randint(1, 5)
        logger.debug("Rolagem de categoria: %d/5.", categoria)
        match categoria:
            case 1:
                return self.drop_armadura(raridade)
            case 2:
                return self.drop_arma(raridade)
            case 3:
                return self.drop_consumivel(raridade)
            case 4:
                return self.drop_ouro(raridade)
            case 5:
                return self.drop_acessorio(raridade)
        logger.error("Categoria de drop desconhecida: %s.", categoria)
        return None

    def _sortear_equipamento(
        self,
        catalogo: pd.DataFrame,
        categoria: str,
        raridade: str | None,
        campos_bonus: tuple[str, ...],
    ) -> ResultadoDrop:
        raridade = self._resolver_raridade(raridade)
        item = {"Tipo de item": categoria, **sortear_linha(catalogo)}
        if raridade in BONUS_POR_RARIDADE:
            for campo in campos_bonus:
                item[campo] = BONUS_POR_RARIDADE[raridade]
        if raridade in HABILIDADES:
            item["Habilidade"] = HABILIDADES[raridade]
        return item, raridade

    def drop_armadura(self, raridade: str | None = None) -> ResultadoDrop:
        return self._sortear_equipamento(self.armaduras, "Armadura", raridade, ("CA Bônus",))

    def drop_arma(self, raridade: str | None = None) -> ResultadoDrop:
        return self._sortear_equipamento(self.armas, "Arma", raridade, ("Bônus Acerto", "Bônus Dano"))

    def drop_consumivel(self, raridade: str | None = None) -> ResultadoDrop:
        raridade = self._resolver_raridade(raridade)
        linha = sortear_linha(self.consumiveis)
        # O CSV contém uma coluna de efeito para cada raridade.
        item = {
            "Tipo de item": "Consumível",
            "Nome": linha["Nome"],
            "Efeito": linha["Efeito"],
            raridade: linha[raridade],
        }
        return item, raridade

    def drop_ouro(self, raridade: str | None = None) -> ResultadoDrop | None:
        raridade = self._resolver_raridade(raridade)
        if raridade not in FAIXAS_DE_OURO:
            logger.error("Não existe faixa de ouro para a raridade %r.", raridade)
            return None
        minimo, maximo = FAIXAS_DE_OURO[raridade]
        quantidade = random.randint(minimo, maximo)
        logger.debug("Ouro sorteado: %d (faixa de %d a %d).", quantidade, minimo, maximo)
        return {"Tipo de item": "Ouro", "Quantidade": quantidade}, raridade

    def drop_acessorio(self, raridade: str | None = None) -> ResultadoDrop:
        raridade = self._resolver_raridade(raridade)
        item: dict[str, object] = {"Tipo de item": "Acessório", "Acessório": random.choice(self.acessorios)}
        if raridade in HABILIDADES:
            item["Habilidade"] = HABILIDADES[raridade]
        elif raridade in ("Comum", "Incomum"):
            item["Habilidade"] = random.choice(DESCRICOES_SEM_HABILIDADE)
        return item, raridade


if __name__ == "__main__":
    print(DropItens().drop_random())
