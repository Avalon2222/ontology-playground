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


def test_kamus_kolom_mencakup_semua_properti(kon):
    kamus = laporan.kamus_kolom(kon)
    assert list(kamus.columns) == ["tabel", "kolom", "label", "tipe", "terisi_persen", "contoh"]
    assert set(kamus["tabel"]) == set(TIPE_OBJEK)
    assert len(kamus) == sum(len(t.properti) for t in TIPE_OBJEK.values())
    assert kamus["terisi_persen"].between(0, 100).all()
    priok = kamus[(kamus["tabel"] == "pelabuhan") & (kamus["kolom"] == "id")].iloc[0]
    assert priok["terisi_persen"] == 100.0 and priok["contoh"] != ""


def test_kamus_kolom_terisi_persen_turun_bila_kosong(tmp_path):
    def ubah(nama, df):
        if nama == "kapal":
            df.loc[: len(df) // 2 - 1, "alias"] = ""
            return df
        return None

    kamus = laporan.kamus_kolom(_koneksi_kecil(tmp_path, ubah))
    alias = kamus[(kamus["tabel"] == "kapal") & (kamus["kolom"] == "alias")].iloc[0]
    assert 40 <= alias["terisi_persen"] <= 60


def test_ringkasan_tabel(kon):
    ringkas = laporan.ringkasan_tabel(kon).set_index("tabel")
    assert set(ringkas.index) == set(TIPE_OBJEK) | set(basis_data.TABEL_PENGHUBUNG)
    assert ringkas.loc["pelayaran", "baris"] == 520 and ringkas.loc["pelayaran", "jenis"] == "objek"
    assert ringkas.loc["pelayaran", "asal"] == "sintetis" and ringkas.loc["provinsi", "asal"] == "nyata"
    assert (ringkas.loc[basis_data.TABEL_PENGHUBUNG, "jenis"] == "penghubung").all()
    assert ringkas["kosong_persen"].between(0, 100).all()
    # induk_id perusahaan sering kosong, jadi tabel perusahaan tidak boleh 0 % kosong
    assert ringkas.loc["perusahaan", "kosong_persen"] > 0


def test_laporan_markdown_lengkap(kon):
    teks = laporan.laporan_markdown(kon)
    assert teks.startswith("# Ontology Playground: ringkasan data")
    assert f"**{len(TIPE_OBJEK)} tipe objek**" in teks and "## Objek per tipe" in teks
    assert "| 🚢 Kapal | sintetis | 63 |" in teks
    assert "## Tautan per tipe" in teks and "## Rute tersibuk" in teks
    assert "| rendah | 26 |" in teks and "| tinggi | 15 |" in teks
    assert "Semua 13 pemeriksaan lolos." in teks


def test_laporan_markdown_menyebut_masalah(tmp_path):
    def ubah(nama, df):
        if nama == "insiden":
            df.loc[0, "hari_tertahan"] = "-1"
            return df
        return None

    teks = laporan.laporan_markdown(_koneksi_kecil(tmp_path, ubah))
    assert "1 dari 13 pemeriksaan perlu perhatian:" in teks and "- Hari tertahan negatif: 1" in teks


def test_teks_bagikan_lengkap_dan_dipotong(kon):
    teks = laporan.teks_bagikan(kon)
    assert teks.startswith(f"Ontology Playground: {len(TIPE_OBJEK)} tipe objek, ")
    assert "Rute tersibuk: " in teks and " pelayaran)." in teks
    assert teks.endswith("#ontologi #data") and len(teks) <= 280
    pendek = laporan.teks_bagikan(kon, batas=50)
    assert len(pendek) <= 50 and pendek.endswith("…")
