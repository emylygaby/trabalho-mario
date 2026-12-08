from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from src.etl import ROOT, ensure_database, read_table
from src.figures import coordinate_chart, distribution_chart, factor_chart, prf_causes, prf_timeline, sex_chart
from src.story import SOURCES, STAGES

st.set_page_config(page_title="Londrina | Dados que orientam", page_icon="◉", layout="wide", initial_sidebar_state="expanded")

st.html("""<style>
.block-container{max-width:1440px;padding-top:1.8rem;padding-bottom:2rem}
h1{font-size:2.55rem!important;line-height:1.12!important;font-weight:750!important;letter-spacing:-1.2px!important;max-width:1080px}
h2{font-size:1.45rem!important;letter-spacing:-.3px!important}
h3{font-size:1.12rem!important}
[data-testid="stMetric"]{background:white;border:1px solid #dce5ea;border-top:3px solid #087f8c;padding:18px 20px;border-radius:12px}
[data-testid="stMetricValue"]{font-size:2.05rem!important;font-weight:700}
[data-testid="stMetricLabel"]{color:#526775}
.eyebrow{color:#087f8c;font-size:12px;letter-spacing:2px;font-weight:800;text-transform:uppercase;margin-bottom:10px}
.subtitle{font-size:18px;color:#526775;max-width:1000px;line-height:1.6;margin-bottom:20px}
.insight{background:#e4f2f1;border-left:4px solid #087f8c;border-radius:0 9px 9px 0;padding:15px 19px;margin:8px 0 20px;font-size:17px;line-height:1.5}
.panel{background:white;border:1px solid #dce5ea;border-radius:12px;padding:22px;height:100%;margin-bottom:15px}
.panel .num{font-size:12px;letter-spacing:1px;color:#087f8c;font-weight:800}
.panel h3{margin-top:7px!important}
.smallprint{font-size:12px;color:#607784;border-top:1px solid #dce5ea;margin-top:18px;padding-top:12px}
.process{display:flex;gap:10px;flex-wrap:wrap;margin:22px 0}
.process span{flex:1;background:white;border:1px solid #dce5ea;border-radius:9px;padding:15px;min-width:130px;font-weight:650}
.process small{display:block;font-weight:400;font-size:12px;color:#607784;margin-top:7px}
button[kind="primary"]{border-radius:7px}
@media print{[data-testid="stSidebar"],header,[data-testid="stToolbar"],button{display:none!important}.block-container{padding:0}}
</style>""")


def fmt(n, digits=0):
    return f"{n:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def insight(text):
    st.html(f'<div class="insight">{text}</div>')


def panel(number, title, text):
    st.html(f'<div class="panel"><div class="num">{number}</div><h3>{title}</h3><p>{text}</p></div>')


def advance(delta):
    st.session_state.etapa=max(0,min(len(STAGES)-1,st.session_state.etapa+delta))


@st.cache_data(show_spinner=False)
def tables(db_path: str, modified: int):
    return {name: read_table(name, Path(db_path)) for name in ["prf_ocorrencias", "fontes", "etl_auditoria", "quarentena", "sobreposicoes", "cmtu_fatores", "cmtu_distribuicoes", "cmtu_mensal_versoes", "cmtu_qualidade", "metadata"]}


try:
    with st.spinner("Conferindo fontes e preparando o banco local…"):
        db = ensure_database()
        data = tables(str(db), db.stat().st_mtime_ns)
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

with st.sidebar:
    st.html('<div class="eyebrow">Observatório de Londrina</div>')
    st.markdown("### Dados que orientam")
    st.caption("Segurança viária · estudo de 2025")
    mode = st.radio("Modo", ["Apresentação", "Explorar PRF", "Auditoria e dados"], label_visibility="collapsed")
    st.divider()
    if mode.startswith("Apresentação"):
        stage_index = st.selectbox("Etapa da apresentação", range(len(STAGES)), format_func=lambda n: f"{n+1:02d} · {STAGES[n]['label']}", key="etapa")
        previous, following = st.columns(2)
        previous.button("← Voltar",key="sidebar_previous",disabled=stage_index==0,on_click=advance,args=(-1,),width="stretch")
        following.button("Avançar →",key="sidebar_following",disabled=stage_index==9,on_click=advance,args=(1,),width="stretch")
        st.caption("Use Anterior e Próxima para navegar pelas etapas. F11 amplia a tela do navegador.")
    st.divider()
    st.caption("Banco persistente · SQLite")
    st.caption(f"{fmt(len(prf))} ocorrências no recorte tratado")
    st.caption("CMTU e PRF mantêm unidades e denominadores próprios.")


