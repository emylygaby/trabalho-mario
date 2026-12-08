from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from src.etl import ROOT, ensure_database, read_table
from src.figures import coordinate_chart, distribution_chart, factor_chart, prf_causes, prf_timeline, sex_chart
from src.maps import build_prf_map_html, classify_ibge_polygon, load_londrina_boundary
from src.story import CANVAS_ROWS, LIMITATIONS, SOURCES, STAGES, fmt

st.set_page_config(page_title="Londrina | Segurança Viária 2025", page_icon="◉", layout="wide", initial_sidebar_state="expanded")

st.html("""<style>
.block-container{max-width:1440px;padding-top:1.8rem;padding-bottom:2rem}
h1{font-size:2.45rem!important;line-height:1.12!important;font-weight:750!important;letter-spacing:-1px!important;max-width:1100px}
h2{font-size:1.45rem!important;letter-spacing:-.3px!important}
h3{font-size:1.12rem!important}
[data-testid="stMetric"]{background:white;border:1px solid #dce5ea;border-top:3px solid #087f8c;padding:18px 20px;border-radius:12px}
[data-testid="stMetricValue"]{font-size:2.05rem!important;font-weight:700}
[data-testid="stMetricLabel"]{color:#526775}
.eyebrow{color:#087f8c;font-size:12px;letter-spacing:2px;font-weight:800;text-transform:uppercase;margin-bottom:10px}
.subtitle{font-size:18px;color:#526775;max-width:1020px;line-height:1.55;margin-bottom:20px}
.insight{background:#e4f2f1;border-left:4px solid #087f8c;border-radius:0 9px 9px 0;padding:15px 19px;margin:10px 0 18px;font-size:16px;line-height:1.55}
.panel{background:white;border:1px solid #dce5ea;border-radius:12px;padding:20px;height:100%;margin-bottom:14px}
.panel .num{font-size:12px;letter-spacing:1px;color:#087f8c;font-weight:800}
.panel h3{margin-top:6px!important;margin-bottom:8px!important}
.panel p{margin-bottom:0;line-height:1.5}
.canvas-table{width:100%;border-collapse:collapse;background:white;border-radius:10px;overflow:hidden;border:1px solid #dce5ea;font-size:15px}
.canvas-table th,.canvas-table td{padding:12px 16px;border-bottom:1px solid #e6edf1;text-align:left;vertical-align:top;line-height:1.45}
.canvas-table th{background:#e4f2f1;color:#172b3a;font-weight:700}
.canvas-table td:first-child{font-weight:700;color:#172b3a;width:210px;background:#f8fbfc}
.process{display:flex;gap:10px;flex-wrap:wrap;margin:18px 0}
.process span{flex:1;background:white;border:1px solid #dce5ea;border-radius:9px;padding:13px;min-width:120px;font-weight:650;font-size:14px}
.process small{display:block;font-weight:400;font-size:12px;color:#607784;margin-top:5px}
.smallprint{font-size:12px;color:#607784;border-top:1px solid #dce5ea;margin-top:18px;padding-top:12px}
button[kind="primary"]{border-radius:7px}
@media print{[data-testid="stSidebar"],header,[data-testid="stToolbar"],button{display:none!important}.block-container{padding:0}}
</style>""")


def insight(text: str):
    st.html(f'<div class="insight">{text}</div>')


def panel(kicker: str, title: str, text: str):
    st.html(f'<div class="panel"><div class="num">{kicker}</div><h3>{title}</h3><p>{text}</p></div>')


def advance(delta: int):
    st.session_state.etapa = max(0, min(len(STAGES) - 1, st.session_state.etapa + delta))


@st.cache_data(show_spinner=False)
def tables(db_path: str, modified: int):
    return {
        name: read_table(name, Path(db_path))
        for name in [
            "prf_ocorrencias",
            "fontes",
            "etl_auditoria",
            "quarentena",
            "sobreposicoes",
            "cmtu_fatores",
            "cmtu_distribuicoes",
            "cmtu_mensal_versoes",
            "cmtu_qualidade",
            "metadata",
        ]
    }


@st.cache_data(show_spinner=False)
def cached_boundary() -> dict:
    return load_londrina_boundary()


@st.cache_data(show_spinner=False)
def cached_ibge_status(db_path: str, modified: int) -> pd.Series:
    df = read_table("prf_ocorrencias", Path(db_path))
    return classify_ibge_polygon(df, cached_boundary())


