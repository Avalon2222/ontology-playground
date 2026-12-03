"""Glosarium istilah ontologi dan model data.

APA: daftar istilah yang sering muncul di aplikasi beserta penjelasan singkatnya, plus pencarian yang
tidak peka huruf besar dan aksen. MENGAPA: banyak singkatan teknis di grafik dan tabel; pembaca baru
bisa langsung mencari artinya tanpa meninggalkan aplikasi.
"""
from __future__ import annotations

import unicodedata
from collections.abc import Mapping

GLOSARIUM: dict[str, str] = {
    'Ontologi': (
        'Peta konsep sebuah domain: tipe objek apa saja yang ada, propertinya, dan bagaimana mereka saling terhubung.'
    ),
    'Tipe objek': (
        'Kategori benda di ontologi, misalnya Kapal, Pelabuhan, atau Insiden.'
    ),
    'Objek': (
        'Satu baris data nyata dari sebuah tipe objek, misalnya satu kapal tertentu.'
    ),
    'Properti': (
        'Atribut sebuah objek, misalnya nama, bendera, atau tahun dibuat.'
    ),
    'Link': (
        "Relasi antara dua tipe objek, misalnya kapal 'singgah di' pelabuhan."
    ),
    'Kardinalitas': (
        'Berapa banyak objek di satu sisi link yang bisa terhubung ke sisi lain (satu-ke-banyak, banyak-ke-banyak).'
    ),
    'Aksi': (
        'Operasi yang mengubah data lewat aturan, misalnya menandai kapal untuk dipantau, dan selalu tercatat di log audit.'
    ),
    'Log audit': (
        'Catatan siapa melakukan aksi apa dan kapan.'
    ),
    'Kueri': (
        'Pertanyaan ke data, baik lewat SQL maupun lewat bahasa sehari-hari.'
    ),
    'SQL': (
        'Bahasa standar untuk mengambil data dari tabel basis data.'
    ),
    'SQLite': (
        'Basis data ringan dalam satu berkas yang dipakai aplikasi ini.'
    ),
    'DWT': (
        'Deadweight tonnage, berat muatan maksimum yang bisa dibawa kapal, dalam ton.'
    ),
    'Graf': (
        'Gambar objek sebagai simpul dan link sebagai garis yang menghubungkannya.'
    ),
}


def normalkan(teks: str) -> str:
    """Huruf kecil, tanpa aksen, spasi dirapikan: "  Café " -> "cafe"."""
    teks = unicodedata.normalize("NFKD", str(teks or ""))
    teks = "".join(c for c in teks if not unicodedata.combining(c))
    return " ".join(teks.casefold().split())


def cari_istilah(kueri: str, glosarium: Mapping[str, str] | None = None) -> list[tuple[str, str]]:
    """Istilah yang cocok dengan kueri, sebagai daftar (istilah, penjelasan).

    Cocok di nama istilah didahulukan, lalu cocok di penjelasan; masing-masing urut abjad.
    Kueri kosong mengembalikan seluruh glosarium dalam urutan abjad.
    """
    glosarium = GLOSARIUM if glosarium is None else glosarium
    urut = sorted(glosarium.items(), key=lambda kv: normalkan(kv[0]))
    k = normalkan(kueri)
    if not k:
        return urut
    di_nama = [kv for kv in urut if k in normalkan(kv[0])]
    di_arti = [kv for kv in urut if k not in normalkan(kv[0]) and k in normalkan(kv[1])]
    return di_nama + di_arti


def glosarium_markdown(glosarium: Mapping[str, str] | None = None, judul: str = "Glosarium istilah") -> str:
    """Seluruh glosarium sebagai Markdown (urut abjad), siap diunduh atau ditempel ke catatan."""
    baris = [f"# {judul}", ""]
    for istilah, arti in cari_istilah("", glosarium):
        baris.append(f"- **{istilah}**: {arti}")
    return "\n".join(baris) + "\n"


def istilah_dari_ontologi(tipe_objek: Mapping[str, object]) -> dict[str, str]:
    """Setiap tipe objek di ontologi sebagai entri glosarium: "Kapal (tipe objek)" -> deskripsinya.

    Diambil langsung dari definisi di src/ontologi.py, jadi tipe baru otomatis ikut masuk glosarium.
    """
    hasil: dict[str, str] = {}
    for t in tipe_objek.values():
        arti = " ".join(str(getattr(t, "deskripsi", "") or "").split())
        if not arti:
            continue
        hasil[f"{t.label} (tipe objek)"] = arti if arti.endswith(".") else arti + "."
    return hasil