def source_caption(pages="17–28"):
    url = "https://cmtu.londrina.pr.gov.br/images/conteudo/2026/2025relanualsegviaria-b.pdf"
    st.caption(f"Fonte: [CMTU — Relatório Anual de Segurança Viária 2025]({url}), p. {pages}. Transcrição conferida; agregados publicados.")


def stage_opening():
    cols = st.columns(4)
    cols[0].metric("Vítimas fatais · CMTU", str(total), help="Total no texto e nas distribuições municipais; a tabela mensal p. 15 soma 58.")
    cols[1].metric("Ocupantes de motocicleta", f"{fmt(37/total*100,1)}%", help="37 de 59 vítimas fatais, conforme a CMTU.")
    cols[2].metric("Sinalização e normas", "23 casos", help="39% na publicação; fatores podem se sobrepor.")
    cols[3].metric("Fontes centrais", "CMTU + PRF", help="Análise municipal agregada + exploração separada de ocorrências federais.")
    st.write("")
    a,b,c = st.columns(3)
    with a: panel("01 / PERGUNTAR", "Qual era o problema?", "Identificar fatores associados aos óbitos, o perfil das vítimas e os padrões de tempo em Londrina.")
    with b: panel("02 / INVESTIGAR", "Como chegamos à resposta?", "Buscar fontes, compreender coberturas, tratar formatos e conferir divergências antes de calcular indicadores.")
    with c: panel("03 / COMUNICAR", "O que a evidência permite?", "Descrever os casos registrados e explicitar os limites das comparações e das conclusões.")
    st.caption("Trabalho orientado pelo Project Canvas fornecido e pelo processo de Ciência de Dados apresentado no Encontro 01.")
    source_caption("15, 17, 19–21")


def stage_questions():
    st.markdown("### Quais fatores e condutas foram identificados com maior frequência nos casos de óbitos no trânsito de Londrina em 2025?")
    st.write("")
    cols = st.columns(3)
    cards = [("Fatores e pesos", "Frequência de cada fator e pontuação acumulada no PVT.", "CMTU · p. 19–21"), ("Perfil das vítimas", "Sexo, faixa etária e condição no trânsito.", "CMTU · p. 17 e 27"), ("Distribuição temporal", "Óbitos associados a sinistros por dia da semana e período do dia.", "CMTU · p. 26 e 28")]
    for col,(title,body,source) in zip(cols,cards):
        with col: panel(source,title,body)
    st.warning("Unidade planejada: vítima fatal. PRF: uma ocorrência por linha. CMTU: uma categoria agregada por linha. Não há microdados municipais para cruzar sexo × idade × veículo.")
    st.caption("Análise descritiva e exploratória. Não há estimação de efeito causal ou risco por viagem.")


def stage_sources():
    st.dataframe(pd.DataFrame(SOURCES), hide_index=True, width="stretch", row_height=70)
    insight("A integração possível é pela leitura conjunta das evidências. Não existe chave individual validada para unir CMTU, PRF e SIM.")
    a,b = st.columns(2)
    a.link_button("Abrir relatório da CMTU", "https://cmtu.londrina.pr.gov.br/images/conteudo/2026/2025relanualsegviaria-b.pdf", width="stretch")
    b.link_button("Abrir dados públicos da PRF", "https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf", width="stretch")