try:
    with st.spinner("Conferindo fontes e preparando o banco local…"):
        db = ensure_database()
        db_mtime = db.stat().st_mtime_ns
        data = tables(str(db), db_mtime)
        ibge_status = cached_ibge_status(str(db), db_mtime)
    summary = json.loads((ROOT / "data/processed/resumo_etl.json").read_text(encoding="utf-8"))
except Exception as exc:
    st.error(f"Não foi possível preparar os dados: {exc}")
    st.info("Confira os CSVs na raiz e a referência em data/reference. O banco anterior é preservado se uma nova carga falhar.")
    st.stop()

prf = data["prf_ocorrencias"]
factors = data["cmtu_fatores"]
dist = data["cmtu_distribuicoes"]
meta = dict(zip(data["metadata"].key, data["metadata"].value))
total = int(meta["total_cmtu"])
previous_total = int(meta.get("previous_total_cmtu", 61))
pending_tox = int(meta.get("toxicology_pending", 5))

# Derived headline counts from database
cond = dist[dist.dimension.eq("condicao_vitima")].set_index("category")["count"]
sex = dist[dist.dimension.eq("sexo")].set_index("category")["count"]
age = dist[dist.dimension.eq("idade")].set_index("category")["count"]
day = dist[dist.dimension.eq("dia_semana")].set_index("category")["count"]
period = dist[dist.dimension.eq("periodo")].set_index("category")["count"]

motos = int(cond.get("Ocupante de motocicleta", 0))
vulnerable = int(cond.get("Ocupante de motocicleta", 0) + cond.get("Pedestre", 0) + cond.get("Ciclista", 0))
men = int(sex.get("Masculino", 0))
age_25_49 = int(age.get("25–29 anos", 0) + age.get("30–39 anos", 0) + age.get("40–49 anos", 0))
weekend = int(day.get("Sábado", 0) + day.get("Domingo", 0))
night = int(period.get("Noite", 0))

prf_2025 = prf[prf.ano.eq(2025)]
prf_2025_br369 = prf_2025[prf_2025.br.astype(str).eq("369")]
top_prf_cause_series = prf_2025.causa_acidente.dropna().value_counts()
top_prf_cause = top_prf_cause_series.index[0] if len(top_prf_cause_series) else "Não informado"
top_prf_cause_n = int(top_prf_cause_series.iloc[0]) if len(top_prf_cause_series) else 0

if "etapa" not in st.session_state or st.session_state.etapa >= len(STAGES):
    st.session_state.etapa = 0

with st.sidebar:
    st.html('<div class="eyebrow">Observatório de Londrina</div>')
    st.markdown("### Segurança Viária · 2025")
    st.caption("CMTU (PVT) + PRF Dados Abertos")
    mode = st.radio("Modo", ["Apresentação", "Explorar PRF", "Auditoria e dados"], label_visibility="collapsed")
    st.divider()
    if mode.startswith("Apresentação"):
        stage_index = st.selectbox(
            "Etapa da apresentação",
            range(len(STAGES)),
            format_func=lambda n: f"{n + 1:02d} · {STAGES[n]['label']}",
            key="etapa",
        )
        previous, following = st.columns(2)
        previous.button("← Anterior", key="sidebar_previous", disabled=stage_index == 0, on_click=advance, args=(-1,), width="stretch")
        following.button("Próxima →", key="sidebar_following", disabled=stage_index == len(STAGES) - 1, on_click=advance, args=(1,), width="stretch")
        st.caption("Use Anterior e Próxima para navegar. F11 amplia a tela do navegador.")
    st.divider()
    st.caption("Banco local · SQLite")
    st.caption(f"{fmt(len(prf))} ocorrências PRF (2020–2026)")
    st.caption("CMTU e PRF mantêm unidades próprias.")


def source_caption(pages="17–28"):
    url = "https://cmtu.londrina.pr.gov.br/images/conteudo/2026/2025relanualsegviaria-b.pdf"
    st.caption(f"Fonte: [CMTU — Relatório Anual de Segurança Viária 2025]({url}), p. {pages}.")


