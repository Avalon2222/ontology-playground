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
