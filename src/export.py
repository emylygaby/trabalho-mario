"""Gera a reserva HTML local a partir dos textos e gráficos da apresentação."""
from html import escape
import json

from src.etl import ROOT, ensure_database, read_table
from src.figures import distribution_chart, factor_chart, prf_timeline, sex_chart
from src.story import SOURCES, STAGES


def export_artifacts():
    db=ensure_database()
    factors=read_table("cmtu_fatores",db)
    dist=read_table("cmtu_distribuicoes",db)
    prf=read_table("prf_ocorrencias",db)
    sources=read_table("fontes",db)
    quality=read_table("cmtu_qualidade",db)
    summary=json.loads((ROOT/"data/processed/resumo_etl.json").read_text(encoding="utf-8"))
    import pandas as pd
    figures={0:[sex_chart(dist)],5:[factor_chart(factors,"reported_percent",5),factor_chart(factors,"weight",5)],6:[sex_chart(dist),distribution_chart(dist,"condicao_vitima",True),distribution_chart(dist,"idade")],7:[distribution_chart(dist,"dia_semana"),distribution_chart(dist,"periodo")],8:[prf_timeline(prf)]}
    bodies={
        0:'<div class="kpis"><div><strong>59</strong>vítimas fatais · CMTU</div><div><strong>62,7%</strong>ocupantes de motocicleta</div><div><strong>23</strong>casos · sinalização e normas</div></div>',
        1:'<ol><li>Quais fatores aparecem mais? Quais recebem maior pontuação PVT?</li><li>Qual o perfil por sexo, idade e condição no trânsito?</li><li>Como os óbitos se distribuem por dia da semana e período?</li></ol><p>Unidade planejada: vítima fatal. PRF: ocorrência. CMTU: categoria agregada.</p>',
        2:pd.DataFrame(SOURCES).to_html(index=False,escape=True),
        3:f'<div class="kpis"><div><strong>{summary["csv_rows_scanned"]:,}</strong>linhas examinadas</div><div><strong>{summary["londrina_rows_retained"]}</strong>ocorrências retidas</div><div><strong>{summary["redundant_subset_rows"]}</strong>linhas de recorte não somadas</div></div><p>CP1252 × UTF-8; vírgula × ponto; sobreposição entre anuais e recorte; 2026 parcial. PDF: tabela mensal soma 58; texto e distribuições usadas somam 59. Mantidas ambas as versões.</p>',
        4:'<p class="flow">EXTRAIR → VALIDAR → TRANSFORMAR → CARREGAR → ANALISAR</p><p>Brutos preservados; origem e linha em cada ocorrência; conflitos em quarentena; ausentes não viram zero; índices únicos; banco SQLite substituído após validação.</p><p>Fontes mantêm granularidade própria. Não houve JOIN entre vítimas da CMTU e ocorrências da PRF.</p>',
        5:'<p>Fatores se sobrepõem. Denominador de referência: 59 óbitos/casos analisados. Pontos não são vítimas nem demonstram causalidade. Cinco laudos toxicológicos pendentes. Frequência de avanço de sinal não publicada.</p>',
        6:'<p>51 homens e 8 mulheres. Ocupantes de motocicleta: 37; pedestres: 9; veículos leves: 9; ciclistas: 3; veículos pesados: 1.</p><p>Proporções descrevem os óbitos registrados; sem exposição não estimam risco individual. Faixas etárias da p. 27; rótulo +60 preservado.</p>',
        7:'<p>Sábado: 12 vítimas; noite: 23. Denominador: 59 em cada distribuição. Sem limites horários presumidos para a CMTU; data do sinistro não é necessariamente data do falecimento.</p>',
        8:'<div class="kpis"><div><strong>183</strong>ocorrências PRF · 2025</div><div><strong>3</strong>mortos registrados PRF</div><div><strong>7</strong>óbitos na BR-369 segundo CMTU</div></div><p>Não reconciliar sem microdados e critérios de seguimento. 2020: recorte sem ID; 2026: parcial até setembro.</p>',
        9:'<ul><li>Sinalização e normas lideram frequência e pontuação; álcool supera licenciamento em pontos.</li><li>Homens e ocupantes de motocicleta predominam entre os óbitos registrados.</li><li>Sábado e noite apresentam as maiores contagens.</li><li>Próximos passos: esclarecer divergências, obter microdados anonimizados e harmonizar critérios.</li></ul><p>A evidência é descritiva. Não demonstra causalidade ou eficácia de campanhas.</p>'
    }
    sections=[]
    first_plot=True
    for i,stage in enumerate(STAGES):
        charts=[]
        for fig in figures.get(i,[]):
            charts.append(fig.to_html(full_html=False,include_plotlyjs=True if first_plot else False,config={"displayModeBar":False,"responsive":True}))
            first_plot=False
        content=f'<section id="etapa-{i+1}"><div class="eyebrow">{i+1:02d} / 10</div><h1>{escape(stage["title"])}</h1><p class="subtitle">{escape(stage["message"])}</p>{bodies[i]}<div class="charts">{"".join(charts)}</div></section>'
        sections.append(content)
    nav="".join(f'<a href="#etapa-{i+1}">{i+1:02d}</a>' for i in range(len(STAGES)))
    html='''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Londrina · apresentação offline</title><style>
    *{box-sizing:border-box}body{margin:0;background:#f5f7fa;color:#172b3a;font-family:Arial,sans-serif;line-height:1.6}nav{position:sticky;top:0;z-index:10;background:#172b3a;padding:12px 5%;display:flex;gap:12px;align-items:center;color:white}nav a{color:white;text-decoration:none;padding:4px 10px;border:1px solid #526775;border-radius:5px}nav strong{margin-right:auto}section{max-width:1260px;margin:auto;padding:50px 35px;min-height:94vh;border-bottom:1px solid #dce5ea;scroll-margin-top:65px}h1{font-size:clamp(28px,4vw,46px);line-height:1.15;letter-spacing:-1px}h2{font-size:25px}.eyebrow{color:#087f8c;letter-spacing:2px;font-size:12px;font-weight:bold}.subtitle{font-size:20px;color:#526775}.kpis{display:flex;gap:20px;margin:28px 0}.kpis>div{flex:1;background:white;border:1px solid #dce5ea;border-top:4px solid #087f8c;border-radius:10px;padding:20px}.kpis strong{display:block;font-size:40px}.charts{display:flex;flex-wrap:wrap;gap:15px}.charts>div{flex:1 1 450px;min-width:0}table{border-collapse:collapse;background:white;width:100%;font-size:13px}td,th{padding:12px;border:1px solid #dce5ea;text-align:left}th{background:#e4f2f1}.flow{font-weight:bold;color:#087f8c;font-size:22px}footer{padding:30px;text-align:center;color:#607784}@media(max-width:700px){nav{gap:4px;flex-wrap:wrap}nav strong{width:100%}section{padding:30px 18px}.kpis{flex-wrap:wrap}.kpis>div{min-width:150px}table{display:block;overflow:auto}}@media print{nav{display:none}section{break-after:page;min-height:0;padding:10px}.charts>div{width:100%}h1{font-size:28px}}
    </style></head><body><nav><strong>LONDRINA · DADOS QUE ORIENTAM</strong>'''+nav+'</nav>'+"".join(sections)
    html+='<section id="fontes"><h2>Fontes, versões e ressalvas</h2><p>PDF CMTU: data/raw/cmtu_relatorio_2025.pdf. Tabelas transcritas: data/reference/cmtu_2025.json. Dados tratados e banco: data/processed. A versão offline usa os mesmos indicadores da aplicação.</p><p><a href="https://cmtu.londrina.pr.gov.br/images/conteudo/2026/2025relanualsegviaria-b.pdf">Relatório oficial da CMTU</a> · <a href="https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf">Dados abertos PRF</a></p>'+quality.to_html(index=False,escape=True)+sources[["arquivo","sha256","origem"]].to_html(index=False,escape=True)+'</section><footer>Ciência de Dados como processo · Reserva offline, com gráficos incorporados e sem dependência de CDN.</footer></body></html>'
    target=ROOT/"artifacts/APRESENTACAO_OFFLINE.html"
    target.parent.mkdir(exist_ok=True)
    target.write_text(html,encoding="utf-8")
    print(target)


if __name__=="__main__":
    export_artifacts()