def stage_opening():
    cols = st.columns(4)
    cols[0].metric(
        "Vítimas fatais (2025)",
        str(total),
        help=f"Em 2024 foram {previous_total} (diferença dentro da variação esperada para n ≈ 60). A tabela mensal da p. 15 soma 58; o texto e as distribuições somam 59.",
    )
    cols[1].metric(
        "Usuários vulneráveis",
        f"{fmt(vulnerable / total * 100, 1)}%",
        help=f"{vulnerable} de {total}: motociclistas ({motos}), pedestres ({int(cond.get('Pedestre', 0))}) e ciclistas ({int(cond.get('Ciclista', 0))}).",
    )
    cols[2].metric(
        "Ocupantes de motocicleta",
        f"{fmt(motos / total * 100, 1)}%",
        help=f"{motos} de {total} vítimas fatais registradas pela CMTU.",
    )
    cols[3].metric(
        "Sexo masculino",
        f"{fmt(men / total * 100, 1)}%",
        help=f"{men} homens e {total - men} mulheres.",
    )
    st.write("")
    a, b = st.columns(2)
    with a:
        panel(
            "EIXO E PROBLEMA",
            "Mobilidade urbana e segurança viária",
            f"Londrina registrou {total} óbitos no trânsito em 2025 ({previous_total} em 2024). "
            "Os dados sobre perfil, condutas e rodovias federais estão separados entre um PDF da CMTU e arquivos CSV da PRF, "
            "sem uma leitura consolidada que ajude a definir prioridades.",
        )
    with b:
        panel(
            "PÚBLICO-ALVO",
            "Para quem esta leitura serve",
            "Gestores da CMTU e do Programa Vida no Trânsito (PVT), equipes da Saúde municipal, "
            "pesquisadores e a comunidade local — em especial motociclistas, condutores e autoescolas.",
        )
    source_caption("15, 17")


def stage_canvas():
    rows_html = "".join(
        f"<tr><td>{r['Campo']}</td><td>{r['Projeto (Segurança Viária · Londrina 2025)']}</td></tr>"
        for r in CANVAS_ROWS
    )
    st.html(
        f"""<table class="canvas-table">
        <thead><tr><th>Campo</th><th>Projeto (Segurança Viária · Londrina 2025)</th></tr></thead>
        <tbody>{rows_html}</tbody>
        </table>"""
    )


def stage_sources_prep():
    cols = st.columns(3)
    cols[0].metric("Linhas PRF examinadas", fmt(summary["csv_rows_scanned"]))
    cols[1].metric("Ocorrências Londrina (2020–2026)", fmt(summary["londrina_rows_retained"]))
    cols[2].metric(
        "Duplicatas do recorte descartadas",
        fmt(summary["redundant_subset_rows"]),
        help="Linhas do recorte 2020–2026 já presentes nos CSVs anuais oficiais; não foram somadas em duplicidade.",
    )
    st.html(
        '<div class="process">'
        "<span>01 · Extrair<small>PDF CMTU + CSVs PRF</small></span>"
        "<span>02 · Validar<small>Encoding, datas e recorte PR</small></span>"
        "<span>03 · Transformar<small>Precedência anual e sinalizações</small></span>"
        "<span>04 · Carregar<small>SQLite local sem JOIN indevido</small></span>"
        "<span>05 · Analisar<small>Indicadores por base</small></span>"
        "</div>"
    )
    st.dataframe(pd.DataFrame(SOURCES[:4]), hide_index=True, width="stretch")
    insight(
        "As bases mantêm granularidades próprias: a CMTU traz agregados municipais de vítimas fatais; "
        "a PRF traz ocorrências em rodovias federais. No PDF da CMTU, a tabela mensal (p. 15) soma 58 óbitos "
        "e as distribuições usadas somam 59 — ambas as séries foram preservadas. "
        "Detalhes técnicos de ETL, hashes e quarentena ficam na aba <b>Auditoria e dados</b>."
    )
    a, b = st.columns(2)
    a.link_button("Abrir relatório oficial da CMTU (PDF)", "https://cmtu.londrina.pr.gov.br/images/conteudo/2026/2025relanualsegviaria-b.pdf", width="stretch")
    b.link_button("Abrir Dados Abertos da PRF", "https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf", width="stretch")


def stage_profile():
    a, b = st.columns([0.85, 1.35])
    with a:
        st.markdown(f"### {fmt(men / total * 100, 1)}% eram homens ({men} de {total})")
        st.plotly_chart(sex_chart(dist), width="stretch", config={"displayModeBar": False}, key="sex")
    with b:
        st.markdown(f"### {fmt(vulnerable / total * 100, 1)}% eram usuários vulneráveis ({vulnerable} de {total})")
        st.plotly_chart(distribution_chart(dist, "condicao_vitima", True), width="stretch", config={"displayModeBar": False}, key="condition")
    st.markdown(f"### {fmt(age_25_49 / total * 100, 1)}% tinham entre 25 e 49 anos ({age_25_49} de {total})")
    st.plotly_chart(distribution_chart(dist, "idade"), width="stretch", config={"displayModeBar": False}, key="age")
    insight(
        f"Motociclistas ({motos}), pedestres ({int(cond.get('Pedestre', 0))}) e ciclistas ({int(cond.get('Ciclista', 0))}) "
        f"respondem por {fmt(vulnerable / total * 100, 1)}% das mortes. "
        "Como ainda não temos a frota circulante por categoria nesta base, esses números não medem risco individual — "
        "e geram a <b>hipótese central a testar</b>: se as motos (62,7% dos óbitos) estão sobrerrepresentadas frente à frota municipal."
    )
    st.caption("Faixas etárias da p. 27 (rótulo +60 mantido como publicado). Sem microdados para cruzar sexo × idade × veículo.")
    source_caption("17, 27")


