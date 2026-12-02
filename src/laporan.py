"""
laporan.py - Pemeriksaan kualitas data, kamus kolom, dan laporan ringkas di atas ontologi.

cek_integritas() di basis_data hanya memeriksa penunjuk (foreign key). Modul ini melengkapinya dengan
pemeriksaan isi: tanggal terbalik, muatan melebihi DWT, koordinat mustahil, kategori di luar daftar, dan
sebagainya, lalu menyusun laporan yang bisa diunduh. Semua fungsi menerima koneksi SQLite dan tidak
memakai Streamlit supaya bisa diuji.
"""

from __future__ import annotations

import sqlite3

import pandas as pd

from src import basis_data, statistik
from src.basis_data import sql_df
from src.ontologi import TIPE_OBJEK, TIPE_TAUTAN

STATUS_PELAYARAN = ("dijadwalkan", "berlayar", "selesai")


def _tanggal(seri: pd.Series) -> pd.Series:
    return pd.to_datetime(seri.replace("", None), errors="coerce")


def cek_kualitas(kon: sqlite3.Connection, tahun_acuan: int | None = None) -> pd.DataFrame:
    """Pemeriksaan isi data: kolom pemeriksaan, nilai, status ("ok" / "perhatian")."""
    tahun_acuan = tahun_acuan or pd.Timestamp.today().year
    baris: list[tuple[str, str, str]] = []

    def catat(nama: str, nilai: int | str, bermasalah: bool) -> None:
        baris.append((nama, str(nilai), "perhatian" if bermasalah else "ok"))

    tanpa_judul = 0
    for t in TIPE_OBJEK.values():
        df = basis_data.semua_objek(kon, t.id)
        tanpa_judul += int(df[t.kolom_judul].astype(str).str.strip().eq("").sum())
    catat("Objek tanpa nama", tanpa_judul, tanpa_judul > 0)
    ganda = sum(int(sql_df(kon, f"SELECT * FROM {nama}").duplicated().sum()) for nama in basis_data.TABEL_PENGHUBUNG)
    catat("Pasangan ganda di tabel penghubung", ganda, ganda > 0)

    rujukan = basis_data.cek_integritas(kon)
    catat("Penunjuk ke objek yang tidak ada", len(rujukan), bool(rujukan))

    for tabel in ("pelabuhan", "provinsi"):
        df = sql_df(kon, f"SELECT lat, lon FROM {tabel}")
        lat, lon = pd.to_numeric(df["lat"], errors="coerce"), pd.to_numeric(df["lon"], errors="coerce")
        aneh = int(((lat.abs() > 90) | (lon.abs() > 180) | lat.isna() | lon.isna()).sum())
        catat(f"Koordinat {tabel} di luar rentang", aneh, aneh > 0)

    kapal = sql_df(kon, "SELECT id, dwt, tahun_dibangun FROM kapal")
    tahun = pd.to_numeric(kapal["tahun_dibangun"], errors="coerce")
    tahun_aneh = int(((tahun < 1950) | (tahun > tahun_acuan) | tahun.isna()).sum())
    catat("Kapal dengan tahun dibangun tidak wajar", tahun_aneh, tahun_aneh > 0)

    pel = sql_df(kon, "SELECT p.id, p.berangkat, p.tiba, p.muatan, p.status, k.dwt FROM pelayaran p LEFT JOIN kapal k ON k.id = p.kapal_id")
    berangkat, tiba = _tanggal(pel["berangkat"]), _tanggal(pel["tiba"])
    terbalik = int((tiba < berangkat).sum())
    catat("Pelayaran tiba sebelum berangkat", terbalik, terbalik > 0)
    muatan = pd.to_numeric(pel["muatan"], errors="coerce")
    muatan_aneh = int((muatan.isna() | (muatan <= 0)).sum())
    catat("Pelayaran dengan muatan kosong atau ≤ 0", muatan_aneh, muatan_aneh > 0)
    dwt = pd.to_numeric(pel["dwt"], errors="coerce")
    kelebihan = int((muatan > dwt).sum())
    catat("Muatan melebihi DWT kapal", kelebihan, kelebihan > 0)
    status_asing = int((~pel["status"].isin(STATUS_PELAYARAN)).sum())
    catat("Status pelayaran tidak dikenal", status_asing, status_asing > 0)

    ins = sql_df(kon, "SELECT i.tanggal, i.tingkat, i.hari_tertahan, p.berangkat, p.tiba FROM insiden i LEFT JOIN pelayaran p ON p.id = i.pelayaran_id")
    tgl = _tanggal(ins["tanggal"])
    luar = int(((tgl < _tanggal(ins["berangkat"])) | (tgl > _tanggal(ins["tiba"]))).sum())
    catat("Insiden di luar jendela pelayarannya", luar, luar > 0)
    tingkat_asing = int((~ins["tingkat"].isin(statistik.URUTAN_TINGKAT)).sum())
    catat("Tingkat insiden tidak dikenal", tingkat_asing, tingkat_asing > 0)
    tertahan = pd.to_numeric(ins["hari_tertahan"], errors="coerce")
    negatif = int((tertahan < 0).sum())
    catat("Hari tertahan negatif", negatif, negatif > 0)
    return pd.DataFrame(baris, columns=["pemeriksaan", "nilai", "status"])