def stage_quality():
    cols = st.columns(4)
    cols[0].metric("Linhas brutas examinadas", fmt(summary["csv_rows_scanned"]))
    cols[1].metric("Ocorrências retidas", fmt(summary["londrina_rows_retained"]))
    cols[2].metric("Linhas de recorte não somadas", fmt(summary["redundant_subset_rows"]))
    cols[3].metric("Registros em quarentena", fmt(summary["quarantined_rows"]))
    a,b = st.columns(2)
    with a:
        st.markdown("### CSVs: formatos e sobreposição")
        st.dataframe(pd.DataFrame([
            {"Problema": "Encoding", "Decisão": "Anuais CP1252; recorte UTF-8; leitura estrita"},
            {"Problema": "Vírgula × ponto", "Decisão": "Conversão explícita de números e coordenadas"},
            {"Problema": "Recorte repete anos", "Decisão": "Anuais têm precedência; correspondência auditada"},
            {"Problema": "Contagens inconsistentes", "Decisão": "Sinalizar; não redistribuir pessoas"},
            {"Problema": "2026 incompleto", "Decisão": "Marcar parcial; sem comparação anual direta"},
        ]),hide_index=True,width="stretch")
    with b:
        st.markdown("### PDF: divergências preservadas")
        st.warning("58 na soma da tabela mensal (p. 15) × 59 no texto e nas distribuições utilizadas. Ambas as séries foram preservadas.")
        st.info("Avanço de sinal tem 88 pontos, mas frequência não publicada no gráfico. Ausência permanece nula.")
        st.caption(f"Conferência do recorte: {summary['subset_unmatched']} chaves sem correspondência; {summary['subset_count_disagreements']} divergências de contagem entre chaves encontradas.")
    st.caption(f"Outros achados no recorte tratado: {summary['inconsistent_people_counts']} totais de pessoas inconsistentes; {summary['invalid_coordinates']} coordenadas fora da faixa de plausibilidade/ausentes; {summary['invalid_times']} horários inválidos. Detalhes em Auditoria e dados.")


def stage_etl():
    st.html('<div class="process"><span>01 · Extrair<small>CSV e publicação oficial<br>Origem e SHA-256</small></span><span>02 · Validar<small>Esquema, datas, contagens<br>Recorte Londrina/PR</small></span><span>03 · Transformar<small>Tipos e categorias<br>Precedência e sinalizações</small></span><span>04 · Carregar<small>SQLite persistente<br>Índices e integridade</small></span><span>05 · Analisar<small>Consultas ao banco<br>Indicadores e gráficos</small></span></div>')
    a,b = st.columns([1,1.2])
    with a:
        st.markdown("### Decisões que protegem a análise")
        st.markdown("- Os arquivos brutos permanecem intactos.\n- Cada ocorrência retém arquivo e linha de origem.\n- Conflitos de chave vão à quarentena.\n- Ausência de dado permanece ausente.\n- CMTU e PRF ficam em tabelas distintas.\n- A carga só substitui o banco após a validação.")
    with b:
        st.markdown("### O banco gerado pelo código")
        st.code("data/processed/observatorio.sqlite\n├── prf_ocorrencias       → ocorrências tratadas\n├── cmtu_fatores          → frequência e pontos\n├── cmtu_distribuicoes    → perfil e tempo\n├── cmtu_mensal_versoes   → séries divergentes\n├── quarentena / sobreposicoes\n└── fontes / etl_auditoria / metadata", language="text")
    st.caption("O aplicativo roda no computador e consulta SQLite local. Acessar de outro computador requer hospedar a aplicação ou configurar acesso em rede; nenhum serviço remoto foi contratado ou publicado.")


def stage_factors():
    a,b = st.columns(2)
    with a: st.plotly_chart(factor_chart(factors,"reported_percent",5),width="stretch",config={"displayModeBar":False},key="factor_frequency")
    with b: st.plotly_chart(factor_chart(factors,"weight",5),width="stretch",config={"displayModeBar":False},key="factor_weight")
    insight("Álcool: 4º em frequência, 3º em pontuação. O peso do PVT acrescenta uma avaliação diferente da contagem.")
    st.caption("Denominador de referência da publicação: 59 óbitos/casos analisados. Fatores se sobrepõem; percentuais não devem somar 100%. Pontos não são vítimas nem prova de causalidade. Cinco casos aguardavam laudo toxicológico.")
    with st.expander("Ver todos os fatores e a diferença entre percentual publicado e calculado"):
        st.dataframe(factors[["category","count","reported_percent","percent_calculated","weight"]].rename(columns={"category":"Fator","count":"Contagem explícita","reported_percent":"% publicado","percent_calculated":"n/59 × 100","weight":"Pontos PVT"}),hide_index=True,width="stretch")
        st.caption("Contagens não explícitas não foram inferidas de percentuais arredondados. Frequência de avanço de sinal permanece ausente.")
    source_caption("19–21")


