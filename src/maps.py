"""Mapa interativo (Folium) e conferência espacial no polígono oficial do IBGE."""
from __future__ import annotations

from html import escape
import json
from pathlib import Path

import folium
from folium.plugins import MarkerCluster
import pandas as pd
from shapely.geometry import Point, shape

from src.etl import ROOT

IBGE_GEOJSON_PATH = ROOT / "data/reference/londrina_ibge.geojson"


def load_londrina_boundary(path: Path = IBGE_GEOJSON_PATH) -> dict:
    """Carrega a malha municipal oficial de Londrina (IBGE 4113700) salva localmente."""
    return json.loads(path.read_text(encoding="utf-8"))


def classify_ibge_polygon(df: pd.DataFrame, boundary: dict | None = None) -> pd.Series:
    """Classifica cada ocorrência segundo o polígono oficial do IBGE para Londrina."""
    boundary = boundary or load_londrina_boundary()
    municipality = shape(boundary["features"][0]["geometry"])

    lat = pd.to_numeric(df["latitude"], errors="coerce")
    lon = pd.to_numeric(df["longitude"], errors="coerce")
    valid = (
        lat.between(-90, 90)
        & lon.between(-180, 180)
        & lat.ne(0)
        & lon.ne(0)
    ).fillna(False)

    status = pd.Series("Coordenada inválida", index=df.index)
    status.loc[lat.isna() | lon.isna()] = "Coordenada ausente"
    status.loc[valid] = [
        "Dentro de Londrina" if municipality.covers(Point(x, y)) else "Fora de Londrina"
        for y, x in zip(lat.loc[valid], lon.loc[valid])
    ]
    return status


def build_prf_map_html(
    df: pd.DataFrame,
    status: pd.Series | None = None,
    boundary: dict | None = None,
    include_outside: bool = False,
) -> str:
    """Gera o HTML de um mapa Folium com limite IBGE e MarkerCluster das ocorrências PRF."""
    boundary = boundary or load_londrina_boundary()
    status = status if status is not None else classify_ibge_polygon(df, boundary)

    if include_outside:
        plotted = df.loc[status.isin(["Dentro de Londrina", "Fora de Londrina"])].copy()
    else:
        plotted = df.loc[status.eq("Dentro de Londrina")].copy()

    accident_map = folium.Map(
        location=[-23.31, -51.16],
        zoom_start=11,
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles © Esri · Malha municipal: IBGE (4113700)",
    )

    outline = folium.GeoJson(
        boundary,
        name="Limite municipal (IBGE)",
        style_function=lambda _: {
            "color": "#087F8C",
            "weight": 2,
            "fillColor": "#087F8C",
            "fillOpacity": 0.06,
        },
    ).add_to(accident_map)
    accident_map.fit_bounds(outline.get_bounds())

    cluster = MarkerCluster(name="Ocorrências PRF (agrupadas)").add_to(accident_map)
    fatal_layer = folium.FeatureGroup(name="Ocorrências com óbito", show=True).add_to(accident_map)

    for idx, row in plotted.iterrows():
        lat = float(row["latitude"])
        lon = float(row["longitude"])
        is_fatal = int(row.get("fatal", 0)) == 1
        data_str = escape(str(row.get("data_inversa", "")))
        br_str = escape(str(row.get("br", "—")))
        km_str = escape(str(row.get("km", "—")))
        causa = escape(str(row.get("causa_acidente", "Não informada")))
        mortos = int(row.get("mortos", 0))
        feridos = int(row.get("feridos", 0))
        sit = escape(str(status.loc[idx]))

        popup_html = (
            f"<div style='font-family:Arial,sans-serif;font-size:12px;min-width:210px'>"
            f"<strong>{data_str} · BR-{br_str} km {km_str}</strong><br>"
            f"<span>{causa}</span><br>"
            f"<span>Mortos: <b>{mortos}</b> · Feridos: <b>{feridos}</b></span><br>"
            f"<span style='color:#607784'>{sit} · {lat:.5f}, {lon:.5f}</span>"
            f"</div>"
        )

        if is_fatal:
            folium.CircleMarker(
                location=[lat, lon],
                radius=7,
                color="#B84A14",
                weight=2,
                fill=True,
                fill_color="#DC7432",
                fill_opacity=0.9,
                popup=folium.Popup(popup_html, max_width=280),
                tooltip=f"Óbito ({mortos}) · BR-{br_str} km {km_str} ({data_str})",
            ).add_to(fatal_layer)
        else:
            folium.CircleMarker(
                location=[lat, lon],
                radius=5,
                color="#087F8C",
                weight=1.5,
                fill=True,
                fill_color="#087F8C",
                fill_opacity=0.75,
                popup=folium.Popup(popup_html, max_width=280),
            ).add_to(cluster)

    folium.LayerControl(collapsed=False).add_to(accident_map)
    return accident_map.get_root().render()
