"""Tes src/laporan.py: cek kualitas, kamus kolom, ringkasan tabel, laporan Markdown, teks bagikan."""
import pandas as pd
import pytest

from src import basis_data, laporan
from src.ontologi import TIPE_OBJEK
from tests.test_statistik import _koneksi_kecil


@pytest.fixture(scope="module")
def kon():
    return basis_data.buat_koneksi()


def _idx(hasil: pd.DataFrame) -> pd.DataFrame:
    return hasil.set_index("pemeriksaan")


def test_cek_kualitas_data_asli_bersih(kon):
    hasil = _idx(laporan.cek_kualitas(kon, tahun_acuan=2026))
    assert len(hasil) == 13
    assert (hasil["status"] == "ok").all(), hasil[hasil["status"] != "ok"]
    assert hasil.loc["Penunjuk ke objek yang tidak ada", "nilai"] == "0"


def test_cek_kualitas_menangkap_masalah(tmp_path):
    def ubah(nama, df):
        if nama == "pelayaran":
            df.loc[0, ["berangkat", "tiba"]] = ["2025-10-14", "2025-10-11"]   # terbalik
            df.loc[1, "muatan"] = "0"
            df.loc[2, "muatan"] = "9999999"                                   # jauh di atas DWT kapal mana pun
            df.loc[3, "status"] = "hilang"
            return df
        if nama == "kapal":
            df.loc[0, "tahun_dibangun"] = "1890"
            df.loc[1, "nama"] = ""
            return df
        if nama == "pelabuhan":
            df.loc[0, "lat"] = "95"
            return df
        if nama == "insiden":
            df.loc[0, "tanggal"] = "1999-01-01"
            df.loc[1, "tingkat"] = "parah"
            df.loc[2, "hari_tertahan"] = "-4"
            df.loc[3, "kapal_id"] = "KPL-999"                                 # penunjuk putus
            return df
        return None

    hasil = _idx(laporan.cek_kualitas(_koneksi_kecil(tmp_path, ubah), tahun_acuan=2026))
    assert hasil.loc["Pelayaran tiba sebelum berangkat", "nilai"] == "1"
    assert hasil.loc["Pelayaran dengan muatan kosong atau ≤ 0", "nilai"] == "1"
    assert hasil.loc["Muatan melebihi DWT kapal", "nilai"] == "1"
    assert hasil.loc["Status pelayaran tidak dikenal", "nilai"] == "1"
    assert hasil.loc["Kapal dengan tahun dibangun tidak wajar", "nilai"] == "1"
    assert hasil.loc["Objek tanpa nama", "nilai"] == "1"
    assert hasil.loc["Koordinat pelabuhan di luar rentang", "nilai"] == "1"
    assert hasil.loc["Insiden di luar jendela pelayarannya", "nilai"] == "1"
    assert hasil.loc["Tingkat insiden tidak dikenal", "nilai"] == "1"
    assert hasil.loc["Hari tertahan negatif", "nilai"] == "1"
    assert hasil.loc["Penunjuk ke objek yang tidak ada", "status"] == "perhatian"
    assert (hasil["status"] == "perhatian").sum() == 11


def test_cek_kualitas_pasangan_ganda(tmp_path):
    def ubah(nama, df):
        if nama == "komoditas_provinsi":
            return pd.concat([df, df.iloc[[0, 0]]], ignore_index=True)   # baris pertama dua kali lagi
        return None

    hasil = _idx(laporan.cek_kualitas(_koneksi_kecil(tmp_path, ubah), tahun_acuan=2026))
    assert hasil.loc["Pasangan ganda di tabel penghubung", "nilai"] == "2"
