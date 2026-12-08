"""Textos, Project Canvas e fontes compartilhados entre o app e o HTML offline."""
from __future__ import annotations


def fmt(n: float | int, digits: int = 0) -> str:
    """Formata números no padrão brasileiro (ponto para milhar, vírgula para decimal)."""
    return f"{n:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


STAGES = [
    {
        "label": "O problema em Londrina",
        "title": "59 pessoas morreram no trânsito de Londrina em 2025",
        "message": "Em 2024 foram 61 óbitos. Os dados municipais e federais ficam separados; esta apresentação reúne o que eles mostram e onde divergem.",
    },
    {
        "label": "Project Canvas",
        "title": "O escopo da investigação em 10 campos",
        "message": "Eixo, problema, perguntas, hipótese, unidade de análise, fontes, indicadores, limitações e público.",
    },
    {
        "label": "Fontes e preparo",
        "title": "Duas bases principais, com coberturas e unidades distintas",
        "message": "Relatório anual da CMTU (agregados municipais de 2025) e Dados Abertos da PRF (ocorrências em rodovias federais, 2020–2026).",
    },
    {
        "label": "P1 · Quem morre",
        "title": "8 em cada 10 vítimas estavam de moto, a pé ou de bicicleta",
        "message": "Usuários vulneráveis somam 49 de 59 óbitos (83,1%); homens representam 86,4% e a faixa de 25 a 49 anos concentra 64,4%.",
    },
    {
        "label": "P2 · Fatores e condutas (PVT)",
        "title": "Sinalização e normas lideram; álcool pesa mais por caso",
        "message": "No Programa Vida no Trânsito (PVT), desrespeito à sinalização aparece em 23 casos (214 pts); álcool tem 14 casos e 140 pts (10 pts/caso).",
    },
    {
        "label": "P3 · Quando acontecem",
        "title": "Quase 4 em cada 10 óbitos ocorrem à noite",
        "message": "O período noturno soma 23 de 59 óbitos (39,0%). Entre dias da semana isolados, a variação é pequena para n = 59.",
    },
    {
        "label": "P4 · Rodovias federais (PRF)",
        "title": "Quase todas as ocorrências federais de Londrina estão na BR-369",
        "message": "Em 2025, a PRF registrou 183 ocorrências (180 na BR-369) e 3 mortos — número distinto dos 7 óbitos que a CMTU atribui à mesma rodovia.",
    },
    {
        "label": "Respostas e limites",
        "title": "O que os dados respondem hoje e o que falta para ir além",
        "message": "Síntese das quatro perguntas do Canvas, hipótese a testar, limitações previstas e próximos passos.",
    },
]

CANVAS_ROWS = [
    {
        "Campo": "Eixo",
        "Projeto (Segurança Viária · Londrina 2025)": "Mobilidade urbana e segurança viária (interface com saúde pública)",
    },
    {
        "Campo": "Problema",
        "Projeto (Segurança Viária · Londrina 2025)": (
            "Em 2025, 59 pessoas morreram no trânsito de Londrina (61 em 2024). As informações sobre quem morre, "
            "quais condutas aparecem e o que ocorre nas rodovias federais estão espalhadas entre um PDF de agregados "
            "da CMTU e CSVs da PRF com coberturas diferentes, sem leitura integrada."
        ),
    },
    {
        "Campo": "Pergunta principal",
        "Projeto (Segurança Viária · Londrina 2025)": (
            "Quem morre no trânsito de Londrina, quais condutas são registradas com mais frequência e peso "
            "e em que momentos esses óbitos ocorrem (2025)?"
        ),
    },
    {
        "Campo": "Perguntas secundárias",
        "Projeto (Segurança Viária · Londrina 2025)": (
            "(1) Qual o perfil das vítimas por condição no trânsito, sexo e faixa etária? "
            "(2) Quais fatores e condutas têm maior frequência e pontuação no PVT? "
            "(3) Como os óbitos se distribuem por dia da semana e período do dia? "
            "(4) O que os dados da PRF acrescentam nas rodovias federais e onde divergem da CMTU?"
        ),
    },
    {
        "Campo": "Hipótese (opcional)",
        "Projeto (Segurança Viária · Londrina 2025)": (
            "Hipótese gerada nesta análise (a testar): ocupantes de motocicleta estão sobrerrepresentados entre os "
            "mortos no trânsito de Londrina (62,7%) em relação à participação das motos na frota municipal — "
            "testável com dados de frota do SENATRAN/Detran-PR."
        ),
    },
    {
        "Campo": "Unidade de análise",
        "Projeto (Segurança Viária · Londrina 2025)": (
            "Vítima fatal → agregada por categoria (CMTU); ocorrência em rodovia federal → agregada por ano, BR e causa (PRF)."
        ),
    },
    {
        "Campo": "Dados / Fontes",
        "Projeto (Segurança Viária · Londrina 2025)": (
            "Óbitos por perfil, fator, dia e período; ocorrências federais / CMTU (Relatório Anual de Segurança Viária / "
            "PVT 2025) e PRF (Dados Abertos 2020–2026)."
        ),
    },
    {
        "Campo": "Indicadores",
        "Projeto (Segurança Viária · Londrina 2025)": (
            "% de óbitos por condição da vítima (incluindo usuários vulneráveis); % por sexo; óbitos por faixa etária; "
            "% de casos e pontuação PVT por fator (base 59, sobrepostos); óbitos por dia e período; ocorrências e mortos PRF "
            "por ano e BR. Previstos para próxima etapa: taxa por 100 mil hab. (IBGE) e razão óbitos/frota (SENATRAN)."
        ),
    },
    {
        "Campo": "Limitações previstas",
        "Projeto (Segurança Viária · Londrina 2025)": (
            "Agregados em PDF sem microdados (impede cruzar sexo × idade × veículo); ausência de denominador de exposição "
            "(frota/viagens); fatores sobrepostos e 5 laudos toxicológicos pendentes; coberturas e critérios distintos "
            "entre CMTU e PRF (BR-369: 7 × 3); divergência interna na CMTU (58 × 59) e PRF 2026 parcial até setembro."
        ),
    },
    {
        "Campo": "Público",
        "Projeto (Segurança Viária · Londrina 2025)": (
            "Gestores da CMTU e do Programa Vida no Trânsito (PVT), Saúde municipal, pesquisadores e comunidade "
            "(motociclistas, condutores, autoescolas e imprensa)."
        ),
    },
]

