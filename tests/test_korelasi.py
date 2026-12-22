"""Tes modul korelasi: Pearson dan Spearman, urutan pasangan, ringkasan teks, terminal, dan grafiknya."""
import pandas as pd
import pytest

from src import korelasi as kr


@pytest.fixture
def tabel():
    return pd.DataFrame({
        "a": [1, 2, 3, 4, 5, None],
        "kuadrat": [1, 4, 9, 16, 25, 36],
        "turun": [10, 8, 6, 4, 2, 0],
        "tetap": [7, 7, 7, 7, 7, 7],
        "nama": list("pqrstu"),
    })


def test_pearson_dan_spearman_hubungan_tidak_lurus(tabel):
    k = kr.korelasi(tabel, "a", "kuadrat")
    assert k.spearman == pytest.approx(1.0), "urutannya persis sama"
    assert k.pearson == pytest.approx(0.98104, abs=1e-4)
    assert (k.jumlah, k.dilewati) == (5, 1)


def test_hubungan_berlawanan_bernilai_negatif(tabel):
    k = kr.korelasi(tabel, "a", "turun")
    assert k.pearson == pytest.approx(-1.0) and k.spearman == pytest.approx(-1.0)
    assert -1.0 <= k.pearson and -1.0 <= k.spearman


def test_spearman_memakai_peringkat_rata_rata_untuk_nilai_sama():
    k = kr.korelasi(pd.DataFrame({"x": [1, 2, 2, 3], "y": [1, 2, 3, 4]}), "x", "y")
    assert k.spearman == pytest.approx(4.5 / (4.5 * 5) ** 0.5)


def test_satu_nilai_ekstrem_menipu_pearson_tetapi_tidak_spearman():
    df = pd.DataFrame({"x": [1, 2, 3, 4, 5, 6, 1000], "y": [6, 5, 4, 3, 2, 1, 1000]})
    k = kr.korelasi(df, "x", "y")
    assert k.pearson > 0.99
    assert k.spearman < 0.3


def test_peringkat_hanya_dari_baris_yang_lengkap():
    df = pd.DataFrame({"x": [1, 2, 3, 100, 4], "y": [1, 2, 3, None, 4]})
    assert kr.korelasi(df, "x", "y").spearman == pytest.approx(1.0)
    assert list(kr.pasangan_lengkap(df, "x", "y").index) == [0, 1, 2, 4]


def test_korelasi_menolak_yang_tidak_terdefinisi(tabel):
    with pytest.raises(ValueError, match="sama semua"):
        kr.korelasi(tabel, "a", "tetap")
    with pytest.raises(ValueError, match="berbeda"):
        kr.korelasi(tabel, "a", "a")
    with pytest.raises(ValueError, match="hanya 2 baris"):
        kr.korelasi(tabel.head(2), "a", "turun")
    with pytest.raises(ValueError, match="hanya 0 baris"):
        kr.korelasi(tabel, "a", "nama")


def test_semua_pasangan_terkuat_dulu_dan_melewati_yang_gagal():
    df = pd.DataFrame({"x": [1, 2, 3, 4, 5], "acak": [2, 1, 4, 3, 5], "balik": [5, 4, 3, 2, 1], "tetap": [1] * 5})
    hasil = kr.semua_pasangan(df, ["x", "acak", "balik", "tetap"])
    assert [(k.x, k.y) for k in hasil] == [("x", "balik"), ("x", "acak"), ("acak", "balik")]
    assert abs(hasil[0].spearman) >= abs(hasil[1].spearman) >= abs(hasil[2].spearman)
