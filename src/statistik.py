"""
statistik.py - Ringkasan angka di atas ontologi: rute tersibuk, tren insiden, pelabuhan dan kapal yang
paling sering bermasalah.

Semua fungsi menerima koneksi SQLite dari basis_data.buat_koneksi() dan mengembalikan DataFrame,
tanpa Streamlit, supaya bisa diuji.
"""

from __future__ import annotations

import sqlite3

import pandas as pd

from src.basis_data import sql_df


def rute_tersibuk(kon: sqlite3.Connection, n: int = 10) -> pd.DataFrame:
    """Pasangan pelabuhan asal -> tujuan dengan pelayaran terbanyak, beserta total muatan dan komoditas utamanya.

    Seri jumlah pelayaran diurutkan menurut total muatan (terbesar dulu), lalu nama rute.
    """
    kolom = ["asal", "tujuan", "pelayaran", "muatan", "komoditas_utama"]
    df = sql_df(kon, """
        SELECT a.nama AS asal, t.nama AS tujuan, p.komoditas_id, p.muatan
        FROM pelayaran p
        JOIN pelabuhan a ON a.id = p.asal_id
        JOIN pelabuhan t ON t.id = p.tujuan_id
    """)
    if df.empty or n <= 0:
        return pd.DataFrame(columns=kolom)
    df["muatan"] = pd.to_numeric(df["muatan"], errors="coerce").fillna(0)
    g = df.groupby(["asal", "tujuan"]).agg(pelayaran=("muatan", "size"), muatan=("muatan", "sum")).reset_index()
    utama = (df.groupby(["asal", "tujuan", "komoditas_id"]).size().reset_index(name="n")
               .sort_values(["asal", "tujuan", "n", "komoditas_id"], ascending=[True, True, False, True], kind="mergesort")
               .drop_duplicates(["asal", "tujuan"]))
    g = g.merge(utama[["asal", "tujuan", "komoditas_id"]], on=["asal", "tujuan"]).rename(columns={"komoditas_id": "komoditas_utama"})
    g = g.sort_values(["pelayaran", "muatan", "asal", "tujuan"], ascending=[False, False, True, True], kind="mergesort")
    g["muatan"] = g["muatan"].astype(int)
    return g.head(n).reset_index(drop=True)[kolom]


URUTAN_TINGKAT = ["rendah", "sedang", "tinggi"]


def insiden_per_kuartal(kon: sqlite3.Connection) -> pd.DataFrame:
    """Jumlah insiden per kuartal, dipecah menurut tingkat (rendah/sedang/tinggi), plus total hari kapal tertahan.

    Kuartal tanpa insiden tetap muncul dengan 0 supaya tren tidak melompat. Insiden tanpa tanggal dilewati.
    """
    kolom = ["kuartal", *URUTAN_TINGKAT, "total", "hari_tertahan"]
    df = sql_df(kon, "SELECT tanggal, tingkat, hari_tertahan FROM insiden")
    df["tanggal"] = pd.to_datetime(df["tanggal"], errors="coerce")
    df = df.dropna(subset=["tanggal"])
    if df.empty:
        return pd.DataFrame(columns=kolom)
    df["kuartal"] = df["tanggal"].dt.to_period("Q")
    df["tingkat"] = df["tingkat"].fillna("").astype(str).str.strip().str.lower()
    df["hari_tertahan"] = pd.to_numeric(df["hari_tertahan"], errors="coerce").fillna(0)
    semua = pd.period_range(df["kuartal"].min(), df["kuartal"].max(), freq="Q")
    hitung = df.pivot_table(index="kuartal", columns="tingkat", values="hari_tertahan", aggfunc="size", fill_value=0)
    hitung = hitung.reindex(index=semua, columns=URUTAN_TINGKAT, fill_value=0)
    hasil = hitung.copy()
    # Tingkat di luar tiga nilai baku tetap masuk total, supaya jumlahnya sama dengan banyaknya insiden.
    hasil["total"] = df.groupby("kuartal").size().reindex(semua, fill_value=0)
    hasil["hari_tertahan"] = df.groupby("kuartal")["hari_tertahan"].sum().reindex(semua, fill_value=0).astype(int)
    hasil.index = hasil.index.astype(str)
    return hasil.rename_axis("kuartal").reset_index()[kolom]