LIMITATIONS = [
    ("Sem microdados municipais", "A CMTU publica tabelas agregadas em PDF, o que impede cruzar sexo × idade × tipo de veículo."),
    ("Sem denominador de exposição", "Não há dados de frota circulante ou volume de viagens nesta base; os números descrevem óbitos registrados, não risco individual."),
    ("Fatores sobrepostos e laudos pendentes", "Mais de um fator pode incidir no mesmo caso (percentuais não somam 100%) e 5 casos aguardavam laudo toxicológico."),
    ("Coberturas distintas (CMTU × PRF)", "Na BR-369 em 2025, a CMTU aponta 7 óbitos e o arquivo PRF soma 3 — diferença não reconciliável sem microdados e critérios de acompanhamento."),
    ("Divergência interna e ano parcial", "No PDF da CMTU, a tabela mensal (p. 15) soma 58 óbitos enquanto o texto e as distribuições somam 59; na PRF, 2026 vai só até setembro."),
]

SOURCES = [
    {
        "Fonte": "CMTU / PVT — Relatório 2025",
        "Unidade": "Agregados de óbitos/casos por categoria",
        "Cobertura": "Município de Londrina (órgãos integrados pela CMTU)",
        "Uso": "Fonte principal: perfil, fatores PVT e distribuição temporal",
        "Situação": "PDF oficial transcrito e conferido",
    },
    {
        "Fonte": "PRF — CSVs anuais (2021–2026)",
        "Unidade": "Uma ocorrência por linha (mortos como coluna)",
        "Cobertura": "Rodovias federais em Londrina/PR",
        "Uso": "Exploração complementar por ano, rodovia e causa",
        "Situação": "Carregada; 2026 parcial até setembro",
    },
    {
        "Fonte": "Recorte Londrina 2020–2026",
        "Unidade": "Ocorrência sem identificador PRF original",
        "Cobertura": "Recorte fornecido localmente",
        "Uso": "Complementa 2020; linhas de 2021–2026 não somadas aos anuais",
        "Situação": "Carregado com precedência dos CSVs anuais",
    },
    {
        "Fonte": "Perfil de Londrina — 2024",
        "Unidade": "Agregados mensais Detran/PM/BPRv",
        "Cobertura": "Exclui PRF e SESA conforme nota da publicação",
        "Uso": "Referência de cobertura; não somado aos indicadores de 2025",
        "Situação": "PDF obtido para consulta",
    },
    {
        "Fonte": "SENATRAN, IBGE e SIM/DATASUS",
        "Unidade": "Frota, população e óbitos por pessoa",
        "Cobertura": "Município de Londrina",
        "Uso": "Próximos passos (testar hipótese de frota e taxas populacionais)",
        "Situação": "Não incluídos nesta etapa",
    },
]
