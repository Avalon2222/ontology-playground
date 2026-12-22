"""Korelasi: seberapa searah dua kolom angka di satu berkas data, lalu pasangan kolom mana yang paling erat.

Dua ukuran selalu ditampilkan berdampingan. Pearson mengukur hubungan garis lurus dan mudah tertarik satu nilai
ekstrem; Spearman memakai peringkat, jadi tahan terhadap nilai ekstrem dan menangkap hubungan yang searah walau tidak
lurus. Kalau keduanya jauh berbeda, itu tanda datanya perlu dilihat dulu sebelum angkanya dikutip. Semua fungsi murni
(tanpa Streamlit) supaya mudah dites; ``app.py`` cukup memanggil :func:`muat_berkas_korelasi` sekali (di-cache) lalu
:func:`korelasi` dan :func:`semua_pasangan` setiap kali pilihannya berubah.
Dari terminal::

    python -m src.korelasi                              # berkas dan kolom contoh
    python -m src.korelasi data/berkas.csv              # semua pasangan kolom angka di berkas lain
    python -m src.korelasi data/berkas.csv kolom_x kolom_y
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

from src.cuplikan import FOLDER_DATA, daftar_berkas
from src.dua_periode import format_angka, kolom_angka, muat_tabel
from src.sebaran import nilai_angka

JUDUL = "🔗 Korelasi dua kolom"
PENGANTAR = (
    "Pilih satu berkas data dan dua kolom angka untuk melihat seberapa searah nilainya. Pearson mengukur hubungan garis "
    "lurus, Spearman memakai peringkat sehingga tahan terhadap nilai ekstrem. Korelasi tidak membuktikan sebab-akibat: "
    "dua kolom bisa searah hanya karena sama-sama dipengaruhi hal lain, misalnya waktu atau ukuran."
)
TANPA_DATA = "Tidak ada berkas data dengan minimal dua kolom angka."
BERKAS_CONTOH = "kapal.csv"
#: Pasangan kolom contoh di :data:`BERKAS_CONTOH` untuk terminal, README, dan tes.
CONTOH = ("dwt", "panjang_m")
#: Paling sedikit pasangan nilai lengkap supaya korelasi dihitung; dua titik selalu menghasilkan 1 atau -1.
MIN_PASANGAN = 3
#: Di bawah jumlah ini ringkasan memberi peringatan bahwa datanya sedikit.
SEDIKIT = 30
#: Selisih Pearson dan Spearman mulai dari sini disebut di ringkasan.
BEDA_BESAR = 0.2
#: Batas atas (tidak termasuk) nilai mutlak korelasi untuk tiap sebutan; sisanya "sangat kuat".
KEKUATAN = ((0.1, "nyaris tidak ada"), (0.3, "lemah"), (0.6, "sedang"), (0.8, "kuat"))
#: Titik yang digambar paling banyak; korelasinya tetap dihitung dari semua baris.
MAKS_TITIK = 5000


@dataclass(frozen=True)
class Korelasi:
    """Korelasi satu pasangan kolom, dihitung hanya dari baris yang kedua kolomnya berisi angka."""

    x: str
    y: str
    jumlah: int
    dilewati: int
    pearson: float
    spearman: float

    @property
    def label(self) -> str:
        """Nama pasangan untuk pilihan di aplikasi: ``kolom_x × kolom_y``."""
        return f"{self.x} × {self.y}"


def pasangan_lengkap(df: pd.DataFrame, x: str, y: str) -> pd.DataFrame:
    """Kolom ``x`` dan ``y`` sebagai angka, hanya baris yang keduanya terisi. Indeks asal dipertahankan."""
    if x == y:
        raise ValueError("pilih dua kolom yang berbeda")
    return pd.DataFrame({x: nilai_angka(df, x), y: nilai_angka(df, y)}).dropna()


def korelasi(df: pd.DataFrame, x: str, y: str) -> Korelasi:
    """Korelasi Pearson dan Spearman antara dua kolom. Nilai yang sama mendapat peringkat rata-rata.

    ``ValueError`` kalau pasangan lengkapnya kurang dari :data:`MIN_PASANGAN` atau salah satu kolom nilainya sama
    semua, karena korelasinya memang tidak terdefinisi."""
    isi = pasangan_lengkap(df, x, y)
    if len(isi) < MIN_PASANGAN:
        raise ValueError(f"hanya {len(isi)} baris yang kedua kolomnya terisi, minimal {MIN_PASANGAN}")
    for kolom in (x, y):
        if isi[kolom].nunique() < 2:
            raise ValueError(f"nilai {kolom!r} sama semua, korelasinya tidak terdefinisi")
    peringkat = isi.rank()
    return Korelasi(x=x, y=y, jumlah=int(len(isi)), dilewati=int(len(df) - len(isi)),
                    pearson=_pearson(isi[x], isi[y]), spearman=_pearson(peringkat[x], peringkat[y]))


def _pearson(a: pd.Series, b: pd.Series) -> float:
    """Koefisien Pearson, dijepit ke [-1, 1] karena pembulatan bisa menghasilkan 1,0000000000000002."""
    return max(-1.0, min(1.0, float(a.corr(b))))


def semua_pasangan(df: pd.DataFrame, kolom: list[str]) -> list[Korelasi]:
    """Korelasi setiap pasangan di ``kolom``, yang Spearman-nya paling jauh dari nol lebih dulu. Pasangan yang tidak
    bisa dihitung (data kurang atau nilainya sama semua) dilewati."""
    hasil = []
    for x, y in combinations(kolom, 2):
        try:
            hasil.append(korelasi(df, x, y))
        except ValueError:
            continue
    return sorted(hasil, key=lambda k: -abs(k.spearman))


def format_korelasi(nilai: float) -> str:
    """Dua angka di belakang koma bertanda: ``+0,87`` · ``-0,31`` · ``0,00``."""
    bulat = round(nilai, 2)
    return "0,00" if bulat == 0 else f"{bulat:+.2f}".replace(".", ",")


def kekuatan(nilai: float) -> str:
    """Sebutan untuk besar korelasi tanpa melihat tandanya, dari "nyaris tidak ada" sampai "sangat kuat".

    Dibulatkan dulu ke dua desimal supaya sebutannya selalu cocok dengan angka yang tampil."""
    besar = abs(round(nilai, 2))
    return next((nama for batas, nama in KEKUATAN if besar < batas), "sangat kuat")


def teks_ringkasan(k: Korelasi) -> str:
    """Satu kalimat arah dan kekuatan menurut Spearman, lalu peringatan yang relevan saja."""
    sebutan = kekuatan(k.spearman)
    if sebutan == KEKUATAN[0][1]:
        teks = f"Hubungan {k.x} dan {k.y} {sebutan}"
    else:
        arah = "searah" if k.spearman > 0 else "berlawanan arah"
        teks = f"{k.x} dan {k.y} {arah}, hubungannya {sebutan}"
    teks += (f": Spearman {format_korelasi(k.spearman)}, Pearson {format_korelasi(k.pearson)} dari "
             f"{format_angka(k.jumlah)} baris.")
    if abs(k.pearson - k.spearman) >= BEDA_BESAR:
        teks += (" Kedua ukuran jauh berbeda, biasanya karena ada nilai ekstrem atau hubungannya tidak lurus; "
                 "lihat dulu grafiknya.")
    if k.jumlah < SEDIKIT:
        teks += " Datanya sedikit, jadi angkanya mudah berubah."
    if k.dilewati:
        teks += f" {format_angka(k.dilewati)} baris tanpa pasangan nilai lengkap tidak dihitung."
    return teks


def tabel_pasangan(pasangan: list[Korelasi]) -> list[dict]:
    """Baris tabel siap tampil untuk :func:`semua_pasangan`, angkanya sudah diformat gaya Indonesia."""
    return [
        {"kolom x": k.x, "kolom y": k.y, "Spearman": format_korelasi(k.spearman), "Pearson": format_korelasi(k.pearson),
         "kekuatan": kekuatan(k.spearman), "baris": format_angka(k.jumlah)}
        for k in pasangan
    ]


def muat_berkas_korelasi(folder: Path = FOLDER_DATA) -> dict[str, pd.DataFrame]:
    """Berkas data di ``folder`` yang punya minimal satu pasangan kolom angka yang korelasinya bisa dihitung."""
    folder = Path(folder)
    hasil = {}
    for path in daftar_berkas(folder):
        tabel = muat_tabel(path)
        if tabel is not None and semua_pasangan(tabel, kolom_angka(tabel)):
            hasil[path.relative_to(folder).as_posix()] = tabel
    return hasil


def main(argv: list[str] | None = None) -> int:
    """``python -m src.korelasi [berkas [kolom_x kolom_y]]``; tanpa argumen memakai :data:`BERKAS_CONTOH` dan
    :data:`CONTOH`."""
    arg = sys.argv[1:] if argv is None else list(argv)
    if len(arg) not in (0, 1, 3):
        print("Pakai: python -m src.korelasi [berkas [kolom_x kolom_y]]", file=sys.stderr)
        return 1
    berkas = arg[0].removeprefix("data/") if arg else BERKAS_CONTOH
    kolom = tuple(arg[1:]) if arg else CONTOH
    tabel = muat_tabel(FOLDER_DATA / berkas)
    if tabel is None:
        print(f"Gagal: berkas {berkas!r} tidak bisa dibaca sebagai tabel", file=sys.stderr)
        return 1
    print(f"{JUDUL} {berkas}")
    if kolom:
        try:
            print(teks_ringkasan(korelasi(tabel, *kolom)))
        except ValueError as e:
            print(f"Gagal: {e}", file=sys.stderr)
            return 1
        return 0
    pasangan = semua_pasangan(tabel, kolom_angka(tabel))
    if not pasangan:
        print("Tidak ada pasangan kolom angka yang bisa dihitung korelasinya.")
        return 0
    print(pd.DataFrame(tabel_pasangan(pasangan)).to_string(index=False))
    return 0


def garis_tren(isi: pd.DataFrame, x: str, y: str) -> tuple[list[float], list[float]]:
    """Dua ujung garis kuadrat terkecil ``y`` terhadap ``x`` di rentang datanya."""
    kemiringan = float(isi[x].cov(isi[y]) / isi[x].var())
    ujung = [float(isi[x].min()), float(isi[x].max())]
    return ujung, [float(isi[y].mean()) + kemiringan * (u - float(isi[x].mean())) for u in ujung]


def grafik(df: pd.DataFrame, k: Korelasi, template: str | None = None) -> go.Figure:
    """Diagram pencar dengan garis tren. Lebih dari :data:`MAKS_TITIK` baris digambar sebagai sampel acak yang tetap,
    sedangkan garis tren selalu dihitung dari semua baris."""
    isi = pasangan_lengkap(df, k.x, k.y)
    titik = isi.sample(MAKS_TITIK, random_state=0).sort_index() if len(isi) > MAKS_TITIK else isi
    fig = go.Figure(go.Scatter(
        x=titik[k.x], y=titik[k.y], mode="markers", name="baris data",
        marker={"color": "#5B9BD5", "size": 7, "opacity": 0.6},
        hovertemplate=f"{k.x}: %{{x}}<br>{k.y}: %{{y}}<extra></extra>",
    ))
    tren_x, tren_y = garis_tren(isi, k.x, k.y)
    fig.add_trace(go.Scatter(x=tren_x, y=tren_y, mode="lines", name="garis tren", hoverinfo="skip",
                             line={"color": "#F39C12", "width": 2, "dash": "dash"}))
    judul = f"{k.y} menurut {k.x} (Spearman {format_korelasi(k.spearman)})"
    if len(titik) < len(isi):
        judul += f"<br><sup>{format_angka(len(titik))} titik acak dari {format_angka(len(isi))} baris</sup>"
    fig.update_layout(title=judul, xaxis_title=k.x, yaxis_title=k.y, height=420,
                      legend={"orientation": "h", "yanchor": "bottom", "y": 1.0, "xanchor": "right", "x": 1},
                      margin={"l": 10, "r": 10, "t": 90, "b": 36})
    if template:
        fig.update_layout(template=template)
    return fig


def deskripsi(df: pd.DataFrame, k: Korelasi) -> str:
    """Isi diagram pencar dalam kalimat untuk pembaca layar: banyaknya baris, rentang tiap kolom, dan arah garis tren."""
    isi = pasangan_lengkap(df, k.x, k.y)
    rentang = [f"{n} dari {format_angka(isi[n].min())} sampai {format_angka(isi[n].max())}" for n in (k.x, k.y)]
    arah = "mendatar" if round(k.pearson, 2) == 0 else "naik" if k.pearson > 0 else "turun"
    return f"Diagram pencar {format_angka(k.jumlah)} baris: {rentang[0]}, {rentang[1]}. Garis trennya {arah}."


def csv_pasangan(pasangan: list[Korelasi]) -> str:
    """Semua pasangan sebagai CSV dengan angka mentah (titik desimal), urutannya sama dengan ``pasangan``."""
    kolom = ["x", "y", "jumlah", "dilewati", "pearson", "spearman"]
    return pd.DataFrame([[getattr(k, n) for n in kolom] for k in pasangan], columns=kolom).to_csv(index=False)


if __name__ == "__main__":
    raise SystemExit(main())