def stage_factors():
    a, b = st.columns(2)
    with a:
        st.plotly_chart(factor_chart(factors, "reported_percent", 5), width="stretch", config={"displayModeBar": False}, key="factor_frequency")
    with b:
        st.plotly_chart(factor_chart(factors, "weight", 5), width="stretch", config={"displayModeBar": False}, key="factor_weight")
    insight(
        "<b>Álcool</b> aparece em 4º na frequência (14 casos), mas sobe para 3º em pontuação (140 pts — <b>10,0 pts/caso</b>), "
        "acima de <b>Licenciamento</b> (16 casos e 102 pts — <b>6,4 pts/caso</b>). "
        "<b>Avanço de sinal vermelho ou PARE</b> entra no top 5 de pontuação (88 pts), mas não tem frequência publicada no gráfico da CMTU."
    )
    st.caption(
        f"Base: {total} óbitos/casos analisados no Programa Vida no Trânsito (PVT). "
        f"Fatores se sobrepõem (não somam 100%), {pending_tox} casos aguardavam laudo toxicológico, "
        "e CNH/Licenciamento refletem irregularidade documental."
    )
    with st.expander("Ver tabela completa de fatores (frequência publicada, calculada e pontos PVT)"):
        st.dataframe(
            factors[["category", "count", "reported_percent", "percent_calculated", "weight"]].rename(
                columns={
                    "category": "Fator / conduta",
                    "count": "Casos explícitos",
                    "reported_percent": "% publicado",
                    "percent_calculated": "n/59 × 100",
                    "weight": "Pontos PVT",
                }
            ),
            hide_index=True,
            width="stretch",
        )
    source_caption("19–21")


def stage_time():
    a, b = st.columns(2)
    with a:
        st.markdown(f"### Sábado + domingo somam {weekend} óbitos")
        st.plotly_chart(distribution_chart(dist, "dia_semana"), width="stretch", config={"displayModeBar": False}, key="weekday")
    with b:
        st.markdown(f"### Noite soma {night} óbitos ({fmt(night / total * 100, 1)}%)")
        st.plotly_chart(distribution_chart(dist, "periodo"), width="stretch", config={"displayModeBar": False}, key="period")
    insight(
        f"O contraste mais claro está no período do dia: <b>{night} óbitos à noite</b> ({fmt(night / total * 100, 1)}%) "
        f"contra {int(period.get('Madrugada', 0))} na madrugada. "
        "Já entre os dias da semana (5 a 12 óbitos, média 8,4), um teste de aderência (χ² = 4,95; p ≈ 0,55) indica que, "
        f"com n = {total}, a diferença entre dias isolados é compatível com variação ao acaso."
    )
    st.caption("Distribuições associadas ao sinistro. Os rótulos de período seguem a publicação da CMTU (sem faixas horárias explícitas).")
    source_caption("26, 28")