def rasio_insiden_pelabuhan(kon: sqlite3.Connection, min_singgah: int = 10, n: int = 10) -> pd.DataFrame:
    """Pelabuhan dengan insiden terbanyak per 100 singgahan (pelayaran yang berangkat dari atau tiba di sana).

    Pelabuhan dengan singgahan di bawah `min_singgah` dilewati, karena satu insiden di pelabuhan sepi
    membuat rasionya melonjak. Seri rasio diurutkan menurut jumlah insiden, lalu nama.
    """
    kolom = ["pelabuhan", "singgah", "insiden", "per_100"]
    singgah = sql_df(kon, """
        SELECT pelabuhan_id, COUNT(*) AS singgah FROM (
            SELECT asal_id AS pelabuhan_id FROM pelayaran
            UNION ALL
            SELECT tujuan_id FROM pelayaran WHERE tujuan_id <> asal_id
        ) GROUP BY pelabuhan_id
    """)
    insiden = sql_df(kon, "SELECT pelabuhan_id, COUNT(*) AS insiden FROM insiden GROUP BY pelabuhan_id")
    nama = sql_df(kon, "SELECT id AS pelabuhan_id, nama AS pelabuhan FROM pelabuhan")
    df = singgah.merge(insiden, on="pelabuhan_id", how="left").merge(nama, on="pelabuhan_id", how="left")
    df["insiden"] = df["insiden"].fillna(0).astype(int)
    df["pelabuhan"] = df["pelabuhan"].fillna(df["pelabuhan_id"])
    df = df[df["singgah"] >= max(min_singgah, 1)]
    if df.empty or n <= 0:
        return pd.DataFrame(columns=kolom)
    df["per_100"] = (100 * df["insiden"] / df["singgah"]).round(1)
    df = df.sort_values(["per_100", "insiden", "pelabuhan"], ascending=[False, False, True], kind="mergesort")
    return df.head(n).reset_index(drop=True)[kolom]


def insiden_per_umur_kapal(kon: sqlite3.Connection, tahun_acuan: int, lebar: int = 10) -> pd.DataFrame:
    """Rata-rata insiden per kapal menurut kelompok umur (0-9, 10-19, ... tahun), untuk menguji
    dugaan "kapal tua lebih sering bermasalah". Kapal tanpa tahun dibangun dilewati.
    """
    kolom = ["kelompok_umur", "kapal", "insiden", "per_kapal"]
    df = sql_df(kon, """
        SELECT k.id, k.tahun_dibangun, COUNT(i.id) AS insiden
        FROM kapal k LEFT JOIN insiden i ON i.kapal_id = k.id
        GROUP BY k.id, k.tahun_dibangun
    """)
    df["tahun_dibangun"] = pd.to_numeric(df["tahun_dibangun"], errors="coerce")
    df = df.dropna(subset=["tahun_dibangun"])
    if df.empty or lebar <= 0:
        return pd.DataFrame(columns=kolom)
    umur = (tahun_acuan - df["tahun_dibangun"]).clip(lower=0)
    bawah = (umur // lebar * lebar).astype(int)
    df["kelompok_umur"] = bawah.astype(str) + "–" + (bawah + lebar - 1).astype(str) + " th"
    df["_urut"] = bawah
    g = df.groupby(["_urut", "kelompok_umur"]).agg(kapal=("id", "size"), insiden=("insiden", "sum")).reset_index()
    g["per_kapal"] = (g["insiden"] / g["kapal"]).round(2)
    return g.sort_values("_urut").reset_index(drop=True)[kolom]
