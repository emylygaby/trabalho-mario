"""Gera a apresentação HTML offline alinhada às 8 etapas do aplicativo."""
from __future__ import annotations

from html import escape
import json

import pandas as pd

from src.etl import ROOT, ensure_database, read_table
from src.figures import distribution_chart, factor_chart, prf_timeline, sex_chart
from src.maps import build_prf_map_html, classify_ibge_polygon, load_londrina_boundary
from src.story import CANVAS_ROWS, LIMITATIONS, SOURCES, STAGES, fmt


def export_artifacts():
    db = ensure_database()
    factors = read_table("cmtu_fatores", db)
    dist = read_table("cmtu_distribuicoes", db)
    prf = read_table("prf_ocorrencias", db)
    sources = read_table("fontes", db)
    quality = read_table("cmtu_qualidade", db)
    meta = dict(zip(read_table("metadata", db).key, read_table("metadata", db).value))
    summary = json.loads((ROOT / "data/processed/resumo_etl.json").read_text(encoding="utf-8"))

    total = int(meta["total_cmtu"])
    previous_total = int(meta.get("previous_total_cmtu", 61))
    pending_tox = int(meta.get("toxicology_pending", 5))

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
    top_cause_s = prf_2025.causa_acidente.dropna().value_counts()
    top_cause = top_cause_s.index[0] if len(top_cause_s) else "Não informado"
    top_cause_n = int(top_cause_s.iloc[0]) if len(top_cause_s) else 0

    figures = {
        3: [sex_chart(dist), distribution_chart(dist, "condicao_vitima", True), distribution_chart(dist, "idade")],
        4: [factor_chart(factors, "reported_percent", 5), factor_chart(factors, "weight", 5)],
        5: [distribution_chart(dist, "dia_semana"), distribution_chart(dist, "periodo")],
        6: [prf_timeline(prf)],
    }

    canvas_html = pd.DataFrame(CANVAS_ROWS).to_html(index=False, escape=True)
    sources_html = pd.DataFrame(SOURCES[:4]).to_html(index=False, escape=True)
    limitations_html = "".join(f"<li><strong>{escape(t)}:</strong> {escape(d)}</li>" for t, d in LIMITATIONS)

    bodies = {
        0: (
            f'<div class="kpis">'
            f'<div><strong>{total}</strong>vítimas fatais em 2025 ({previous_total} em 2024)</div>'
            f'<div><strong>{fmt(vulnerable / total * 100, 1)}%</strong>usuários vulneráveis ({vulnerable}/{total})</div>'
            f'<div><strong>{fmt(motos / total * 100, 1)}%</strong>ocupantes de motocicleta ({motos}/{total})</div>'
            f'<div><strong>{fmt(men / total * 100, 1)}%</strong>sexo masculino ({men}/{total})</div>'
            f'</div>'
            f'<p><strong>Público-alvo:</strong> gestores da CMTU e do Programa Vida no Trânsito (PVT), Saúde municipal, pesquisadores e comunidade (motociclistas, condutores e autoescolas).</p>'
        ),
        1: canvas_html,
        2: (
            f'<div class="kpis">'
            f'<div><strong>{fmt(summary["csv_rows_scanned"])}</strong>linhas PRF examinadas</div>'
            f'<div><strong>{fmt(summary["londrina_rows_retained"])}</strong>ocorrências Londrina (2020–2026)</div>'
            f'<div><strong>{fmt(summary["redundant_subset_rows"])}</strong>duplicatas do recorte descartadas</div>'
            f'</div>'
            f'<p class="flow">EXTRAIR → VALIDAR → TRANSFORMAR → CARREGAR → ANALISAR</p>'
            f'{sources_html}'
            f'<p>CMTU e PRF mantêm granularidades próprias (sem JOIN indevido). No PDF da CMTU, a tabela mensal (p. 15) soma 58 óbitos e as distribuições somam 59; ambas as séries foram preservadas.</p>'
        ),
        3: (
            f'<p>Motociclistas ({motos}), pedestres ({int(cond.get("Pedestre", 0))}) e ciclistas ({int(cond.get("Ciclista", 0))}) somam {fmt(vulnerable / total * 100, 1)}% dos óbitos. '
            f'A faixa de 25 a 49 anos concentra {age_25_49} de {total} vítimas ({fmt(age_25_49 / total * 100, 1)}%).</p>'
            f'<p class="insight">Sem denominador de frota circulante, os números não medem risco individual — e geram a hipótese central a testar: se as motos (62,7% dos óbitos) estão sobrerrepresentadas frente à frota municipal (SENATRAN/Detran-PR).</p>'
        ),
        4: (
            f'<p class="insight"><strong>Álcool</strong> tem 14 casos e 140 pontos (<strong>10,0 pts/caso</strong>), superando <strong>Licenciamento</strong> (16 casos e 102 pts — <strong>6,4 pts/caso</strong>). '
            f'<strong>Avanço de sinal vermelho ou PARE</strong> entra no top 5 de pontuação (88 pts), mas não tem frequência publicada.</p>'
            f'<p>Base: {total} casos no PVT. Fatores se sobrepõem (não somam 100%), {pending_tox} casos aguardavam laudo toxicológico, e CNH/Licenciamento refletem regularidade documental.</p>'
        ),
        5: (
            f'<p class="insight"><strong>Noite concentra {night} de {total} óbitos ({fmt(night / total * 100, 1)}%)</strong>, contra {int(period.get("Madrugada", 0))} na madrugada. '
            f'Sábado e domingo somam {weekend} óbitos, mas entre dias da semana isolados (5 a 12, média 8,4), a diferença é compatível com variação ao acaso para n = {total} (χ² = 4,95; p ≈ 0,55).</p>'
        ),
        6: (
            f'<div class="kpis">'
            f'<div><strong>{fmt(len(prf_2025))}</strong>ocorrências PRF · 2025</div>'
            f'<div><strong>{fmt(len(prf_2025_br369))}</strong>na BR-369 ({fmt(len(prf_2025_br369) / len(prf_2025) * 100, 1)}%)</div>'
            f'<div><strong>{fmt(prf_2025_br369.mortos.sum())} × 7</strong>mortos na BR-369 (PRF × CMTU)</div>'
            f'</div>'
            f'<p>Principal causa PRF em 2025: <strong>{escape(top_cause)}</strong> ({top_cause_n} ocorrências). '
            f'A diferença na BR-369 (3 vs 7) é compatível com critérios distintos de acompanhamento e exige microdados para reconciliação. 2020 vem do recorte sem ID; 2026 é parcial até setembro.</p>'
        ),
        7: (
            f'<ul>'
            f'<li><strong>P1 (Perfil):</strong> {vulnerable}/{total} ({fmt(vulnerable / total * 100, 1)}%) eram usuários vulneráveis; {motos} em motos ({fmt(motos / total * 100, 1)}%); {men} homens ({fmt(men / total * 100, 1)}%); 25–49 anos = {fmt(age_25_49 / total * 100, 1)}%.</li>'
            f'<li><strong>P2 (Condutas PVT):</strong> Sinalização e normas lideram (23 casos; 214 pts); álcool tem maior peso médio (10 pts/caso).</li>'
            f'<li><strong>P3 (Tempo):</strong> Noite concentra {night}/{total} ({fmt(night / total * 100, 1)}%); diferenças entre dias isolados são compatíveis com o acaso.</li>'
            f'<li><strong>P4 (PRF):</strong> {len(prf_2025)} ocorrências em 2025 ({len(prf_2025_br369)} na BR-369), causa líder "{escape(top_cause)}" ({top_cause_n}); 3 mortos PRF × 7 CMTU na BR-369.</li>'
            f'</ul>'
            f'<p class="insight"><strong>Hipótese gerada a testar:</strong> ocupantes de motocicleta (62,7% dos óbitos) estão sobrerrepresentados frente à participação das motos na frota municipal (SENATRAN/Detran-PR).</p>'
            f'<h3>Limitações previstas</h3><ul>{limitations_html}</ul>'
        ),
    }

    total_stages = len(STAGES)
    sections = []
    first_plot = True
    for i, stage in enumerate(STAGES):
        charts = []
        for fig in figures.get(i, []):
            charts.append(
                fig.to_html(
                    full_html=False,
                    include_plotlyjs=True if first_plot else False,
                    config={"displayModeBar": False, "responsive": True},
                )
            )
            first_plot = False
        content = (
            f'<section id="etapa-{i + 1}">'
            f'<div class="eyebrow">{i + 1:02d} / {total_stages:02d} · {escape(stage["label"])}</div>'
            f'<h1>{escape(stage["title"])}</h1>'
            f'<p class="subtitle">{escape(stage["message"])}</p>'
            f'{bodies[i]}'
            f'<div class="charts">{"".join(charts)}</div>'
            f'</section>'
        )
        sections.append(content)

    nav = "".join(f'<a href="#etapa-{i + 1}">{i + 1:02d}</a>' for i in range(total_stages))
    html = (
        '<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>Londrina · Segurança Viária 2025</title><style>'
        '*{box-sizing:border-box}body{margin:0;background:#f5f7fa;color:#172b3a;font-family:Arial,sans-serif;line-height:1.6}'
        'nav{position:sticky;top:0;z-index:10;background:#172b3a;padding:12px 5%;display:flex;gap:10px;align-items:center;color:white}'
        'nav a{color:white;text-decoration:none;padding:4px 10px;border:1px solid #526775;border-radius:5px}nav strong{margin-right:auto}'
        'section{max-width:1260px;margin:auto;padding:46px 35px;min-height:92vh;border-bottom:1px solid #dce5ea;scroll-margin-top:65px}'
        'h1{font-size:clamp(26px,3.8vw,42px);line-height:1.15;letter-spacing:-1px}h2{font-size:24px}h3{font-size:18px}'
        '.eyebrow{color:#087f8c;letter-spacing:2px;font-size:12px;font-weight:bold;text-transform:uppercase}'
        '.subtitle{font-size:19px;color:#526775}.insight{background:#e4f2f1;border-left:4px solid #087f8c;padding:14px 18px;border-radius:0 8px 8px 0}'
        '.kpis{display:flex;gap:18px;margin:24px 0}.kpis>div{flex:1;background:white;border:1px solid #dce5ea;border-top:4px solid #087f8c;border-radius:10px;padding:18px}'
        '.kpis strong{display:block;font-size:36px}.charts{display:flex;flex-wrap:wrap;gap:15px}.charts>div{flex:1 1 440px;min-width:0}'
        'table{border-collapse:collapse;background:white;width:100%;font-size:14px;margin:14px 0}td,th{padding:11px 13px;border:1px solid #dce5ea;text-align:left;vertical-align:top}th{background:#e4f2f1}'
        '.flow{font-weight:bold;color:#087f8c;font-size:20px}footer{padding:28px;text-align:center;color:#607784;font-size:13px}'
        '@media(max-width:700px){nav{gap:4px;flex-wrap:wrap}nav strong{width:100%}section{padding:28px 16px}.kpis{flex-wrap:wrap}.kpis>div{min-width:150px}table{display:block;overflow:auto}}'
        '@media print{nav{display:none}section{break-after:page;min-height:0;padding:10px}.charts>div{width:100%}h1{font-size:26px}}'
        '</style></head><body><nav><strong>LONDRINA · SEGURANÇA VIÁRIA 2025</strong>'
        + nav
        + '</nav>'
        + "".join(sections)
        + '<section id="fontes"><h2>Fontes e notas de qualidade</h2>'
        + '<p><a href="https://cmtu.londrina.pr.gov.br/images/conteudo/2026/2025relanualsegviaria-b.pdf">Relatório oficial da CMTU (2025)</a> · '
        + '<a href="https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf">Dados Abertos PRF</a></p>'
        + quality.to_html(index=False, escape=True)
        + sources[["arquivo", "sha256", "origem"]].to_html(index=False, escape=True)
        + '</section><footer>Observatório de Londrina · Segurança viária 2025 · Versão offline sem dependência de CDN.</footer></body></html>'
    )

    target = ROOT / "artifacts/APRESENTACAO_OFFLINE.html"
    target.parent.mkdir(exist_ok=True)
    target.write_text(html, encoding="utf-8")

    boundary = load_londrina_boundary()
    status_2025 = classify_ibge_polygon(prf_2025, boundary)
    map_target = ROOT / "artifacts/MAPA_PRF_LONDRINA_2025.html"
    map_target.write_text(build_prf_map_html(prf_2025, status=status_2025, boundary=boundary), encoding="utf-8")
    print(target)
    print(map_target)


if __name__ == "__main__":
    export_artifacts()
