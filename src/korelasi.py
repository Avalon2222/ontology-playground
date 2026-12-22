"""Korelasi: seberapa searah dua kolom angka di satu berkas data, lalu pasangan kolom mana yang paling erat.

Dua ukuran selalu ditampilkan berdampingan. Pearson mengukur hubungan garis lurus dan mudah tertarik satu nilai
ekstrem; Spearman memakai peringkat, jadi tahan terhadap nilai ekstrem dan menangkap hubungan yang searah walau tidak
lurus. Kalau keduanya jauh berbeda, itu tanda datanya perlu dilihat dulu sebelum angkanya dikutip. Semua fungsi murni
(tanpa Streamlit) supaya mudah dites; ``app.py`` cukup memanggil :func:`muat_berkas_korelasi` sekali (di-cache) lalu
:func:`korelasi` dan :func:`semua_pasangan` setiap kali pilihannya berubah.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

import pandas as pd

from src.sebaran import nilai_angka

JUDUL = "🔗 Korelasi dua kolom"
#: Paling sedikit pasangan nilai lengkap supaya korelasi dihitung; dua titik selalu menghasilkan 1 atau -1.
MIN_PASANGAN = 3


@dataclass(frozen=True)
class Korelasi:
    """Korelasi satu pasangan kolom, dihitung hanya dari baris yang kedua kolomnya berisi angka."""

    x: str
    y: str
    jumlah: int
    dilewati: int
    pearson: float
    spearman: float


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
