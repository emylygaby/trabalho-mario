"""Gráficos compartilhados pela aplicação e pela apresentação HTML offline."""
import textwrap

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

TEAL = "#087F8C"
NAVY = "#172B3A"
ORANGE = "#DC7432"
GREY = "#A6BAC4"
PALETTE = [TEAL, ORANGE, "#526D82", "#96B5B0", "#C4CCD4"]


def polish(fig, height=380):
    fig.update_layout(template="plotly_white", height=height, font=dict(family="Arial, sans-serif", size=14, color=NAVY), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", margin=dict(l=8, r=32, t=30, b=15), title_font_size=17, hoverlabel=dict(bgcolor="white"), legend_title_text="", separators=",.")
    fig.update_xaxes(showgrid=True, gridcolor="#E1E8EC", zeroline=False)
    fig.update_yaxes(showgrid=False, zeroline=False)
    return fig


def factor_chart(df, metric="reported_percent", limit=8):
    title, suffix = (
        ("Frequência publicada (fatores sobrepostos)", "%")
        if metric == "reported_percent"
        else ("Pontuação PVT (inclui avanço de sinal)", " pts")
    )
    data = df.loc[df[metric].notna()].nlargest(limit, metric).sort_values(metric)
    labels = ["<br>".join(textwrap.wrap(c, 33)) for c in data.category]
    fig = go.Figure(go.Bar(x=data[metric], y=labels, orientation="h", marker_color=[TEAL if i == len(data)-1 else GREY for i in range(len(data))], text=[f"{v:g}{suffix}".replace(".", ",") for v in data[metric]], textposition="outside", customdata=data.category, hovertemplate="%{customdata}<br>%{x}"+suffix+"<extra></extra>", cliponaxis=False))
    fig.update_layout(title=title, xaxis_title="% dos 59 óbitos/casos (não somam 100%)" if metric == "reported_percent" else "Pontos PVT — unidade própria", yaxis_title=None)
    fig.update_xaxes(range=[0, float(data[metric].max())*1.25])
    return polish(fig, max(360, len(data)*55))


def distribution_chart(df, dimension, horizontal=False):
    data = df.loc[df.dimension.eq(dimension)].sort_values("sort_order")
    if horizontal:
        data = data.iloc[::-1]
        fig = go.Figure(go.Bar(x=data["count"], y=data.category, orientation="h", marker_color=TEAL, text=data["count"], textposition="outside", customdata=data.percent, hovertemplate="%{y}<br>%{x} óbitos · %{customdata:.1f}%<extra></extra>", cliponaxis=False))
        fig.update_xaxes(title="Vítimas fatais", range=[0, max(data["count"])*1.22])
    else:
        labels = ["<br>".join(textwrap.wrap(c, 16)) for c in data.category]
        fig = go.Figure(go.Bar(x=labels, y=data["count"], marker_color=[TEAL if n == max(data["count"]) else GREY for n in data["count"]], text=data["count"], textposition="outside", customdata=data.percent, hovertemplate="%{x}<br>%{y} óbitos · %{customdata:.1f}%<extra></extra>", cliponaxis=False))
        fig.update_yaxes(title="Vítimas fatais", range=[0, max(data["count"])*1.23])
    return polish(fig, 350 if dimension != "idade" else 390)


def sex_chart(df):
    data = df[df.dimension.eq("sexo")]
    fig = go.Figure(go.Pie(labels=data.category, values=data["count"], hole=.72, marker_colors=[TEAL, ORANGE], textinfo="label+percent", textposition="outside", hovertemplate="%{label}: %{value} óbitos (%{percent})<extra></extra>"))
    fig.add_annotation(text="<b>59</b><br>óbitos", x=.5, y=.5, showarrow=False, font_size=24)
    fig.update_layout(showlegend=False)
    return polish(fig, 300)


def prf_timeline(df):
    data = df.groupby("ano", as_index=False).agg(ocorrencias=("ocorrencia_id", "size"), mortos=("mortos", "sum"))
    data["recorte"] = data.ano.map(lambda y: "2026: arquivo até setembro" if y == 2026 else "2020: recorte sem ID original" if y == 2020 else "Arquivo anual fornecido")
    fig = px.bar(data, x="ano", y="ocorrencias", color="recorte", color_discrete_map={"Arquivo anual fornecido": TEAL, "2026: arquivo até setembro": ORANGE, "2020: recorte sem ID original": GREY}, text="ocorrencias", custom_data=["mortos"])
    fig.update_traces(textposition="outside", hovertemplate="%{x}<br>%{y} ocorrências<br>%{customdata[0]} mortos registrados<extra></extra>")
    fig.update_layout(xaxis_title="Ano do sinistro", yaxis_title="Ocorrências no arquivo", legend=dict(orientation="h", y=-.25))
    fig.update_xaxes(dtick=1, tickformat="d")
    return polish(fig, 360)


def prf_causes(df, fatalities=False):
    data = df.loc[df.fatal.eq(1)] if fatalities else df
    data = data.assign(causa=data.causa_acidente.fillna("Não informado")).groupby("causa", as_index=False).agg(ocorrencias=("ocorrencia_id", "size"), mortos=("mortos", "sum")).nlargest(7, "ocorrencias").sort_values("ocorrencias")
    fig = go.Figure(go.Bar(x=data.ocorrencias, y=["<br>".join(textwrap.wrap(c, 42)) for c in data.causa], orientation="h", text=data.ocorrencias, textposition="outside", marker_color=TEAL, customdata=data.mortos, hovertemplate="%{y}<br>%{x} ocorrências<br>%{customdata} mortos registrados<extra></extra>", cliponaxis=False))
    fig.update_layout(xaxis_title="Ocorrências PRF", yaxis_title=None)
    if len(data):
        fig.update_xaxes(range=[0, data.ocorrencias.max()*1.22])
    return polish(fig, max(300, len(data)*58))


def coordinate_chart(df):
    data = df.loc[df.coordenada_plausivel.eq(1)].copy()
    data["gravidade"] = data.fatal.map({0: "Sem morto registrado", 1: "Com morto registrado"})
    fig = px.scatter(data, x="longitude", y="latitude", color="gravidade", color_discrete_map={"Sem morto registrado": TEAL, "Com morto registrado": ORANGE}, hover_data=["data_inversa", "br", "km", "mortos"], opacity=.65)
    fig.update_traces(marker_size=9)
    fig.update_layout(xaxis_title="Longitude (graus)", yaxis_title="Latitude (graus)", legend=dict(orientation="h", y=-.25))
    return polish(fig, 450)