def stage_profile():
    a,b = st.columns([.8,1.4])
    with a:
        st.markdown("### 86,4% eram homens")
        st.plotly_chart(sex_chart(dist),width="stretch",config={"displayModeBar":False},key="sex")
    with b:
        st.markdown("### 62,7% eram ocupantes de motocicleta")
        st.plotly_chart(distribution_chart(dist,"condicao_vitima",True),width="stretch",config={"displayModeBar":False},key="condition")
    with st.expander("Ver distribuição etária · oito faixas da p. 27"):
        st.plotly_chart(distribution_chart(dist,"idade"),width="stretch",key="age")
        st.caption("Preservado o rótulo +60 da publicação; sua fronteira exata não foi inferida. As faixas não foram combinadas com as da p. 15.")
    st.caption("Proporções entre os óbitos registrados. Sem denominador de exposição, não medem risco individual de cada grupo. Não há cruzamento sexo × idade × condição da vítima.")
    source_caption("17, 27")


def stage_time():
    a,b = st.columns(2)
    with a:
        st.markdown("### Sábado: 12 vítimas fatais")
        st.plotly_chart(distribution_chart(dist,"dia_semana"),width="stretch",config={"displayModeBar":False},key="weekday")
    with b:
        st.markdown("### Noite: 23 vítimas fatais")
        st.plotly_chart(distribution_chart(dist,"periodo"),width="stretch",config={"displayModeBar":False},key="period")
    st.caption("Distribuições publicadas associadas aos sinistros, sem inferir a data do falecimento. Períodos da CMTU mantidos como publicados, sem limites horários presumidos. Maiores contagens não equivalem a maior risco por viagem.")
    source_caption("26, 28")


def stage_prf():
    year = prf[prf.ano.eq(2025)]
    cols = st.columns(3)
    cols[0].metric("Ocorrências · PRF 2025",fmt(len(year)))
    cols[1].metric("Mortos registrados · PRF",fmt(year.mortos.sum()))
    cols[2].metric("Óbitos municipais · CMTU",str(total))
    a,b = st.columns([1.3,1])
    with a: st.plotly_chart(prf_timeline(prf),width="stretch",config={"displayModeBar":False},key="timeline")
    with b:
        st.markdown("### Por que os totais diferem?")
        st.write("A PRF descreve as ocorrências em rodovias federais e os mortos registrados em seu arquivo. A CMTU reúne órgãos e critérios de acompanhamento próprios.")
        st.warning("A CMTU atribui 7 óbitos à BR-369; o arquivo PRF soma 3 em Londrina. A diferença exige critérios de seguimento e microdados para reconciliação. Não foi corrigida por suposição.")
    st.caption("2020: recorte fornecido sem ID PRF original. 2026: arquivo nacional até 30/09 e último registro de Londrina em 27/09. Anos parciais não foram tratados como anos completos.")


def stage_conclusion():
    a,b,c = st.columns(3)
    with a: panel("PERGUNTA 01", "Quais fatores?", "Sinalização e normas gerais lideram: 23 casos e 214 pontos. CNH vem em seguida; álcool supera licenciamento na pontuação.")
    with b: panel("PERGUNTA 02", "Quem são as vítimas?", "37 ocupantes de motocicleta (62,7%) e 51 homens (86,4%). A maior faixa da p. 27 é 40–49 anos, com 14 vítimas.")
    with c: panel("PERGUNTA 03", "Quando ocorreram?", "Sábado: 12 vítimas. Noite: 23. São contagens publicadas, sem ajuste pelo volume de circulação.")
    insight("A principal entrega é uma resposta conferível: cada indicador mantém fonte, unidade, denominador e limitações.")
    a,b = st.columns(2)
    with a:
        st.markdown("### Alcance das evidências")
        st.write("Descrevem os casos registrados em 2025. Não permitem estimar risco por viagem, provar causas ou atribuir resultados a campanhas.")
    with b:
        st.markdown("### Próximos passos")
        st.write("Esclarecer as divergências com a CMTU, obter microdados anonimizados e harmonizar acompanhamento de óbitos antes de cruzar fontes.")
    source_caption("17–28")


