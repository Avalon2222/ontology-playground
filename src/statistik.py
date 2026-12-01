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
