"""
MCP Prompts — prompts reutilizáveis para exploração e consulta MongoDB.
"""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP


def register_prompts(mcp: FastMCP) -> None:

    @mcp.prompt()
    def explore_database() -> str:
        """Ponto de partida para explorar um banco MongoDB desconhecido."""
        return (
            "Por favor, explore este banco MongoDB seguindo os passos:\n"
            "1. Chame list_databases() para ver os databases disponíveis.\n"
            "2. Para cada database relevante, chame list_collections(database) para ver as collections.\n"
            "3. Para collections interessantes, chame describe_collection(database, collection) "
            "para entender a estrutura dos documentos.\n"
            "4. Chame list_indexes(database, collection) para ver os índices.\n"
            "5. Resuma o modelo de domínio e os padrões de dados que encontrar.\n"
        )

    @mcp.prompt()
    def analyse_collection(database: str, collection: str) -> str:
        """Análise detalhada de uma collection específica."""
        return (
            f"Analise a collection `{database}.{collection}` seguindo os passos:\n"
            f"1. describe_collection('{database}', '{collection}') — "
            "campos inferidos, tipos e frequência de presença.\n"
            f"2. list_indexes('{database}', '{collection}') — índices e sua finalidade.\n"
            f"3. get_collection_stats('{database}', '{collection}') — "
            "contagem de documentos e tamanho.\n"
            f"4. find('{database}', '{collection}', limit=5) — amostra de documentos reais.\n"
            "Forneça um resumo claro do que esta collection armazena e como se relaciona com outras."
        )

    @mcp.prompt()
    def write_query(question: str) -> str:
        """Gera uma query MongoDB a partir de uma pergunta em linguagem natural."""
        return (
            f"O usuário quer responder: \"{question}\"\n\n"
            "Passos:\n"
            "1. Use list_collections() / describe_collection() para entender as collections disponíveis.\n"
            "2. Escreva um filtro find() ou pipeline de agregação eficiente.\n"
            "3. Execute com find() ou aggregate().\n"
            "4. Explique os resultados em linguagem simples.\n"
        )

    @mcp.prompt()
    def write_aggregation(question: str) -> str:
        """Gera um aggregation pipeline MongoDB a partir de uma pergunta analítica."""
        return (
            f"O usuário quer analisar: \"{question}\"\n\n"
            "Passos:\n"
            "1. Use describe_collection() para entender os campos disponíveis.\n"
            "2. Projete um aggregation pipeline usando estágios como "
            "$match, $group, $sort, $project, $lookup.\n"
            "3. Execute com aggregate(database, collection, pipeline).\n"
            "4. Interprete e explique os resultados.\n"
        )

    @mcp.prompt()
    def optimise_query(database: str, collection: str, filter_hint: str = "") -> str:
        """Analisa e sugere otimizações para uma query MongoDB."""
        filter_str = filter_hint or '{"campo": "valor"}'
        return (
            f"Otimize a seguinte query em `{database}.{collection}`:\n"
            f"Filtro: `{filter_str}`\n\n"
            "Passos:\n"
            f"1. list_indexes('{database}', '{collection}') — verifique índices existentes.\n"
            f"2. aggregate('{database}', '{collection}', "
            f'[{{"$explain": {{"verbosity": "executionStats"}}}}, '
            f'{{"$match": {filter_str}}}]) — analise o plano de execução.\n'
            "3. Identifique COLLSCAN (varredura completa) como sinal de índice ausente.\n"
            "4. Sugira índices específicos ou reformulação da query.\n"
        )
