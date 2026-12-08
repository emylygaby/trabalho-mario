"""ETL reproduzível: fontes preservadas, quarentena e substituição atômica do SQLite."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import unicodedata
from contextlib import closing
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data/processed/observatorio.sqlite"
REFERENCE = ROOT / "data/reference/cmtu_2025.json"
VERSION = "1.0.0"
COUNTS = ["pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos"]
CATEGORIES = ["municipio", "uf", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo"]
DAYS = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sábado", "Domingo"]
MISSING = {"", "NA", "N/A", "NULL", "NAN", "NONE", "-"}


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def source_paths(root: Path) -> list[Path]:
    return sorted(root.glob("datatran20??.csv")) + list(root.glob("acidentes_londrina_2020_2026.csv"))


def signature(root: Path = ROOT) -> str:
    paths = source_paths(root) + [root / "data/reference/cmtu_2025.json", Path(__file__)]
    paths += sorted((root / "data/raw").glob("*.pdf"))
    h = hashlib.sha256(VERSION.encode())
    for p in paths:
        h.update(p.name.encode())
        h.update(digest(p).encode())
    return h.hexdigest()


def normal_text(value):
    if pd.isna(value):
        return None
    text = unicodedata.normalize("NFC", str(value)).strip()
    text = " ".join(text.split())
    return None if text.upper() in MISSING else text


def numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series.astype("string").str.replace(",", ".", regex=False), errors="coerce")


def read_local(path: Path):
    """Valida o encoding estritamente; lê em blocos e retém só o recorte relevante."""
    try:
        path.read_bytes().decode("utf-8-sig")
        encoding = "utf-8-sig"
    except UnicodeDecodeError:
        encoding = "cp1252"
    pieces, total = [], 0
    for chunk in pd.read_csv(path, sep=";", encoding=encoding, dtype="string", keep_default_na=False, chunksize=25000, on_bad_lines="error"):
        required = {"data_inversa", "horario", "municipio", "br", "km", *COUNTS}
        if not required.issubset(chunk.columns):
            raise ValueError(f"Esquema inesperado em {path.name}: faltam {required - set(chunk.columns)}")
        chunk["linha_origem"] = np.arange(total + 2, total + len(chunk) + 2)
        total += len(chunk)
        mask = chunk.municipio.str.strip().str.upper().eq("LONDRINA")
        if "uf" in chunk:
            mask &= chunk.uf.str.strip().str.upper().eq("PR")
        pieces.append(chunk.loc[mask].copy())
    return pd.concat(pieces, ignore_index=True), encoding, total


def clean(df: pd.DataFrame, source: str, year: int | None, today: str):
    df = df.copy()
    df["fonte_arquivo"] = source
    if "id" not in df:
        df["id"] = None
    if "uf" not in df:
        df["uf"] = "PR"
    for col in CATEGORIES + ["horario", "id"]:
        if col not in df:
            df[col] = None
        df[col] = df[col].map(normal_text)
    df["municipio"] = df.municipio.str.upper()
    df["uf"] = df.uf.str.upper()
    dates = pd.to_datetime(df.data_inversa, format="%Y-%m-%d", errors="coerce")
    reasons = pd.Series("", index=df.index, dtype="string")
    reasons.loc[dates.isna()] += "data_invalida;"
    reasons.loc[dates.gt(pd.Timestamp(today))] += "data_futura;"
    if year:
        reasons.loc[dates.notna() & dates.dt.year.ne(year)] += "ano_diverge_arquivo;"
        reasons.loc[df.id.isna()] += "id_ausente;"
    time_ok = df.horario.fillna("").str.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d")
    df["horario_valido"] = time_ok.astype(int)
    df.loc[~time_ok, "horario"] = None
    for col in COUNTS:
        val = numeric(df[col])
        invalid = val.isna() | (val < 0) | (val % 1 != 0)
        reasons.loc[invalid] += f"{col}_invalido;"
        df[col] = val.where(~invalid).astype("Int64")
    for col in ["km", "latitude", "longitude"]:
        if col not in df:
            df[col] = None
        df[col] = numeric(df[col])
    df.loc[df.km.lt(0), "km"] = np.nan
    br = numeric(df.br)
    df["br"] = br.where(br.between(1, 999) & br.mod(1).eq(0)).astype("Int64").astype("string").str.zfill(3)
    df["data_inversa"] = dates.dt.strftime("%Y-%m-%d")
    df["ano"] = dates.dt.year.astype("Int64")
    df["mes"] = dates.dt.month.astype("Int64")
    df["dia_ordem"] = dates.dt.day_of_week.astype("Int64")
    df["dia_semana"] = df.dia_ordem.map(dict(enumerate(DAYS)))
    df["hora"] = pd.to_numeric(df.horario.str.slice(0, 2), errors="coerce").astype("Int64")
    df["periodo"] = df.hora.map(lambda h: None if pd.isna(h) else ["Madrugada", "Manhã", "Tarde", "Noite"][int(h)//6])
    world_ok = df.latitude.between(-90, 90) & df.longitude.between(-180, 180)
    # Faixa ampla de plausibilidade; não substitui uma validação com polígono municipal.
    local_ok = df.latitude.between(-24.1, -22.8) & df.longitude.between(-51.6, -50.7)
    df["coordenada_plausivel"] = (world_ok & local_ok).astype(int)
    df["coordenada_original"] = df.latitude.astype("string").fillna("") + ", " + df.longitude.astype("string").fillna("")
    df.loc[~(world_ok & local_ok), ["latitude", "longitude"]] = np.nan
    df["inconsistencia_feridos"] = df.feridos.ne(df.feridos_leves + df.feridos_graves).fillna(False).astype(int)
    df["inconsistencia_pessoas"] = df.pessoas.ne(df.mortos + df.feridos + df.ilesos + df.ignorados).fillna(False).astype(int)
    df["fatal"] = df.mortos.gt(0).fillna(False).astype(int)
    df["inconsistencia_classificacao"] = (df.classificacao_acidente.fillna("").str.casefold().str.contains("fata") != df.fatal.eq(1)).astype(int)
    df["chave_natural"] = df.apply(natural_key, axis=1)
    rejected = df.loc[reasons.ne("")].copy()
    rejected["motivo"] = reasons.loc[reasons.ne("")]
    return df.loc[reasons.eq("")].copy(), rejected


def natural_key(row) -> str:
    fields = ["" if pd.isna(row.get(c)) else str(row.get(c)) for c in ["data_inversa", "horario", "municipio", "br", "tipo_acidente"]]
    for c in ["km", "latitude", "longitude"]:
        v = row.get(c)
        fields.append("" if pd.isna(v) else f"{float(v):.5f}")
    return hashlib.sha256("|".join(fields).encode()).hexdigest()


def ensure_database(root: Path = ROOT, force=False) -> Path:
    db = root / "data/processed/observatorio.sqlite"
    sig = signature(root)
    if db.exists() and not force:
        try:
            with closing(sqlite3.connect(db)) as conn:
                old = conn.execute("SELECT value FROM metadata WHERE key='signature'").fetchone()
                if old and old[0] == sig:
                    return db
        except sqlite3.DatabaseError:
            pass
    return build_database(root, sig)


def build_database(root: Path = ROOT, sig: str | None = None) -> Path:
    sig = sig or signature(root)
    now = datetime.now(ZoneInfo("America/Sao_Paulo"))
    manifest, frames, quarantines, logs, overlaps = [], [], [], [], []
    paths = source_paths(root)
    if not paths:
        raise FileNotFoundError("Nenhum CSV encontrado na raiz do projeto.")
    annual_years = {int(p.stem[-4:]) for p in paths if p.stem.startswith("datatran")}
    for path in paths:
        raw, enc, total = read_local(path)
        year = int(path.stem[-4:]) if path.stem.startswith("datatran") else None
        good, bad = clean(raw, path.name, year, now.date().isoformat())
        manifest.append({"arquivo": path.name, "sha256": digest(path), "bytes": path.stat().st_size, "encoding": enc, "linhas_lidas": total, "linhas_londrina": len(raw), "data_min": raw.data_inversa.min() if len(raw) else None, "data_max": raw.data_inversa.max() if len(raw) else None, "origem": "PRF — arquivo anual fornecido" if year else "Recorte fornecido; produtor original não comprovado; UF inferida pelo recorte"})
        if len(bad):
            quarantines.append(bad)
        key = "id" if year else "chave_natural"
        # Repetições idênticas são descartadas. Conflitos na mesma chave vão à quarentena.
        compare = [c for c in good.columns if c not in ["linha_origem", "fonte_arquivo"]]
        exact = good.duplicated(subset=compare)
        logs.append({"arquivo": path.name, "regra": "duplicata_exata", "quantidade": int(exact.sum()), "acao": "manter primeira; preservar bruto"})
        good = good.loc[~exact].copy()
        conflict = good.duplicated(key, keep=False)
        if conflict.any():
            q = good.loc[conflict].copy(); q["motivo"] = f"chave_{key}_conflitante;"; quarantines.append(q)
            good = good.loc[~conflict].copy()
        if year is None:
            redundant = good.ano.isin(annual_years)
            canonical = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
            canonical_keys = set(canonical.chave_natural) if len(canonical) else set()
            for _, row in good.loc[redundant].iterrows():
                candidates = canonical.loc[canonical.chave_natural.eq(row.chave_natural)]
                same = False
                if len(candidates) == 1:
                    same = all(row[c] == candidates.iloc[0][c] for c in COUNTS)
                overlaps.append({"arquivo": path.name, "linha_origem": int(row.linha_origem), "ano": int(row.ano), "chave_encontrada": int(row.chave_natural in canonical_keys), "contagens_iguais": int(same), "acao": "anual tem precedência; recorte não adicionado"})
            logs.append({"arquivo": path.name, "regra": "recorte_em_anos_com_arquivo_anual", "quantidade": int(redundant.sum()), "acao": "não somar; auditar correspondência"})
            good = good.loc[~redundant].copy()
        frames.append(good)
    accidents = pd.concat(frames, ignore_index=True)
    accidents["ocorrencia_id"] = accidents.apply(lambda r: f"PRF:{r.id}" if pd.notna(r.id) else f"RECORTE:{r.chave_natural}", axis=1)
    if accidents.ocorrencia_id.duplicated().any():
        raise ValueError("IDs repetidos entre arquivos anuais; carga interrompida para revisão.")
    ref = json.loads((root / "data/reference/cmtu_2025.json").read_text(encoding="utf-8"))
    pdf_source = root / ref["source_file"]
    if not pdf_source.exists() or digest(pdf_source) != ref["source_sha256"]:
        raise ValueError("O PDF CMTU está ausente ou mudou de versão. Confira a transcrição e atualize source_sha256 antes da carga.")
    factors = pd.DataFrame(ref["factors"])
    factors["percent_calculated"] = factors["count"] / ref["total_deaths"] * 100
    factors["denominator"] = ref["total_deaths"]
    factors["frequency_page"] = 20
    factors["count_page"] = 19
    factors["weight_page"] = 21
    factors["year"] = ref["reference_year"]
    distributions = []
    for d in ref["distributions"]:
        if sum(d["counts"]) != ref["total_deaths"]:
            raise ValueError(f"Distribuição {d['dimension']} não fecha com o denominador documentado.")
        for order, (label, n) in enumerate(zip(d["categories"], d["counts"], strict=True)):
            distributions.append({"dimension": d["dimension"], "category": label, "count": n, "percent": n/ref["total_deaths"]*100, "denominator": ref["total_deaths"], "sort_order": order, "page": d["page"], "year": 2025, "unit": "vítima fatal — agregado publicado"})
    monthly = []
    for version in ref["monthly_versions"]:
        for m, (deaths, crashes) in enumerate(zip(version["deaths"], version["crashes"], strict=True), start=1):
            monthly.append({"version": version["version"], "page": version["page"], "month": m, "deaths": deaths, "crashes": crashes, "year": 2025})
    for pdf in sorted((root / "data/raw").glob("*.pdf")):
        manifest.append({"arquivo": str(pdf.relative_to(root)), "sha256": digest(pdf), "bytes": pdf.stat().st_size, "encoding": "PDF", "linhas_lidas": None, "linhas_londrina": None, "data_min": None, "data_max": None, "origem": "Publicação oficial; ver fontes no README e referência JSON"})
    manifest.append({"arquivo": "data/reference/cmtu_2025.json", "sha256": digest(root / "data/reference/cmtu_2025.json"), "bytes": (root / "data/reference/cmtu_2025.json").stat().st_size, "encoding": "UTF-8", "linhas_lidas": None, "linhas_londrina": None, "data_min": "2025-01-01", "data_max": "2025-12-31", "origem": ref["method"]})
    quarantine = pd.concat(quarantines, ignore_index=True) if quarantines else pd.DataFrame(columns=["fonte_arquivo", "linha_origem", "motivo"])
    overlap_df = pd.DataFrame(overlaps, columns=["arquivo", "linha_origem", "ano", "chave_encontrada", "contagens_iguais", "acao"])
    audit = pd.DataFrame(logs)
    quality = pd.DataFrame(ref["quality_notes"])
    metadata = pd.DataFrame({"key": ["signature", "etl_version", "created_at", "scope", "total_cmtu", "previous_total_cmtu", "toxicology_pending"], "value": [sig, VERSION, now.isoformat(), "Londrina/PR; PRF por ocorrência + CMTU agregada 2025; sem JOIN individual", str(ref["total_deaths"]), str(ref["previous_deaths"]), str(ref["pending_toxicology"])]})
    target = root / "data/processed/observatorio.sqlite"
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(f".building.{os.getpid()}.sqlite")
    tables = {"prf_ocorrencias": accidents, "fontes": pd.DataFrame(manifest), "etl_auditoria": audit, "quarentena": quarantine, "sobreposicoes": overlap_df, "cmtu_fatores": factors, "cmtu_distribuicoes": pd.DataFrame(distributions), "cmtu_mensal_versoes": pd.DataFrame(monthly), "cmtu_qualidade": quality, "metadata": metadata}
    try:
        with closing(sqlite3.connect(tmp)) as conn:
            for name, frame in tables.items():
                frame.to_sql(name, conn, if_exists="replace", index=False)
            conn.execute("CREATE UNIQUE INDEX ux_prf_id ON prf_ocorrencias(ocorrencia_id)")
            conn.execute("CREATE INDEX ix_prf_ano ON prf_ocorrencias(ano)")
            conn.execute("CREATE UNIQUE INDEX ux_cmtu_distribuicao ON cmtu_distribuicoes(dimension,category,year)")
            conn.execute("CREATE UNIQUE INDEX ux_cmtu_fator ON cmtu_fatores(category,year)")
            conn.execute("CREATE UNIQUE INDEX ux_metadata ON metadata(key)")
            assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            conn.commit()
        os.replace(tmp, target)
    finally:
        if tmp.exists():
            tmp.unlink()
    for name, frame in tables.items():
        frame.to_csv(target.parent / f"{name}.csv", sep=";", index=False, encoding="utf-8-sig")
    summary = {"created_at": now.isoformat(), "etl_version": VERSION, "signature": sig, "csv_rows_scanned": int(sum(m.get("linhas_lidas") or 0 for m in manifest)), "londrina_rows_retained": len(accidents), "quarantined_rows": len(quarantine), "redundant_subset_rows": len(overlaps), "subset_unmatched": int((overlap_df.chave_encontrada == 0).sum()), "subset_count_disagreements": int(((overlap_df.chave_encontrada == 1) & (overlap_df.contagens_iguais == 0)).sum()), "invalid_coordinates": int(accidents.coordenada_plausivel.eq(0).sum()), "inconsistent_people_counts": int(accidents.inconsistencia_pessoas.sum()), "inconsistent_injured_counts": int(accidents.inconsistencia_feridos.sum()), "invalid_times": int(accidents.horario_valido.eq(0).sum()), "inconsistent_classification": int(accidents.inconsistencia_classificacao.sum())}
    (target.parent / "resumo_etl.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def read_table(name: str, db: Path = DB_PATH) -> pd.DataFrame:
    allowed = {"prf_ocorrencias", "fontes", "etl_auditoria", "quarentena", "sobreposicoes", "cmtu_fatores", "cmtu_distribuicoes", "cmtu_mensal_versoes", "cmtu_qualidade", "metadata"}
    if name not in allowed:
        raise ValueError("Tabela não permitida")
    with closing(sqlite3.connect(f"{db.as_uri()}?mode=ro", uri=True)) as conn:
        return pd.read_sql_query(f'SELECT * FROM "{name}"', conn)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    print(ensure_database(force=args.force))