def explore_prf():
    st.html('<div class="eyebrow">Laboratório de exploração / PRF</div>')
    st.title("Explore as ocorrências, mantendo o recorte visível")
    st.caption("Fonte: CSVs fornecidos da PRF; 2020 complementado pelo recorte sem ID. CMTU não participa dos filtros desta página.")
    a,b,c,d=st.columns([1,1,1.3,1.3])
    years=sorted(prf.ano.unique())
    chosen=a.multiselect("Anos",years,default=[2025],key="filter_years")
    roads=b.multiselect("Rodovias BR",sorted(prf.br.dropna().unique()),key="filter_roads")
    periods=c.multiselect("Período calculado (PRF)",["Madrugada","Manhã","Tarde","Noite"],key="filter_periods")
    fatal_only=d.toggle("Só ocorrências com morto",key="filter_fatal")
    filtered=prf.loc[prf.ano.isin(chosen)].copy()
    if roads: filtered=filtered.loc[filtered.br.isin(roads)]
    if periods: filtered=filtered.loc[filtered.periodo.isin(periods)]
    if fatal_only: filtered=filtered.loc[filtered.fatal.eq(1)]
    if filtered.empty:
        st.info("Nenhuma ocorrência com esses filtros. Selecione ao menos um ano ou amplie o recorte.")
        return
    if 2026 in chosen: st.warning("2026 é parcial até setembro. Não compare seu total com um ano completo.")
    if 2020 in chosen: st.info("2020 vem do recorte fornecido, sem ID original e com proveniência não comprovada.")
    k=st.columns(4)
    k[0].metric("Ocorrências",fmt(len(filtered)))
    k[1].metric("Mortos registrados",fmt(filtered.mortos.sum()))
    k[2].metric("Ocorrências com morto",fmt(filtered.fatal.sum()))
    k[3].metric("Feridos registrados",fmt(filtered.feridos.sum()))
    st.caption("Período PRF calculado: madrugada 00–05h59, manhã 06–11h59, tarde 12–17h59 e noite 18–23h59. Esse critério não foi aplicado às tabelas da CMTU.")
    tabs=st.tabs(["Causas registradas","Distribuição espacial","Dados e exportação"])
    with tabs[0]:
        st.plotly_chart(prf_causes(filtered),width="stretch",key="explore_causes")
        st.caption("Causa registrada na PRF por ocorrência. Vocabulário e método distintos dos fatores e pesos do PVT; não há equivalência automática.")
    with tabs[1]:
        st.plotly_chart(coordinate_chart(filtered),width="stretch",key="coords")
        st.caption(f"Dispersão geográfica sem mapa-base; funciona offline. {int(filtered.coordenada_plausivel.sum())} coordenadas plausíveis. A faixa de plausibilidade não substitui conferência em polígono municipal.")
    with tabs[2]:
        cols=["ocorrencia_id","data_inversa","horario","br","km","causa_acidente","tipo_acidente","pessoas","mortos","feridos","fonte_arquivo","linha_origem","inconsistencia_pessoas"]
        st.dataframe(filtered[cols],hide_index=True,width="stretch")
        st.download_button("Baixar recorte tratado (CSV)",filtered.to_csv(index=False,sep=";").encode("utf-8-sig"),"prf_londrina_filtrado.csv","text/csv")