def stage_prf():
    cols = st.columns(3)
    cols[0].metric("Ocorrências PRF · 2025", fmt(len(prf_2025)))
    cols[1].metric(
        "Na BR-369 (2025)",
        fmt(len(prf_2025_br369)),
        help=f"{fmt(len(prf_2025_br369) / len(prf_2025) * 100, 1)}% das ocorrências federais de Londrina em 2025.",
    )
    cols[2].metric(
        "Mortos na BR-369 · PRF × CMTU",
        f"{fmt(prf_2025_br369.mortos.sum())} × 7",
        help="Arquivo PRF soma 3 mortos em Londrina (todos na BR-369); relatório CMTU atribui 7 óbitos à BR-369.",
    )
    a, b = st.columns([1.3, 1])
    with a:
        st.plotly_chart(prf_timeline(prf), width="stretch", config={"displayModeBar": False}, key="timeline")
    with b:
        st.markdown("### O que a PRF acrescenta")
        st.write(
            f"Quase todo o registro federal em Londrina ocorre na **BR-369** ({len(prf_2025_br369)} de {len(prf_2025)} ocorrências em 2025, "
            f"incluindo os {int(prf_2025_br369.mortos.sum())} mortos registrados). "
            f"A causa mais frequente na base PRF em 2025 é **{top_prf_cause}** ({top_prf_cause_n} ocorrências)."
        )
        st.warning(
            "Divergência na BR-369: 3 mortos na PRF vs 7 na CMTU. "
            "A diferença é compatível com critérios distintos de registro (no local × acompanhamento posterior), "
            "mas não pode ser reconciliada sem microdados."
        )
    with st.expander("Ver mapa interativo das ocorrências PRF em Londrina (2025)"):
        map_html = build_prf_map_html(prf_2025, status=ibge_status.loc[prf_2025.index], boundary=cached_boundary())
        st.iframe(map_html, height=480)
        st.caption("Limite municipal oficial do IBGE (4113700). Ocorrências agrupadas em teal; óbitos destacados em laranja. Requer internet para carregar o mapa-base.")
    st.caption("Série PRF: 2020 vem do recorte sem ID original; 2026 é parcial até setembro (não comparar com anos fechados).")


def stage_conclusion():
    r1a, r1b = st.columns(2)
    with r1a:
        panel(
            "P1 · PERFIL",
            "Quem morre?",
            f"{vulnerable} de {total} vítimas ({fmt(vulnerable / total * 100, 1)}%) eram usuários vulneráveis — "
            f"{motos} em motocicletas ({fmt(motos / total * 100, 1)}%). Homens somam {fmt(men / total * 100, 1)}% e a faixa de 25–49 anos reúne {fmt(age_25_49 / total * 100, 1)}%.",
        )
    with r1b:
        panel(
            "P2 · CONDUTAS (PVT)",
            "O que aparece com mais força?",
            "Desrespeito à sinalização e normas gerais lidera (23 casos; 214 pts), seguido por CNH (20 casos; 168 pts). "
            "Álcool tem maior peso médio por caso (140 pts em 14 casos = 10 pts/caso).",
        )
    r2a, r2b = st.columns(2)
    with r2a:
        panel(
            "P3 · TEMPO",
            "Quando ocorrem?",
            f"A noite concentra {night} de {total} óbitos ({fmt(night / total * 100, 1)}%). "
            "Sábado (12) e domingo (11) lideram em contagem, mas a diferença entre dias isolados é compatível com o acaso para n = 59.",
        )
    with r2b:
        panel(
            "P4 · RODOVIAS FEDERAIS",
            "O que a PRF acrescenta?",
            f"Em 2025 foram {len(prf_2025)} ocorrências ({len(prf_2025_br369)} na BR-369), com '{top_prf_cause}' como causa líder ({top_prf_cause_n}). "
            "Os 3 mortos da PRF diferem dos 7 da CMTU na BR-369.",
        )
    insight(
        "<b>Hipótese gerada para a próxima etapa:</b> testar se motociclistas (62,7% dos óbitos) estão sobrerrepresentados "
        "em relação à participação das motos na frota municipal (SENATRAN/Detran-PR)."
    )
    a, b = st.columns(2)
    with a:
        st.markdown("### Limitações previstas")
        for title, detail in LIMITATIONS:
            st.markdown(f"- **{title}:** {detail}")
    with b:
        st.markdown("### Próximos passos")
        st.markdown(
            "- **Obter dados de frota (SENATRAN/Detran-PR)** e população (IBGE) para calcular taxas de exposição e testar a hipótese das motos.\n"
            "- **Solicitar microdados anonimizados à CMTU** para cruzar sexo × idade × veículo × período.\n"
            "- **Harmonizar critérios CMTU × PRF** na BR-369 (definição de óbito no local vs até 30 dias) e esclarecer a diferença 58 × 59."
        )
    source_caption("15, 17–28")


