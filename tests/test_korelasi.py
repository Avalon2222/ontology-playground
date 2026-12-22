"""Tes modul korelasi: Pearson dan Spearman, urutan pasangan, ringkasan teks, terminal, dan grafiknya."""
import io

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


def test_format_korelasi_bertanda_dan_tanpa_minus_nol():
    assert kr.format_korelasi(0.874) == "+0,87"
    assert kr.format_korelasi(-0.31) == "-0,31"
    assert kr.format_korelasi(-0.001) == kr.format_korelasi(0.0) == "0,00"


@pytest.mark.parametrize(("nilai", "sebutan"), [
    (0.05, "nyaris tidak ada"), (-0.1, "lemah"), (0.3, "sedang"), (-0.6, "kuat"), (0.8, "sangat kuat"),
    (-1.0, "sangat kuat"), (0.098, "lemah"), (0.094, "nyaris tidak ada"),
])
def test_kekuatan_tidak_melihat_tanda(nilai, sebutan):
    assert kr.kekuatan(nilai) == sebutan


def test_teks_ringkasan_arah_dan_baris_yang_dilewati(tabel):
    teks = kr.teks_ringkasan(kr.korelasi(tabel, "a", "turun"))
    assert teks.startswith("a dan turun berlawanan arah, hubungannya sangat kuat: Spearman -1,00, Pearson -1,00 dari 5 baris.")
    assert "Datanya sedikit" in teks
    assert teks.endswith("1 baris tanpa pasangan nilai lengkap tidak dihitung.")
    assert "jauh berbeda" not in teks


def test_teks_ringkasan_hanya_memperingatkan_kalau_perlu():
    tenang = kr.teks_ringkasan(kr.Korelasi("x", "y", 1200, 0, 0.55, 0.5))
    assert tenang == "x dan y searah, hubungannya sedang: Spearman +0,50, Pearson +0,55 dari 1.200 baris."
    assert "jauh berbeda" in kr.teks_ringkasan(kr.Korelasi("x", "y", 1200, 0, 0.9, 0.5))
    lepas = kr.teks_ringkasan(kr.Korelasi("x", "y", 1200, 0, 0.02, -0.03))
    assert lepas.startswith("Hubungan x dan y nyaris tidak ada") and "arah" not in lepas


def test_tabel_pasangan_berformat_indonesia():
    baris = kr.tabel_pasangan([kr.Korelasi("x", "y", 1200, 3, 0.9, -0.5)])
    assert baris == [{"kolom x": "x", "kolom y": "y", "Spearman": "-0,50", "Pearson": "+0,90", "kekuatan": "sedang",
                      "baris": "1.200"}]


def test_muat_berkas_hanya_yang_punya_pasangan(tmp_path):
    pd.DataFrame({"x": [1, 2, 3], "y": [3, 1, 2]}).to_csv(tmp_path / "dua.csv", index=False)
    pd.DataFrame({"x": [1, 2, 3], "nama": list("abc")}).to_csv(tmp_path / "satu.csv", index=False)
    pd.DataFrame({"x": [1, 2, 3], "y": [5, 5, 5]}).to_csv(tmp_path / "tetap.csv", index=False)
    assert list(kr.muat_berkas_korelasi(tmp_path)) == ["dua.csv"]


def test_contoh_bisa_dihitung_dari_berkas_asli():
    df = kr.muat_berkas_korelasi()[kr.BERKAS_CONTOH]
    assert set(kr.CONTOH) <= set(kr.kolom_angka(df))
    k = kr.korelasi(df, *kr.CONTOH)
    assert k.jumlah >= kr.SEDIKIT and -1 <= k.spearman <= 1


def test_cli_contoh_satu_berkas_dan_dua_kolom(capsys):
    assert kr.main([]) == 0
    contoh = capsys.readouterr().out
    assert contoh.startswith(f"{kr.JUDUL} {kr.BERKAS_CONTOH}") and "Spearman" in contoh
    assert kr.main([f"data/{kr.BERKAS_CONTOH}", *kr.CONTOH]) == 0
    assert capsys.readouterr().out == contoh
    assert kr.main([kr.BERKAS_CONTOH]) == 0
    assert "kekuatan" in capsys.readouterr().out


def test_cli_gagal_dengan_pesan_jelas(capsys):
    assert kr.main(["tidak_ada.csv"]) == 1
    assert "tidak bisa dibaca" in capsys.readouterr().err
    assert kr.main([kr.BERKAS_CONTOH, "satu_kolom"]) == 1
    assert "Pakai:" in capsys.readouterr().err
    assert kr.main([kr.BERKAS_CONTOH, kr.CONTOH[0], "kolom_hantu"]) == 1
    assert "kolom_hantu" in capsys.readouterr().err


def test_garis_tren_melewati_titik_yang_lurus():
    df = pd.DataFrame({"x": [0, 1, 2, 4], "y": [1, 3, 5, 9]})
    tren_x, tren_y = kr.garis_tren(df, "x", "y")
    assert tren_x == [0.0, 4.0]
    assert tren_y == pytest.approx([1.0, 9.0])


def test_grafik_pencar_dan_garis_tren(tabel):
    fig = kr.grafik(tabel, kr.korelasi(tabel, "a", "kuadrat"), template="plotly_white")
    assert [t.mode for t in fig.data] == ["markers", "lines"]
    assert list(fig.data[0].x) == [1, 2, 3, 4, 5], "baris yang tidak lengkap tidak digambar"
    assert fig.layout.title.text == "kuadrat menurut a (Spearman +1,00)"


def test_grafik_data_besar_digambar_sebagai_sampel_tetap(monkeypatch):
    monkeypatch.setattr(kr, "MAKS_TITIK", 50)
    df = pd.DataFrame({"x": range(200), "y": range(0, 400, 2)})
    k = kr.korelasi(df, "x", "y")
    fig, ulang = kr.grafik(df, k), kr.grafik(df, k)
    assert len(fig.data[0].x) == 50 and list(fig.data[0].x) == list(ulang.data[0].x)
    assert list(fig.data[1].x) == [0.0, 199.0], "garis tren tetap dari semua baris"
    assert "50 titik acak dari 200 baris" in fig.layout.title.text


def test_deskripsi_menyebut_rentang_dan_arah_tren(tabel):
    assert kr.deskripsi(tabel, kr.korelasi(tabel, "a", "turun")) == (
        "Diagram pencar 5 baris: a dari 1 sampai 5, turun dari 2 sampai 10. Garis trennya turun.")
    datar = pd.DataFrame({"x": [1, 2, 3], "y": [1, 2, 1]})
    assert kr.deskripsi(datar, kr.korelasi(datar, "x", "y")).endswith("Garis trennya mendatar.")


def test_csv_pasangan_berisi_angka_mentah(tabel):
    pasangan = kr.semua_pasangan(tabel, ["a", "kuadrat", "turun"])
    hasil = pd.read_csv(io.StringIO(kr.csv_pasangan(pasangan)))
    assert list(hasil.columns) == ["x", "y", "jumlah", "dilewati", "pearson", "spearman"]
    assert hasil["pearson"].tolist() == pytest.approx([k.pearson for k in pasangan])