def kamus_kolom(kon: sqlite3.Connection) -> pd.DataFrame:
    """Kamus kolom semua tipe objek: tabel, kolom, label, tipe properti, persen terisi, dan satu contoh nilai."""
    baris = []
    for t in TIPE_OBJEK.values():
        df = basis_data.semua_objek(kon, t.id)
        for p in t.properti:
            if p.nama not in df.columns:
                continue
            isi = df[p.nama].astype(str).str.strip()
            terisi = isi.ne("") & isi.ne("None") & isi.ne("nan")
            contoh = str(df.loc[terisi, p.nama].iloc[0]) if terisi.any() else ""
            baris.append({"tabel": t.id, "kolom": p.nama, "label": p.label, "tipe": p.tipe,
                          "terisi_persen": round(float(terisi.mean() * 100), 1) if len(df) else 0.0, "contoh": contoh})
    return pd.DataFrame(baris, columns=["tabel", "kolom", "label", "tipe", "terisi_persen", "contoh"])


def ringkasan_tabel(kon: sqlite3.Connection) -> pd.DataFrame:
    """Ukuran setiap tabel: jenis (objek/penghubung), asal data, jumlah baris dan kolom, persen sel kosong."""
    baris = []
    for nama in list(TIPE_OBJEK) + basis_data.TABEL_PENGHUBUNG:
        df = sql_df(kon, f"SELECT * FROM {nama}")
        isi = df.astype(str).apply(lambda s: s.str.strip())
        kosong = float(((isi == "") | (isi == "None") | (isi == "nan")).to_numpy().mean() * 100) if df.size else 0.0
        objek = TIPE_OBJEK.get(nama)
        baris.append({"tabel": nama, "jenis": "objek" if objek else "penghubung", "asal": objek.asal if objek else "-",
                      "baris": len(df), "kolom": len(df.columns), "kosong_persen": round(kosong, 1)})
    return pd.DataFrame(baris, columns=["tabel", "jenis", "asal", "baris", "kolom", "kosong_persen"])


def laporan_markdown(kon: sqlite3.Connection, n_rute: int = 5) -> str:
    """Laporan Markdown: objek per tipe, tautan, rute tersibuk, insiden per tingkat, dan hasil cek kualitas."""
    objek, tautan = basis_data.hitung_objek(kon), basis_data.hitung_tautan(kon)
    baris = ["# Ontology Playground: ringkasan data", "",
             f"**{len(TIPE_OBJEK)} tipe objek** dengan **{sum(objek.values()):,}** objek dan **{len(TIPE_TAUTAN)} tipe tautan** "
             f"dengan **{sum(tautan.values()):,}** tautan.", "",
             "## Objek per tipe", "", "| Tipe | Asal | Objek |", "|---|---|---|"]
    baris += [f"| {t.ikon} {t.label} | {t.asal} | {objek[t.id]:,} |" for t in TIPE_OBJEK.values()]
    baris += ["", "## Tautan per tipe", "", "| Tautan | Dari → ke | Pasangan |", "|---|---|---|"]
    baris += [f"| {l.label} | {TIPE_OBJEK[l.sumber].label} → {TIPE_OBJEK[l.tujuan].label} | {tautan[l.id]:,} |" for l in TIPE_TAUTAN.values()]
    rute = statistik.rute_tersibuk(kon, n=n_rute)
    if not rute.empty:
        baris += ["", "## Rute tersibuk", "", "| Asal | Tujuan | Pelayaran | Muatan |", "|---|---|---|---|"]
        baris += [f"| {r.asal} | {r.tujuan} | {r.pelayaran} | {int(r.muatan):,} |" for r in rute.itertuples()]
    ins = sql_df(kon, "SELECT tingkat, COUNT(*) AS n FROM insiden GROUP BY tingkat")
    if not ins.empty:
        per_tingkat = ins.set_index("tingkat")["n"].reindex(statistik.URUTAN_TINGKAT, fill_value=0)
        baris += ["", "## Insiden per tingkat", "", "| Tingkat | Insiden |", "|---|---|"]
        baris += [f"| {t} | {int(n)} |" for t, n in per_tingkat.items()]
    kualitas = cek_kualitas(kon)
    perhatian = kualitas[kualitas["status"] == "perhatian"]
    baris += ["", "## Kualitas data", ""]
    if perhatian.empty:
        baris.append(f"Semua {len(kualitas)} pemeriksaan lolos.")
    else:
        baris += [f"{len(perhatian)} dari {len(kualitas)} pemeriksaan perlu perhatian:", ""]
        baris += [f"- {p.pemeriksaan}: {p.nilai}" for p in perhatian.itertuples()]
    baris += ["", "_Data provinsi, pelabuhan, komoditas, dan operator pelabuhan nyata; kapal, pelayaran, dan insiden sintetis. "
              "Dibuat dengan Ontology Playground._"]
    return "\n".join(baris)


def teks_bagikan(kon: sqlite3.Connection, batas: int = 280) -> str:
    """Satu paragraf pendek (maks. `batas` karakter) tentang ukuran ontologi dan rute tersibuk, siap ditempel ke media sosial."""
    objek, tautan = basis_data.hitung_objek(kon), basis_data.hitung_tautan(kon)
    teks = (f"Ontology Playground: {len(TIPE_OBJEK)} tipe objek, {sum(objek.values()):,} objek, "
            f"{sum(tautan.values()):,} tautan antar pelabuhan, kapal, komoditas, dan perusahaan.")
    rute = statistik.rute_tersibuk(kon, n=1)
    if not rute.empty:
        r = rute.iloc[0]
        teks += f" Rute tersibuk: {r['asal']} → {r['tujuan']} ({int(r['pelayaran'])} pelayaran)."
    teks += " #ontologi #data"
    if len(teks) > batas:
        teks = teks[: batas - 1].rstrip() + "…"
    return teks