def explore_prf():
    st.html('<div class="eyebrow">Exploração interativa / PRF</div>')
    st.title("Ocorrências federais em Londrina")
    st.caption("Base PRF (2021–2026) + recorte 2020 sem ID original. Os agregados da CMTU não participam destes filtros.")
    a, b, c, d = st.columns([1, 1, 1.3, 1.3])
    years = sorted(prf.ano.unique())
    chosen = a.multiselect("Anos", years, default=[2025], key="filter_years")
    roads = b.multiselect("Rodovias BR", sorted(prf.br.dropna().unique()), key="filter_roads")
    periods = c.multiselect("Período do dia", ["Madrugada", "Manhã", "Tarde", "Noite"], key="filter_periods")
    fatal_only = d.toggle("Apenas com óbito", key="filter_fatal")
    filtered = prf.loc[prf.ano.isin(chosen)].copy()
    if roads:
        filtered = filtered.loc[filtered.br.isin(roads)]
    if periods:
        filtered = filtered.loc[filtered.periodo.isin(periods)]
    if fatal_only:
        filtered = filtered.loc[filtered.fatal.eq(1)]
    if filtered.empty:
        st.info("Nenhuma ocorrência encontrada para esses filtros. Selecione ao menos um ano ou amplie o recorte.")
        return
    if 2026 in chosen:
        st.warning("2026 é parcial até setembro; evite comparar seu total com anos fechados.")
    if 2020 in chosen:
        st.info("2020 vem do recorte local sem ID original PRF.")
    k = st.columns(4)
    k[0].metric("Ocorrências", fmt(len(filtered)))
    k[1].metric("Mortos registrados", fmt(filtered.mortos.sum()))
    k[2].metric("Ocorrências com morto", fmt(filtered.fatal.sum()))
    k[3].metric("Feridos registrados", fmt(filtered.feridos.sum()))
    st.caption("Faixas horárias usadas na PRF: madrugada 00–05h59, manhã 06–11h59, tarde 12–17h59 e noite 18–23h59.")
    tabs = st.tabs(["Causas registradas", "Distribuição espacial", "Dados e exportação"])
    with tabs[0]:
        st.plotly_chart(prf_causes(filtered), width="stretch", key="explore_causes")
        st.caption("Causa registrada pela PRF por ocorrência (classificação própria, distinta dos fatores do PVT).")
    with tabs[1]:
        filt_status = ibge_status.loc[filtered.index]
        inside_n = int(filt_status.eq("Dentro de Londrina").sum())
        outside_n = int(filt_status.eq("Fora de Londrina").sum())
        c1, c2 = st.columns([2, 1])
        map_mode = c1.radio(
            "Visualização espacial",
            ["Mapa interativo (Folium + IBGE)", "Dispersão offline (Plotly)"],
            horizontal=True,
            key="spatial_mode",
        )
        include_out = c2.toggle("Incluir pontos fora do limite IBGE", value=False, key="include_outside_ibge") if outside_n else False

        if map_mode.startswith("Mapa interativo"):
            if inside_n or (include_out and outside_n):
                map_html = build_prf_map_html(
                    filtered,
                    status=filt_status,
                    boundary=cached_boundary(),
                    include_outside=include_out,
                )
                st.iframe(map_html, height=520)
                st.caption(
                    f"Conferência no polígono oficial do IBGE (4113700): {fmt(inside_n)} dentro de Londrina"
                    + (f" · {fmt(outside_n)} fora do limite municipal." if outside_n else ".")
                    + " Óbitos destacados em laranja."
                )
            else:
                st.info("Nenhuma ocorrência dentro do polígono de Londrina para este filtro.")
        else:
            plausible = int(filtered.coordenada_plausivel.sum())
            if plausible:
                st.plotly_chart(coordinate_chart(filtered), width="stretch", key="coords")
                st.caption(f"Dispersão geográfica sem mapa-base ({fmt(plausible)} coordenadas válidas no recorte).")
            else:
                st.info("Nenhuma ocorrência com coordenada válida neste filtro.")

        if outside_n:
            with st.expander(f"Ver ocorrências fora do polígono oficial de Londrina ({fmt(outside_n)})"):
                out_df = filtered.loc[filt_status.eq("Fora de Londrina"), ["ocorrencia_id", "data_inversa", "br", "km", "latitude", "longitude", "causa_acidente", "mortos"]]
                st.dataframe(
                    out_df.rename(
                        columns={
                            "ocorrencia_id": "ID",
                            "data_inversa": "Data",
                            "br": "BR",
                            "km": "KM",
                            "latitude": "Latitude",
                            "longitude": "Longitude",
                            "causa_acidente": "Causa",
                            "mortos": "Mortos",
                        }
                    ),
                    hide_index=True,
                    width="stretch",
                )
    with tabs[2]:
        col_map = {
            "ocorrencia_id": "ID",
            "data_inversa": "Data",
            "horario": "Horário",
            "br": "BR",
            "km": "KM",
            "causa_acidente": "Causa",
            "tipo_acidente": "Tipo",
            "pessoas": "Pessoas",
            "mortos": "Mortos",
            "feridos": "Feridos",
            "fonte_arquivo": "Arquivo",
            "linha_origem": "Linha",
            "inconsistencia_pessoas": "Alerta pessoas",
        }
        st.dataframe(filtered[list(col_map)].rename(columns=col_map), hide_index=True, width="stretch")
        st.download_button(
            "Baixar dados filtrados (CSV)",
            filtered.to_csv(index=False, sep=";").encode("utf-8-sig"),
            "prf_londrina_filtrado.csv",
            "text/csv",
        )