def audit_view():
    st.html('<div class="eyebrow">Transparência / dados e decisões</div>')
    st.title("Uma análise que pode ser conferida")
    st.caption(f"ETL {summary['etl_version']} · carga {summary['created_at']} · banco local persistente")
    tabs=st.tabs(["Fontes e cobertura","Qualidade e limpeza","Divergências CMTU","Banco e arquivos"])
    with tabs[0]:
        st.dataframe(pd.DataFrame(SOURCES),hide_index=True,width="stretch")
        st.dataframe(data["fontes"],hide_index=True,width="stretch")
        st.caption("Hash SHA-256 identifica a versão dos arquivos. A assinatura também inclui o código do ETL e a referência transcrita.")
    with tabs[1]:
        st.json(summary)
        st.dataframe(data["etl_auditoria"],hide_index=True,width="stretch")
        st.markdown("#### Conferência do recorte que se sobrepõe aos anuais")
        st.dataframe(data["sobreposicoes"],hide_index=True,width="stretch")
        st.markdown("#### Quarentena")
        st.dataframe(data["quarentena"],hide_index=True,width="stretch")
        flagged=prf[prf.inconsistencia_pessoas.eq(1) | prf.inconsistencia_feridos.eq(1) | prf.inconsistencia_classificacao.eq(1)]
        st.markdown("#### Registros mantidos com sinalização")
        st.dataframe(flagged,hide_index=True,width="stretch")
    with tabs[2]:
        st.dataframe(data["cmtu_qualidade"].rename(columns={"rule":"Regra / achado","detail":"Decisão e limite","page":"Páginas"}),hide_index=True,width="stretch",row_height=100)
        monthly=data["cmtu_mensal_versoes"]
        st.markdown("#### As duas versões mensais, sem correção arbitrária")
        st.dataframe(monthly.pivot(index="month",columns="version",values=["deaths","crashes"]),width="stretch")
        st.dataframe(monthly.groupby("version")[["deaths","crashes"]].sum().rename(columns={"deaths":"Soma de óbitos","crashes":"Soma de sinistros"}),width="stretch")
    with tabs[3]:
        st.code("SELECT ano, COUNT(*) AS ocorrencias, SUM(mortos) AS mortos\nFROM prf_ocorrencias\nGROUP BY ano;",language="sql")
        st.download_button("Baixar banco SQLite",db.read_bytes(),"observatorio.sqlite","application/vnd.sqlite3")
        for name in ["cmtu_fatores","cmtu_distribuicoes","cmtu_mensal_versoes","cmtu_qualidade","fontes"]:
            st.download_button(f"Baixar {name}.csv",data[name].to_csv(index=False,sep=";").encode("utf-8-sig"),f"{name}.csv","text/csv",key=f"dl_{name}")
        offline=ROOT/"artifacts/APRESENTACAO_OFFLINE.html"
        if offline.exists(): st.download_button("Baixar apresentação HTML offline",offline.read_bytes(),offline.name,"text/html")
        report=ROOT/"data/raw/cmtu_relatorio_2025.pdf"
        if report.exists(): st.download_button("Baixar PDF oficial usado",report.read_bytes(),report.name,"application/pdf")


if mode.startswith("Apresentação"):
    stage=STAGES[stage_index]
    st.html(f'<div class="eyebrow">Investigação em dados / {stage_index+1:02d} de 10</div>')
    st.title(stage["title"])
    st.html(f'<div class="subtitle">{stage["message"]}</div>')
    st.progress((stage_index+1)/len(STAGES),text=f"Etapa {stage_index+1} de {len(STAGES)}")
    renderers=[stage_opening,stage_questions,stage_sources,stage_quality,stage_etl,stage_factors,stage_profile,stage_time,stage_prf,stage_conclusion]
    renderers[stage_index]()
    st.divider()
    left,center,right=st.columns([1,4,1])
    left.button("← Anterior",disabled=stage_index==0,on_click=advance,args=(-1,),width="stretch")
    center.caption(f"{stage_index+1:02d} / 10 · {stage['label']}")
    right.button("Próxima →",type="primary",disabled=stage_index==9,on_click=advance,args=(1,),width="stretch")
elif mode=="Explorar PRF":
    explore_prf()
else:
    audit_view()

st.html('<div class="smallprint">OBSERVATÓRIO DE LONDRINA · Ciência de Dados como processo · Fontes identificadas, brutos preservados e limites explícitos.</div>')
