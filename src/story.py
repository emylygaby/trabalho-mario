"""Textos das telas e fontes da apresentação."""
STAGES = [
    {
        "label": "O ponto de partida",
        "title": "O que os dados revelam sobre as mortes no trânsito?",
        "message": "Londrina · 2025 | Da pergunta à evidência, com cada decisão documentada."
    },
    {
        "label": "Perguntas e unidade",
        "title": "Primeiro definimos o que queríamos medir",
        "message": "A unidade planejada é a vítima fatal; uma linha da PRF representa uma ocorrência."
    },
    {
        "label": "Busca das fontes",
        "title": "As fontes se complementam, mas têm coberturas diferentes",
        "message": "CMTU responde ao perfil municipal; PRF permite explorar ocorrências em rodovias federais."
    },
    {
        "label": "Qualidade encontrada",
        "title": "Antes dos gráficos, verificamos a qualidade",
        "message": "Codificação, decimais, sobreposição de arquivos e divergências no relatório exigiram decisões explícitas."
    },
    {
        "label": "ETL e banco",
        "title": "Transformamos os dados com rastreabilidade",
        "message": "Brutos preservados → validação → tratamento → auditoria → SQLite → indicadores."
    },
    {
        "label": "Fatores de risco",
        "title": "Sinalização e normas lideram; frequência e peso contam histórias diferentes",
        "message": "23 casos associados a desrespeito à sinalização e normas gerais; 214 pontos na avaliação do PVT."
    },
    {
        "label": "Perfil das vítimas",
        "title": "Ocupantes de motocicleta são a maioria das vítimas fatais",
        "message": "37 de 59 vítimas eram ocupantes de motocicleta; 51 eram homens."
    },
    {
        "label": "Quando aconteceram",
        "title": "Sábado e noite concentram as maiores contagens",
        "message": "12 vítimas em sinistros aos sábados; 23 no período noturno, conforme os agregados municipais."
    },
    {
        "label": "Complemento PRF",
        "title": "A PRF acrescenta detalhe, dentro de seu próprio recorte",
        "message": "183 ocorrências e 3 mortos registrados no arquivo de 2025 para Londrina; contagens distintas da CMTU."
    },
    {
        "label": "Respostas e limites",
        "title": "Respondemos às perguntas e delimitamos o alcance das respostas",
        "message": "Prioridades descritivas: sinalização e normas, CNH, álcool e proteção dos usuários de motocicleta."
    }
]

SOURCES = [
    {
        "Fonte": "CMTU / PVT — relatório 2025",
        "Unidade": "Agregados de óbitos/casos; categorias publicadas",
        "Cobertura": "Município e órgãos integrados pela CMTU",
        "Uso": "Fonte principal: fatores, perfil e tempo",
        "Situação": "PDF obtido; transcrição conferida"
    },
    {
        "Fonte": "PRF — seis CSVs anuais",
        "Unidade": "Uma ocorrência por linha; número de mortos é uma coluna",
        "Cobertura": "Rodovias federais; filtro Londrina/PR",
        "Uso": "Exploração complementar; 2021–2026",
        "Situação": "Carregada; 2026 parcial até setembro"
    },
    {
        "Fonte": "Recorte Londrina 2020–2026",
        "Unidade": "Ocorrência sem identificador PRF",
        "Cobertura": "Recorte fornecido; proveniência não comprovada",
        "Uso": "Complementa 2020; confere sobreposição",
        "Situação": "Carregado com precedência dos anuais"
    },
    {
        "Fonte": "Perfil de Londrina — 2024",
        "Unidade": "Agregados mensais Detran/PM/BPRv",
        "Cobertura": "A nota exclui PRF e SESA",
        "Uso": "Verificação de cobertura; não somado",
        "Situação": "PDF obtido; não integra indicadores de 2025"
    },
    {
        "Fonte": "SIM / DATASUS e PRF por pessoa",
        "Unidade": "Óbito / pessoa; bases previstas no Canvas",
        "Cobertura": "Exigiria harmonização territorial e temporal",
        "Uso": "Próximos passos",
        "Situação": "Não fornecidos; não carregados"
    }
]