def audit_view():
    st.html('<div class="eyebrow">Auditoria / dados e ETL</div>')
    st.title("Fontes, limpeza e conferência")
    st.caption(f"ETL {summary['etl_version']} · última carga: {summary['created_at'][:19].replace('T', ' ')} · banco SQLite local")
    tabs = st.tabs(["Fontes e cobertura", "Qualidade e limpeza", "Divergências CMTU", "Banco e arquivos"])
    with tabs[0]:
        st.markdown("#### Escopo das bases")
        st.dataframe(pd.DataFrame(SOURCES), hide_index=True, width="stretch")
        st.markdown("#### Arquivos carregados")
        files_df = data["fontes"].copy()
        files_df["Tamanho"] = files_df["bytes"].map(lambda b: f"{b / (1024 * 1024):.1f} MB" if b >= 1024 * 1024 else f"{b / 1024:.0f} KB")
        files_df["Linhas lidas"] = files_df["linhas_lidas"].map(lambda v: fmt(v) if pd.notna(v) else "—")
        files_df["Londrina"] = files_df["linhas_londrina"].map(lambda v: fmt(v) if pd.notna(v) else "—")
        files_df["SHA-256"] = files_df["sha256"].str.slice(0, 12) + "…"
        st.dataframe(
            files_df[["arquivo", "Tamanho", "encoding", "Linhas lidas", "Londrina", "data_min", "data_max", "origem", "SHA-256"]].rename(
                columns={
                    "arquivo": "Arquivo",
                    "encoding": "Formato",
                    "data_min": "Início",
                    "data_max": "Fim",
                    "origem": "Origem",
                }
            ),
            hide_index=True,
            width="stretch",
        )
    with tabs[1]:
        k = st.columns(4)
        k[0].metric("Linhas lidas (CSV)", fmt(summary["csv_rows_scanned"]))
        k[1].metric("Ocorrências retidas", fmt(summary["londrina_rows_retained"]))
        k[2].metric("Duplicatas descartadas", fmt(summary["redundant_subset_rows"]))
        k[3].metric("Alertas de contagem", fmt(summary["inconsistent_people_counts"]))
        st.markdown("#### Regras aplicadas na carga")
        st.dataframe(
            data["etl_auditoria"].rename(
                columns={"arquivo": "Arquivo", "regra": "Regra", "quantidade": "Registros", "acao": "Tratamento"}
            ),
            hide_index=True,
            width="stretch",
        )
        if data["quarentena"].empty:
            st.success("Nenhum registro enviado para quarentena.")
        else:
            st.markdown("#### Quarentena")
            st.dataframe(data["quarentena"], hide_index=True, width="stretch")
        flagged = prf[prf.inconsistencia_pessoas.eq(1) | prf.inconsistencia_feridos.eq(1) | prf.inconsistencia_classificacao.eq(1)]
        if not flagged.empty:
            st.markdown(f"#### Registros mantidos com alerta de contagem ({len(flagged)})")
            st.dataframe(
                flagged[["ocorrencia_id", "data_inversa", "br", "pessoas", "mortos", "feridos", "ilesos", "ignorados", "fonte_arquivo", "linha_origem"]].rename(
                    columns={
                        "ocorrencia_id": "ID",
                        "data_inversa": "Data",
                        "br": "BR",
                        "pessoas": "Pessoas",
                        "mortos": "Mortos",
                        "feridos": "Feridos",
                        "ilesos": "Ilesos",
                        "ignorados": "Ignorados",
                        "fonte_arquivo": "Arquivo",
                        "linha_origem": "Linha",
                    }
                ),
                hide_index=True,
                width="stretch",
            )
        with st.expander("Ver conferência espacial no polígono oficial do IBGE (2020–2026)"):
            status_counts = ibge_status.value_counts().rename_axis("Situação").reset_index(name="Registros")
            st.dataframe(status_counts, hide_index=True, width="stretch")
            st.caption("Malha municipal oficial de Londrina (IBGE 4113700) salva em data/reference/londrina_ibge.geojson.")
        with st.expander(f"Ver sobreposição conferida entre recorte e anuais ({fmt(len(data['sobreposicoes']))} linhas)"):
            st.dataframe(data["sobreposicoes"], hide_index=True, width="stretch")
        with st.expander("Ver resumo técnico do ETL (JSON)"):
            st.json(summary)
    with tabs[2]:
        st.dataframe(
            data["cmtu_qualidade"].rename(columns={"rule": "Achado / regra", "detail": "Detalhe", "page": "Páginas"}),
            hide_index=True,
            width="stretch",
            row_height=90,
        )
        monthly = data["cmtu_mensal_versoes"].rename(columns={"month": "Mês", "version": "Versão", "deaths": "Óbitos", "crashes": "Sinistros"})
        st.markdown("#### Comparação das duas séries mensais no PDF da CMTU")
        st.dataframe(monthly.pivot(index="Mês", columns="Versão", values=["Óbitos", "Sinistros"]), width="stretch")
        st.dataframe(monthly.groupby("Versão")[["Óbitos", "Sinistros"]].sum(), width="stretch")
    with tabs[3]:
        st.markdown("#### Consulta SQL de exemplo no banco local")
        st.code("SELECT ano, COUNT(*) AS ocorrencias, SUM(mortos) AS mortos\nFROM prf_ocorrencias\nGROUP BY ano;", language="sql")
        st.markdown("#### Downloads")
        downloads = [
            ("Banco SQLite completo", db.read_bytes(), "observatorio.sqlite", "application/vnd.sqlite3"),
            ("Fatores PVT (CSV)", data["cmtu_fatores"].to_csv(index=False, sep=";").encode("utf-8-sig"), "cmtu_fatores.csv", "text/csv"),
            ("Distribuições CMTU (CSV)", data["cmtu_distribuicoes"].to_csv(index=False, sep=";").encode("utf-8-sig"), "cmtu_distribuicoes.csv", "text/csv"),
            ("Séries mensais CMTU (CSV)", data["cmtu_mensal_versoes"].to_csv(index=False, sep=";").encode("utf-8-sig"), "cmtu_mensal_versoes.csv", "text/csv"),
            ("Notas de qualidade CMTU (CSV)", data["cmtu_qualidade"].to_csv(index=False, sep=";").encode("utf-8-sig"), "cmtu_qualidade.csv", "text/csv"),
            ("Manifesto de fontes (CSV)", data["fontes"].to_csv(index=False, sep=";").encode("utf-8-sig"), "fontes.csv", "text/csv"),
        ]
        offline = ROOT / "artifacts/APRESENTACAO_OFFLINE.html"
        if offline.exists():
            downloads.append(("Apresentação HTML offline", offline.read_bytes(), offline.name, "text/html"))
        report = ROOT / "data/raw/cmtu_relatorio_2025.pdf"
        if report.exists():
            downloads.append(("Relatório CMTU 2025 (PDF)", report.read_bytes(), report.name, "application/pdf"))
        cols = st.columns(3)
        for idx, (label, payload, fname, mime) in enumerate(downloads):
            cols[idx % 3].download_button(label, payload, fname, mime, key=f"dl_{idx}", width="stretch")


