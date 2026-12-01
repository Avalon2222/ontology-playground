"""Ringkasan angka di src/statistik.py, dicocokkan dengan hitungan pandas langsung dari CSV."""

import shutil

import pandas as pd
import pytest

from src import basis_data, statistik


@pytest.fixture(scope="module")
def kon():
    return basis_data.buat_koneksi()


def _koneksi_kecil(tmp_path, ubah):
    """Salin semua CSV ke tmp_path, ubah satu tabel lewat fungsi `ubah(nama, df)`, lalu bangun koneksi baru."""
    for f in basis_data.DIR_DATA.glob("*.csv"):
        shutil.copy(f, tmp_path / f.name)
    for f in tmp_path.glob("*.csv"):
        df = pd.read_csv(f, dtype=str, keep_default_na=False)
        baru = ubah(f.stem, df)
        if baru is not None:
            baru.to_csv(f, index=False)
    return basis_data.buat_koneksi(tmp_path)


def test_rute_tersibuk_cocok_dengan_csv(kon):
    pel = basis_data.muat_tabel("pelayaran")
    hitung = pel.groupby(["asal_id", "tujuan_id"]).size().sort_values(ascending=False)
    r = statistik.rute_tersibuk(kon, n=5)
    assert len(r) == 5
    assert r.loc[0, "pelayaran"] == hitung.iloc[0]
    assert r["pelayaran"].is_monotonic_decreasing
    assert statistik.rute_tersibuk(kon, n=0).empty


def test_rute_tersibuk_seri_diurut_muatan_dan_komoditas_utama(tmp_path):
    def ubah(nama, df):
        if nama == "pelayaran":
            df = df.head(5).copy()
            df["asal_id"] = ["IDJKT", "IDJKT", "IDJKT", "IDSUB", "IDSUB"]
            df["tujuan_id"] = ["IDSUB", "IDSUB", "IDSUB", "IDJKT", "IDJKT"]
            df["komoditas_id"] = ["semen", "nikel", "semen", "nikel", "nikel"]
            df["muatan"] = ["10", "20", "30", "500", "500"]
            return df
        return None
    kon = _koneksi_kecil(tmp_path, ubah)
    r = statistik.rute_tersibuk(kon, n=10)
    assert r["pelayaran"].tolist() == [3, 2]
    assert r.loc[0, "komoditas_utama"] == "semen" and r.loc[0, "muatan"] == 60
    assert r.loc[1, "komoditas_utama"] == "nikel" and r.loc[1, "muatan"] == 1000


def test_insiden_per_kuartal_total_sama_dengan_csv(kon):
    ins = basis_data.muat_tabel("insiden")
    q = statistik.insiden_per_kuartal(kon)
    assert q["total"].sum() == len(ins)
    assert (q[statistik.URUTAN_TINGKAT].sum(axis=1) <= q["total"]).all()
    assert q["hari_tertahan"].sum() == pd.to_numeric(ins["hari_tertahan"]).sum()
    assert q["kuartal"].is_unique


def test_insiden_per_kuartal_isi_kuartal_kosong(tmp_path):
    def ubah(nama, df):
        if nama == "insiden":
            df = df.head(3).copy()
            df["tanggal"] = ["2024-01-10", "2024-08-02", "2024-08-30"]
            df["tingkat"] = ["Tinggi", "sedang", "sedang"]
            df["hari_tertahan"] = ["4", "1", "2"]
            return df
        return None
    q = statistik.insiden_per_kuartal(_koneksi_kecil(tmp_path, ubah))
    assert q["kuartal"].tolist() == ["2024Q1", "2024Q2", "2024Q3"]
    assert q["tinggi"].tolist() == [1, 0, 0]          # huruf besar disamakan
    assert q["sedang"].tolist() == [0, 0, 2]
    assert q["hari_tertahan"].tolist() == [4, 0, 3]


def test_rasio_insiden_pelabuhan_abaikan_pelabuhan_sepi(tmp_path):
    def ubah(nama, df):
        if nama == "pelayaran":
            df = df.head(13).copy()
            df["asal_id"] = ["IDJKT"] * 10 + ["IDSUB", "IDSUB", "IDBPN"]
            df["tujuan_id"] = ["SGSIN"] * 10 + ["IDJKT", "IDJKT", "IDSUB"]
            return df
        if nama == "insiden":
            df = df.head(4).copy()
            df["pelabuhan_id"] = ["IDJKT", "IDJKT", "IDJKT", "IDBPN"]
            return df
        return None
    r = statistik.rasio_insiden_pelabuhan(_koneksi_kecil(tmp_path, ubah), min_singgah=10)
    assert r["pelabuhan"].tolist() == ["Tanjung Priok", "Singapura"]
    assert r.loc[0, "singgah"] == 12 and r.loc[0, "insiden"] == 3 and r.loc[0, "per_100"] == 25.0
    assert r.loc[1, "insiden"] == 0                    # Balikpapan (1 singgah) tidak ikut walau rasionya 100
    assert statistik.rasio_insiden_pelabuhan(_koneksi_kecil(tmp_path, ubah), n=0).empty


def test_rasio_insiden_pelabuhan_data_asli(kon):
    r = statistik.rasio_insiden_pelabuhan(kon, min_singgah=10, n=5)
    assert len(r) == 5 and (r["singgah"] >= 10).all()
    assert r["per_100"].is_monotonic_decreasing


def test_insiden_per_umur_kapal_kelompok_dan_rata_rata(tmp_path):
    def ubah(nama, df):
        if nama == "kapal":
            df = df.head(4).copy()
            df["tahun_dibangun"] = ["2020", "2018", "2001", ""]
            return df
        if nama == "insiden":
            ids = basis_data.muat_tabel("kapal").head(4)["id"].tolist()
            df = df.head(3).copy()
            df["kapal_id"] = [ids[2], ids[2], ids[0]]
            return df
        return None
    r = statistik.insiden_per_umur_kapal(_koneksi_kecil(tmp_path, ubah), tahun_acuan=2025)
    assert r["kelompok_umur"].tolist() == ["0–9 th", "20–29 th"]
    assert r["kapal"].tolist() == [2, 1]                     # kapal tanpa tahun dilewati
    assert r["per_kapal"].tolist() == [0.5, 2.0]


def test_insiden_per_umur_kapal_data_asli(kon):
    r = statistik.insiden_per_umur_kapal(kon, tahun_acuan=2026)
    assert r["kapal"].sum() == len(basis_data.muat_tabel("kapal"))
    assert r["insiden"].sum() == len(basis_data.muat_tabel("insiden"))