if mode.startswith("Apresentação"):
    stage = STAGES[stage_index]
    st.html(f'<div class="eyebrow">Segurança viária · Londrina 2025 / {stage_index + 1:02d} de {len(STAGES)}</div>')
    st.title(stage["title"])
    st.html(f'<div class="subtitle">{stage["message"]}</div>')
    st.progress((stage_index + 1) / len(STAGES), text=f"Etapa {stage_index + 1} de {len(STAGES)}")
    renderers = [
        stage_opening,
        stage_canvas,
        stage_sources_prep,
        stage_profile,
        stage_factors,
        stage_time,
        stage_prf,
        stage_conclusion,
    ]
    renderers[stage_index]()
    st.divider()
    left, center, right = st.columns([1, 4, 1])
    left.button("← Anterior", disabled=stage_index == 0, on_click=advance, args=(-1,), width="stretch")
    center.caption(f"{stage_index + 1:02d} / {len(STAGES)} · {stage['label']}")
    right.button("Próxima →", type="primary", disabled=stage_index == len(STAGES) - 1, on_click=advance, args=(1,), width="stretch")
elif mode == "Explorar PRF":
    explore_prf()
else:
    audit_view()

st.html('<div class="smallprint">Observatório de Londrina · Segurança viária 2025 · Fontes: CMTU (Relatório PVT 2025) e PRF (Dados Abertos 2020–2026).</div>')
