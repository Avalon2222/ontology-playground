"""
app.py - Ontology Playground
============================
Jalankan dengan:   streamlit run app.py

Alur besar file ini (baca dari atas ke bawah):
  1. Import + konfigurasi halaman
  2. Muat basis data SQLite dari data/*.csv (src/basis_data.py), sekali per proses
  3. State sesi: objek yang sedang dibuka, riwayat navigasi, percakapan, jejak audit aksi
  4. Sidebar: learning mode, daftar pantau, jejak audit
  5. Tab: Ontology -> Objects -> Graph -> Ask -> SQL -> Data & Sources -> How it works

Semua logika yang bisa diuji ada di src/ (ontologi, basis_data, kueri, graf, aksi); file ini hanya menyusun UI.
Istilah: "tipe objek" = object type, "tautan" = link type, "himpunan objek" = object set, "aksi" = action.
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import (
    aksesibel, aksi, basis_data, cuplikan, dua_periode, ekspor_excel, gabung_berkas, glosarium, graf,
    halaman_cetak, kamus_data, kesegaran, klasemen, konsentrasi, korelasi, kueri, laporan, mulai_cepat,
    ontologi, paket_data, panduan, pencarian, penyaring, sebaran, sitasi, statistik, tabel_silang, tautan,
    tren_periode,
)
from src.ontologi import TIPE_OBJEK, TIPE_TAUTAN

# ----------------------------------------------------------------------------
# 0. KONFIGURASI HALAMAN
# ----------------------------------------------------------------------------
@st.cache_data(show_spinner="Memuat semua berkas data…")
def muat_tabel_pencarian():
    """Semua berkas tabel di data/ sebagai teks, dimuat sekali untuk kotak 🔍 Cari di semua data."""
    return pencarian.muat_semua()


@st.cache_data(show_spinner="Memuat berkas data berwaktu…")
def muat_tabel_periode():
    """Berkas data yang punya kolom waktu, dimuat sekali untuk 📆 Bandingkan dua periode dan 📈 Tren per periode."""
    return dua_periode.muat_berkas_waktu()

@st.cache_data(show_spinner="Memuat berkas data berkategori…")
def muat_tabel_klasemen():
    """Berkas data yang punya kolom kategori, dimuat sekali untuk 🏆 Klasemen."""
    return klasemen.muat_berkas_kategori()


@st.cache_data(show_spinner="Memuat berkas data untuk disaring…")
def muat_tabel_penyaring():
    """Berkas data yang punya kolom yang bisa disaring, dimuat sekali untuk 🎛️ Saring tabel per kolom."""
    return penyaring.muat_berkas_tabel()

@st.cache_data(show_spinner="Memuat berkas data untuk tabel silang…")
def muat_tabel_silang():
    """Berkas data yang punya minimal dua sumbu kategori, dimuat sekali untuk 🧮 Tabel silang."""
    return tabel_silang.muat_berkas_silang()


@st.cache_data(show_spinner="Memuat berkas data untuk korelasi…")
def muat_tabel_korelasi():
    """Berkas data yang punya pasangan kolom angka, dimuat sekali untuk 🔗 Korelasi dua kolom."""
    return korelasi.muat_berkas_korelasi()


@st.cache_data(show_spinner="Memuat berkas data untuk sebaran…")
def muat_tabel_sebaran():
    """Berkas data yang punya kolom angka, dimuat sekali untuk 📐 Sebaran & pencilan."""
    return sebaran.muat_berkas_sebaran()


@st.cache_data(show_spinner="Menyiapkan paket data…")
def muat_paket_data(tanda: tuple) -> tuple[list, bytes]:
    """Daftar isi + ZIP paket data; dihitung ulang hanya kalau ``paket_data.tanda_isi()`` berubah."""
    isi = paket_data.daftar_isi()
    return isi, paket_data.buat_zip(isi)


@st.cache_data(show_spinner="Memuat berkas data…")
def muat_tabel_cetak(tanda: tuple) -> dict[str, pd.DataFrame]:
    """Semua berkas tabel di data/ untuk 🖨️ Halaman cetak dan 🧩 Gabung; ``tanda`` berubah begitu isi foldernya berubah."""
    return ekspor_excel.muat_tabel_semua()


@st.cache_data(show_spinner="Mencari kolom yang cocok…", max_entries=50)
def saran_kunci_gabung(tanda: tuple, utama: str, pelengkap: str) -> list:
    """Pasangan kolom yang isinya cocok di dua berkas, untuk 🧩 Gabung dua berkas."""
    tabel = muat_tabel_cetak(tanda)
    return gabung_berkas.saran_kunci(tabel[utama], tabel[pelengkap])


@st.cache_data(show_spinner="Menggabungkan berkas…", max_entries=10)
def susun_gabungan(tanda: tuple, utama: str, pelengkap: str, kolom_utama: str, kolom_pelengkap: str, cara: str) -> tuple:
    """Hasil gabungan dua berkas beserta CSV-nya, supaya tidak dihitung ulang di setiap klik."""
    tabel = muat_tabel_cetak(tanda)
    hasil = gabung_berkas.gabung(tabel[utama], tabel[pelengkap], kolom_utama, kolom_pelengkap, cara, pelengkap)
    return hasil, gabung_berkas.csv_gabungan(hasil)


@st.cache_data(show_spinner="Menyusun halaman cetak…", max_entries=20)
def susun_halaman_cetak(tanda: tuple, berkas: str, kolom: tuple[str, ...], baris: int, tanggal) -> str:
    """HTML halaman cetak; disimpan supaya ringkasan kolomnya tidak dihitung ulang di setiap klik."""
    return halaman_cetak.buat_html(berkas, muat_tabel_cetak(tanda)[berkas], list(kolom), baris, tanggal)


@st.cache_data(show_spinner="Menyusun buku kerja Excel…")
def muat_ekspor_excel(tanda: tuple) -> tuple[list, bytes]:
    """Daftar isi + buku kerja Excel semua tabel; dihitung ulang hanya kalau ``paket_data.tanda_isi()`` berubah."""
    tabel = ekspor_excel.muat_tabel_semua()
    return ekspor_excel.daftar_isi(tabel), ekspor_excel.buat_excel(tabel)


@st.cache_data(show_spinner="Menyusun kamus data…")
def muat_kamus_data():
    """Ringkasan setiap kolom di semua berkas data, dibuat sekali untuk 📒 Kamus data."""
    return kamus_data.buat_kamus()


st.set_page_config(page_title="Ontology Playground", page_icon="🧩", layout="wide")

TEMPLATE = "plotly_dark"
WARNA_UTAMA = "#fbbf24"
DISCLAIMER = (
    "ℹ️ Provinsi, pelabuhan, komoditas, provinsi penghasil, dan operator pelabuhan adalah data publik yang nyata. "
    "Perusahaan swasta, kapal, pelayaran, dan insiden **disintesis** dengan pola yang realistis (lihat `scripts/bangun_data.py`) "
    "dan tidak menggambarkan entitas yang sungguh ada. Proyek ini demo konsep ontologi untuk belajar dan portofolio pribadi, "
    "bukan sistem operasional dan tidak berafiliasi dengan Palantir atau instansi mana pun."
)


def rapikan(fig: go.Figure, tinggi: int = 380) -> go.Figure:
    """Gaya seragam untuk grafik Plotly: latar transparan, grid tipis."""
    fig.update_layout(template=TEMPLATE, height=tinggi, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin=dict(l=10, r=20, t=50, b=10), title=dict(y=0.98, yanchor="top", x=0, xanchor="left", font=dict(size=15)),
                      legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0, title=None),
                      font=dict(family="system-ui, -apple-system, Segoe UI, sans-serif"))
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(gridcolor="#243044", zeroline=False)
    return fig


def angka(n) -> str:
    """1234 -> '1.234' (format Indonesia)."""
    if isinstance(n, float) and not n.is_integer():
        return f"{n:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{int(n):,}".replace(",", ".")


# ----------------------------------------------------------------------------
# 1. MUAT DATA (CSV -> SQLite in-memory, sekali per proses)
# ----------------------------------------------------------------------------
@st.cache_resource(show_spinner="Membangun basis data ontologi...")
def muat():
    kon = basis_data.buat_koneksi()
    return kon, basis_data.hitung_objek(kon), basis_data.hitung_tautan(kon)


kon, JUMLAH_OBJEK, JUMLAH_TAUTAN = muat()
TOTAL_OBJEK, TOTAL_TAUTAN = sum(JUMLAH_OBJEK.values()), sum(JUMLAH_TAUTAN.values())

# ----------------------------------------------------------------------------
# 2. STATE SESI
# ----------------------------------------------------------------------------
# APA: objek awal bisa dibuka langsung dari URL (?objek=kapal:KPL-057), sekali per sesi. MENGAPA: satu objek bisa
# dibagikan lewat tautan. Objek yang tidak ada di basis data diabaikan.
if "objek" not in st.session_state:
    objek_url = tautan.baca_objek(st.query_params.to_dict(), "objek", list(TIPE_OBJEK))
    data_url = basis_data.ambil_objek(kon, *objek_url) if objek_url else None
    if data_url:
        st.session_state["objek"] = (objek_url[0], str(data_url["id"]))
        st.session_state["tipe_jelajah"] = objek_url[0]
st.session_state.setdefault("objek", ("pelabuhan", "IDBPN"))   # (tipe, id) yang sedang dibuka
st.session_state.setdefault("riwayat", [])                      # breadcrumb navigasi
st.session_state.setdefault("audit", [])                        # jejak aksi (src/aksi.py)
st.session_state.setdefault("chat", [])                         # [(peran, isi)]
st.session_state.setdefault("konteks_chat", [])                 # entitas pertanyaan terakhir, untuk "kapal itu"
st.session_state.setdefault("graf_akar", None)                  # (tipe, id) akar graf
st.session_state.setdefault("tipe_jelajah", "pelabuhan")
st.session_state.setdefault("pertanyaan_tertunda", None)


def buka_objek(tipe: str, id_objek: str) -> None:
    """Pindah ke objek lain (pivot). Riwayat disimpan untuk breadcrumb."""
    if st.session_state["objek"] != (tipe, id_objek):
        st.session_state["riwayat"] = (st.session_state["riwayat"] + [st.session_state["objek"]])[-8:]
    st.session_state["objek"] = (tipe, id_objek)
    st.session_state["tipe_jelajah"] = tipe


def judul(tipe: str, id_objek: str) -> str:
    return basis_data.judul_objek(kon, tipe, id_objek)


# ----------------------------------------------------------------------------
# 3. SIDEBAR
# ----------------------------------------------------------------------------
with st.sidebar:
    st.title("🧩 Ontology Playground")
    st.caption("Objek, tautan, dan pertanyaan: cara kerja ontologi ala Palantir Foundry, dicoba pada data perdagangan laut Indonesia.")
    mode_belajar = st.toggle("🎓 Learning mode", value=False,
                             help="Tampilkan penjelasan konsep, istilah Foundry, dan potongan kode di setiap tab.")
    st.subheader("Ontologi ini")
    for t in TIPE_OBJEK.values():
        st.caption(f"{t.ikon} **{t.label}** · {angka(JUMLAH_OBJEK[t.id])} objek")
    st.caption(f"🔗 **{len(TIPE_TAUTAN)} tipe tautan** · {angka(TOTAL_TAUTAN)} tautan")

    pantau = aksi.daftar_pantau(st.session_state["audit"])
    with st.expander(f"👁️ Daftar pantau ({len(pantau)})", expanded=bool(pantau)):
        if not pantau:
            st.caption("Belum ada kapal yang ditandai. Buka sebuah kapal di tab *Objects* lalu jalankan aksi *Tandai untuk pemeriksaan*.")
        elif len(pantau) > 1 and st.toggle("Urutkan menurut prioritas", value=True, key="pantau_prioritas"):
            pantau = aksi.urut_prioritas(pantau)
        for c in pantau:
            kol1, kol2 = st.columns([4, 1])
            kol1.markdown(f"🚢 **{c.judul}** · prioritas {c.parameter.get('prioritas')}  \n_{c.parameter.get('alasan')}_")
            if kol2.button("Buka", key=f"pantau_{c.id_objek}"):
                buka_objek("kapal", c.id_objek)
                st.rerun()
    with st.expander(f"🧾 Jejak audit ({len(st.session_state['audit'])})"):
        if not st.session_state["audit"]:
            st.caption("Setiap aksi yang dijalankan tercatat di sini: waktu, aksi, objek, parameter.")
        else:
            st.download_button("⬇️ Unduh jejak audit (CSV)", aksi.audit_ke_csv(st.session_state["audit"]),
                               "jejak_audit.csv", "text/csv", key="unduh_audit", width="stretch")
            st.caption(" · ".join(f"**{label}** {n}× ({o} objek)" for label, n, o in aksi.ringkas_audit(st.session_state["audit"])))
        for c in reversed(st.session_state["audit"][-20:]):
            st.caption(f"{c.waktu:%H:%M:%S} · **{aksi.DEFINISI_AKSI[c.aksi].label}** → {TIPE_OBJEK[c.tipe].ikon} {c.judul} · "
                       + ", ".join(f"{k}={v}" for k, v in c.parameter.items()))
    st.caption("Data: `data/*.csv` dibangun oleh `scripts/bangun_data.py` (seed tetap). Lihat tab *Data & Sources*.")

# ----------------------------------------------------------------------------
# 4. JUDUL + ANGKA RINGKASAN
# ----------------------------------------------------------------------------
st.title("🧩 Ontology Playground")
st.markdown(
    "**Connect everything. Then ask it anything.** Demo konsep *ontology* ala Palantir Foundry pada data perdagangan laut Indonesia: "
    "pelabuhan, kapal, komoditas, perusahaan, provinsi, pelayaran, dan insiden saling terhubung lewat tautan bernama, bisa dijelajahi "
    "sebagai objek, digambar sebagai graf, dan ditanyai dengan bahasa sehari-hari."
)
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Tipe objek", len(TIPE_OBJEK), help="Object type: Provinsi, Perusahaan, Komoditas, Pelabuhan, Kapal, Pelayaran, Insiden")
k2.metric("Tipe tautan", len(TIPE_TAUTAN), help="Link type: relasi bernama antar dua tipe objek, misalnya Kapal —dimiliki oleh→ Perusahaan")
k3.metric("Objek", angka(TOTAL_OBJEK), help="Jumlah baris di semua tabel objek")
k4.metric("Tautan", angka(TOTAL_TAUTAN), help="Jumlah pasangan objek yang terhubung")
k5.metric("Aksi tersedia", len(aksi.DEFINISI_AKSI), help="Action: perubahan terkendali pada objek yang tercatat di jejak audit")
st.caption(DISCLAIMER)

# ----------------------------------------------------------------------------
# 5. KOMPONEN BERSAMA: tabel objek dan kartu objek
# ----------------------------------------------------------------------------
KOLOM_SEMBUNYI = {"alias", "lat", "lon", "deskripsi"}


def kolom_tampil(tipe: str, df: pd.DataFrame) -> pd.DataFrame:
    """Pilih kolom yang enak dibaca: judul dahulu, lalu properti; kolom penunjuk (…_id) diganti nama objeknya."""
    t = TIPE_OBJEK[tipe]
    hasil = pd.DataFrame(index=df.index)
    urutan = [t.kolom_judul] + [p.nama for p in t.properti if p.nama not in (t.kolom_judul, "id") and p.nama not in KOLOM_SEMBUNYI]
    if t.kolom_judul != "id":
        urutan.append("id")
    for k in urutan:
        if k in df.columns:
            hasil[t.properti_dict()[k].label if k in t.properti_dict() else k] = df[k]
    for l in TIPE_TAUTAN.values():
        if l.tabel == tipe and l.kolom_tujuan in df.columns and l.kolom_tujuan != "id":
            peta = basis_data.semua_objek(kon, l.tujuan).set_index("id")[TIPE_OBJEK[l.tujuan].kolom_judul].to_dict()
            hasil[l.label.capitalize()] = df[l.kolom_tujuan].map(lambda x: peta.get(x, x) if x else "")
    for k in df.columns:
        if k not in hasil.columns and k not in t.properti_dict() and not k.endswith("_id") and k not in KOLOM_SEMBUNYI:
            hasil[k] = df[k]
    return hasil


def tabel_objek(tipe: str, df: pd.DataFrame, key: str, tinggi: int = 360) -> str | None:
    """Tabel objek yang bisa diklik; mengembalikan id baris yang dipilih."""
    if df.empty:
        st.info("Tidak ada objek yang cocok.")
        return None
    tampil = kolom_tampil(tipe, df).reset_index(drop=True)
    ev = st.dataframe(tampil, hide_index=True, width="stretch", height=tinggi, on_select="rerun",
                      selection_mode="single-row", key=key)
    baris = ev.selection.rows if ev and ev.selection else []
    return str(df.iloc[baris[0]]["id"]) if baris else None


def kartu_objek(tipe: str, id_objek: str, key: str, dengan_aksi: bool = True, ringkas: bool = False) -> None:
    """Halaman objek ala Foundry Object View: properti, tautan per tipe, aksi, catatan."""
    t = TIPE_OBJEK[tipe]
    o = basis_data.ambil_objek(kon, tipe, id_objek)
    if o is None:
        st.warning("Objek tidak ditemukan.")
        return
    st.markdown(f"### {t.ikon} {judul(tipe, id_objek)}")
    st.caption(f"{t.label} · `{id_objek}`" + (" · data sintetis" if t.asal == "sintetis" else ""))
    kol_prop, kol_tautan = st.columns([1, 1.3]) if not ringkas else (st.container(), st.container())
    with kol_prop:
        st.markdown("**Properti**")
        baris = []
        for p in t.properti:
            if p.nama == "id" or p.nama not in o or str(o[p.nama]) in ("", "nan", "None"):
                continue
            nilai = o[p.nama]
            if isinstance(nilai, float) and nilai.is_integer():
                nilai = int(nilai)
            if p.tipe == "angka" and isinstance(nilai, (int, float)):
                nilai = f"{angka(nilai)} {p.satuan}".strip()
            baris.append({"Properti": p.label, "Nilai": str(nilai)})
        st.dataframe(pd.DataFrame(baris), hide_index=True, width="stretch", height=min(420, 38 + 35 * len(baris)))
        if "lat" in o and "lon" in o and str(o["lat"]) not in ("", "nan"):
            peta = pd.DataFrame({"lat": [float(o["lat"])], "lon": [float(o["lon"])]})
            st.map(peta, zoom=4, height=180, size=60000, color="#fbbf24")
        catatan = [c for c in aksi.riwayat_objek(st.session_state["audit"], tipe, id_objek)]
        if catatan:
            st.markdown("**Riwayat aksi pada objek ini**")
            for c in catatan:
                st.caption(f"{c.waktu:%H:%M} · {aksi.DEFINISI_AKSI[c.aksi].label} · " + "; ".join(f"{k}: {v}" for k, v in c.parameter.items()))
    with kol_tautan:
        st.markdown("**Tautan**")
        semua = basis_data.tetangga(kon, tipe, id_objek)
        if not any(len(df) for _, _, df in semua):
            st.caption("Objek ini belum punya tautan.")
        for l, tujuan, df in semua:
            if df.empty:
                continue
            tt = TIPE_OBJEK[tujuan]
            with st.expander(f"{l.label} → {tt.ikon} {tt.label} ({len(df)})", expanded=len(df) <= 6 and not ringkas):
                for _, r in df.head(12).iterrows():
                    c1, c2 = st.columns([5, 1])
                    teks = str(r[tt.kolom_judul])
                    if tujuan == "pelayaran":
                        teks = f"{r['id']} · {r['berangkat']} · {r['status']} · {angka(r['muatan'])} ton"
                    elif tujuan == "insiden":
                        teks = f"{r['id']} · {r['tanggal']} · {r['jenis']} ({r['tingkat']})"
                    elif tujuan == "kapal":
                        teks = f"{r['nama']} · {r['jenis']} · {r['bendera']}"
                    elif tujuan == "pelabuhan":
                        teks = f"{r['nama']} · {r['negara']}"
                    c1.markdown(teks)
                    if c2.button("→", key=f"{key}_{l.id}_{tujuan}_{r['id']}", help=f"Buka {tt.label} ini"):
                        buka_objek(tujuan, str(r["id"]))
                        st.rerun()
                if len(df) > 12:
                    st.caption(f"… {len(df) - 12} lainnya. Lihat semuanya lewat tab *Graph* atau *Ask*.")
    if dengan_aksi:
        pilihan_aksi = aksi.aksi_untuk(tipe)
        if pilihan_aksi:
            with st.expander("⚡ Aksi (Action)", expanded=False):
                a = st.selectbox("Pilih aksi", pilihan_aksi, format_func=lambda x: x.label, key=f"{key}_aksi")
                st.caption(a.deskripsi)
                nilai = {}
                for nama, label, opsi in a.parameter:
                    if opsi:
                        nilai[nama] = st.selectbox(label, opsi, key=f"{key}_{a.id}_{nama}")
                    else:
                        nilai[nama] = st.text_input(label, key=f"{key}_{a.id}_{nama}", placeholder="wajib diisi")
                if st.button(f"Jalankan: {a.label}", key=f"{key}_{a.id}_jalankan", type="primary"):
                    try:
                        aksi.jalankan(st.session_state["audit"], a.id, tipe, id_objek, judul(tipe, id_objek), nilai)
                        st.success("Aksi tercatat di jejak audit (sidebar).")
                        st.rerun()
                    except ValueError as e:
                        st.error(str(e))


def belajar(teks: str) -> None:
    """Expander learning mode, hanya tampil saat toggle aktif."""
    if mode_belajar:
        with st.expander("🎓 Learning mode: apa yang terjadi di sini?", expanded=True):
            st.markdown(teks)


# APA: tanggal terakhir tiap dataset + umurnya, ringkasannya tampil di sidebar.
# MENGAPA: pembaca langsung tahu seberapa baru data yang dilihat, dan pipeline pembaruan
# yang macet cepat terlihat.
KESEGARAN = [
    kesegaran.ringkas_dataset("Pelayaran (data contoh)", basis_data.semua_objek(kon, "pelayaran")["berangkat"], "statis"),
    kesegaran.ringkas_dataset("Insiden (data contoh)", basis_data.semua_objek(kon, "insiden")["tanggal"], "statis"),
]
st.sidebar.caption(kesegaran.teks_lencana(KESEGARAN[0]))
tampil_tips = st.sidebar.toggle("💡 Tips per tab", value=True,
                                 help="Satu tips singkat di atas setiap tab, berganti setiap hari.")


def tampilkan_tip(label: str) -> None:
    """Satu tips singkat di atas tab, berganti setiap hari (lihat src/panduan.py)."""
    tip = panduan.tip_hari_ini(label) if tampil_tips else None
    if tip:
        st.caption(panduan.teks_tip(tip))


# ----------------------------------------------------------------------------
# 6. TAB
# ----------------------------------------------------------------------------
LABEL_TAB = ["🧭 Ontology", "🔎 Objects", "🕸️ Graph", "💬 Ask", "🧪 SQL", "📋 Data & Sources", "🛠️ How it works"]
# APA: tiga langkah pertama untuk pengunjung baru (lihat src/mulai_cepat.py). MENGAPA: aplikasi ini punya
# banyak tab; pengunjung yang baru datang langsung tahu harus mulai dari mana.
with st.expander(mulai_cepat.JUDUL, expanded=False):
    st.markdown(mulai_cepat.teks_mulai(LABEL_TAB))
tab_onto, tab_objek, tab_graf, tab_tanya, tab_sql, tab_data, tab_cara = st.tabs(LABEL_TAB)

# ---- 6.1 ONTOLOGY ------------------------------------------------------------
with tab_onto:
    tampilkan_tip(LABEL_TAB[0])
    st.subheader("Skema ontologi")
    st.caption("Kotak = tipe objek (object type), panah = tipe tautan (link type). Setiap tabel di SQLite diberi makna di `src/ontologi.py`.")
    kol_a, kol_b = st.columns([2.2, 1])
    with kol_a:
        st.graphviz_chart(ontologi.dot_skema(JUMLAH_OBJEK), width="stretch")
    with kol_b:
        st.markdown("**Tipe objek**")
        df_tipe = pd.DataFrame([{"Tipe": f"{t.ikon} {t.label}", "Objek": JUMLAH_OBJEK[t.id], "Properti": len(t.properti),
                                 "Tautan": len(ontologi.tautan_tipe(t.id)), "Asal data": t.asal} for t in TIPE_OBJEK.values()])
        st.dataframe(df_tipe, hide_index=True, width="stretch", height=290)
    st.markdown("**Tipe tautan**")
    df_tautan = pd.DataFrame([{"Tautan": l.label, "Dari": f"{TIPE_OBJEK[l.sumber].ikon} {TIPE_OBJEK[l.sumber].label}",
                               "Ke": f"{TIPE_OBJEK[l.tujuan].ikon} {TIPE_OBJEK[l.tujuan].label}", "Dibaca balik": l.label_balik,
                               "Kardinalitas": l.kardinalitas, "Jumlah": JUMLAH_TAUTAN[l.id],
                               "Disimpan di": f"{l.tabel}.{l.kolom_tujuan if l.kolom_sumber == 'id' else l.kolom_sumber + '/' + l.kolom_tujuan}"}
                              for l in TIPE_TAUTAN.values()])
    st.dataframe(df_tautan, hide_index=True, width="stretch", height=560)
    with st.expander("Properti tiap tipe objek"):
        pilih = st.selectbox("Tipe objek", list(TIPE_OBJEK), format_func=lambda x: f"{TIPE_OBJEK[x].ikon} {TIPE_OBJEK[x].label}")
        t = TIPE_OBJEK[pilih]
        st.caption(t.deskripsi)
        st.dataframe(pd.DataFrame([{"Properti": p.nama, "Label": p.label, "Tipe": p.tipe, "Satuan": p.satuan, "Keterangan": p.deskripsi}
                                   for p in t.properti]), hide_index=True, width="stretch")
    belajar(
        "**Ontologi** di dunia Palantir Foundry adalah lapisan semantik di atas data mentah: tabel `kapal` menjadi *object type* Kapal, "
        "kolomnya menjadi *property*, dan kolom `pemilik_id` yang menunjuk tabel `perusahaan` menjadi *link type* "
        "\"Kapal dimiliki oleh Perusahaan\". Keuntungannya: semua fitur lain (penjelajah objek, graf, mesin tanya-jawab, aksi) "
        "cukup membaca definisi ini dan tidak perlu tahu nama tabel.\n\n"
        "Di repo ini definisinya ada di `src/ontologi.py`:\n"
        "```python\n"
        "TipeTautan(\"kapal_dimiliki_oleh\", \"dimiliki oleh\", \"memiliki kapal\",\n"
        "           sumber=\"kapal\", tujuan=\"perusahaan\",\n"
        "           tabel=\"kapal\", kolom_sumber=\"id\", kolom_tujuan=\"pemilik_id\")\n"
        "```\n"
        "Tautan N:N (komoditas diproduksi di provinsi) memakai tabel penghubung `komoditas_provinsi`; polanya sama, hanya `tabel`-nya berbeda. "
        "Diagram di atas digambar langsung dari definisi itu dengan Graphviz (`ontologi.dot_skema`)."
    )

# ---- 6.2 OBJECTS -------------------------------------------------------------
with tab_objek:
    tampilkan_tip(LABEL_TAB[1])
    kol_kiri, kol_kanan = st.columns([1, 1.45])
    with kol_kiri:
        st.subheader("Jelajah objek")
        tipe_pilih = st.segmented_control("Tipe objek", list(TIPE_OBJEK), format_func=lambda x: f"{TIPE_OBJEK[x].ikon} {TIPE_OBJEK[x].label}",
                                          default=st.session_state["tipe_jelajah"], key="seg_tipe") or st.session_state["tipe_jelajah"]
        st.session_state["tipe_jelajah"] = tipe_pilih
        t = TIPE_OBJEK[tipe_pilih]
        cari = st.text_input("Cari nama / alias / id", key=f"cari_{tipe_pilih}", placeholder="misalnya Priok, Kaltim, nikel, KPL-057")
        filter_kat: dict[str, list[str]] = {}
        kat = t.kategori()[:3]
        if kat:
            kolom_f = st.columns(len(kat))
            for kf, p in zip(kolom_f, kat):
                opsi = [v for (v,) in kon.execute(f"SELECT DISTINCT {p.nama} FROM {tipe_pilih} WHERE {p.nama} <> '' ORDER BY 1")]
                filter_kat[p.nama] = kf.multiselect(p.label, opsi, key=f"f_{tipe_pilih}_{p.nama}")
        hasil = basis_data.cari_objek(kon, tipe_pilih, cari, filter_kat)
        st.caption(f"{angka(len(hasil))} dari {angka(JUMLAH_OBJEK[tipe_pilih])} {t.label_jamak.lower()}. Klik baris untuk membuka.")
        terpilih = tabel_objek(tipe_pilih, hasil, key=f"tabel_{tipe_pilih}", tinggi=380)
        if terpilih and st.session_state["objek"] != (tipe_pilih, terpilih):
            buka_objek(tipe_pilih, terpilih)
            st.rerun()
    with kol_kanan:
        tipe_o, id_o = st.session_state["objek"]
        if st.session_state["riwayat"]:
            jejak = " › ".join(f"{TIPE_OBJEK[tp].ikon} {judul(tp, i)}" for tp, i in st.session_state["riwayat"][-4:])
            c1, c2 = st.columns([5, 1])
            c1.caption(f"Riwayat: {jejak} › **{judul(tipe_o, id_o)}**")
            if c2.button("← Kembali", key="kembali"):
                st.session_state["objek"] = st.session_state["riwayat"].pop()
                st.rerun()
        kartu_objek(tipe_o, id_o, key="kartu_utama")
        if st.button("🕸️ Lihat di graph", key="ke_graf"):
            st.session_state["graf_akar"] = (tipe_o, id_o)
            st.toast("Akar graf diganti. Buka tab Graph.")
    belajar(
        "Ini **Object View**: satu objek, propertinya, dan semua objek lain yang terhubung, dikelompokkan per tipe tautan. "
        "Tombol → adalah **pivot**: berpindah dari objek ke tetangganya. Dari satu pelabuhan kamu bisa ke pelayaran, lalu ke kapal, "
        "lalu ke pemiliknya, lalu ke induk perusahaannya, tanpa menulis satu baris SQL.\n\n"
        "Daftar tautan dibuat generik oleh `basis_data.tetangga(kon, tipe, id)`: fungsi itu membaca semua `TipeTautan` yang menyentuh "
        "tipe objek ini dan menjalankan satu `JOIN` kecil per tautan.\n\n"
        "**Aksi (Action)** adalah cara Foundry mengubah data: bukan edit tabel langsung, tetapi operasi bernama dengan parameter yang divalidasi "
        "dan dicatat (`src/aksi.py`). Di sini jejaknya disimpan per sesi supaya basis data tetap read-only."
    )

# ---- 6.3 GRAPH ---------------------------------------------------------------
with tab_graf:
    tampilkan_tip(LABEL_TAB[2])
    st.subheader("Graf hubungan")
    akar = st.session_state["graf_akar"] or st.session_state["objek"]
    kol1, kol2, kol3, kol4 = st.columns([1, 1.6, 0.8, 1.6])
    tipe_akar = kol1.selectbox("Tipe akar", list(TIPE_OBJEK), index=list(TIPE_OBJEK).index(akar[0]),
                               format_func=lambda x: f"{TIPE_OBJEK[x].ikon} {TIPE_OBJEK[x].label}", key="graf_tipe")
    daftar_akar = basis_data.semua_objek(kon, tipe_akar)
    opsi_akar = daftar_akar["id"].tolist()
    nama_akar = dict(zip(daftar_akar["id"], daftar_akar[TIPE_OBJEK[tipe_akar].kolom_judul]))
    idx = opsi_akar.index(akar[1]) if (akar[0] == tipe_akar and akar[1] in opsi_akar) else 0
    id_akar = kol2.selectbox("Objek akar", opsi_akar, index=idx, format_func=lambda x: f"{nama_akar[x]} ({x})", key="graf_id")
    kedalaman = kol3.slider("Kedalaman", 1, 3, 2, key="graf_dalam", help="Berapa lompatan tautan dari akar")
    tautan_aktif = kol4.multiselect("Tipe tautan yang diikuti", list(TIPE_TAUTAN), default=list(TIPE_TAUTAN),
                                    format_func=lambda x: TIPE_TAUTAN[x].label, key="graf_tautan")
    lewati_pelayaran = st.toggle("Jangan ekspansi lewat pelayaran dan insiden (ringkas)", value=True,
                                 help="Pelayaran dan insiden tetap digambar, tetapi tidak diteruskan ke tetangganya supaya graf tidak meledak.")
    g = graf.subgraf(kon, tipe_akar, id_akar, kedalaman, set(tautan_aktif), batas=graf.BATAS_SIMPUL,
                     tipe_dilewati={"pelayaran", "insiden"} if lewati_pelayaran else set())
    kg1, kg2 = st.columns([3.2, 1])
    with kg1:
        fig = graf.gambar_graf(g, graf.kunci(tipe_akar, id_akar))
        ev = aksesibel.tampilkan_grafik(st, "g1", fig, width="stretch", key="graf_plot", on_select="rerun",
                                        selection_mode="points",
                                        deskripsi=graf.deskripsi_graf(g, graf.kunci(tipe_akar, id_akar)),
                                        data=graf.tabel_sisi(g))
        titik = ev.selection.points if ev and ev.selection else []
        if g.number_of_nodes() >= graf.BATAS_SIMPUL:
            st.caption(f"Graf dipotong pada {graf.BATAS_SIMPUL} simpul supaya tetap terbaca. Kurangi kedalaman atau matikan beberapa tautan.")
    with kg2:
        st.markdown(f"**{g.number_of_nodes()} simpul · {g.number_of_edges()} sisi**")
        st.dataframe(graf.ringkasan_graf(g), hide_index=True, width="stretch")
        pusat = graf.simpul_terhubung(g, 5, kecuali=graf.kunci(tipe_akar, id_akar))
        if not pusat.empty:
            st.markdown("**Simpul paling terhubung**")
            st.dataframe(pusat[["nama", "tipe", "tetangga"]], hide_index=True, width="stretch",
                         column_config={"nama": "Objek", "tipe": "Tipe", "tetangga": "Tetangga"})
        if titik and titik[0].get("customdata"):
            tp, idp = graf.pisah(str(titik[0]["customdata"]))
            st.markdown(f"Dipilih: {TIPE_OBJEK[tp].ikon} **{judul(tp, idp)}**")
            jalur = graf.jalur_dari_akar(g, graf.kunci(tipe_akar, id_akar), graf.kunci(tp, idp))
            if jalur and "→" in jalur:
                st.caption(f"Jalur dari akar: {jalur}")
            if st.button("Buka objek ini", key="graf_buka"):
                buka_objek(tp, idp)
                st.session_state["graf_akar"] = (tp, idp)
                st.rerun()
            if st.button("Jadikan akar graf", key="graf_akar_btn"):
                st.session_state["graf_akar"] = (tp, idp)
                st.rerun()
        else:
            st.caption("Klik satu simpul untuk membukanya atau menjadikannya akar baru. Hover untuk melihat properti.")
    belajar(
        "Graf ini dibangun dengan **BFS** (breadth-first search) dari objek akar: ambil semua tetangga lewat tautan yang diizinkan, "
        "lalu tetangga dari tetangga, sampai kedalaman yang diminta atau batas simpul tercapai (`graf.subgraf`). Tata letaknya "
        "`networkx.spring_layout`: simpul yang terhubung saling tarik, yang tidak saling tolak.\n\n"
        "Inilah inti analisis graf ala Gotham: dari satu kapal yang kena insiden, dua lompatan sudah menunjukkan pemiliknya, "
        "induk perusahaannya, kapal saudaranya, dan pelabuhan yang sama-sama mereka singgahi. Pelayaran dan insiden adalah "
        "*event object*, jumlahnya ratusan, sehingga secara bawaan tidak diekspansi lebih lanjut."
    )

# ---- 6.4 ASK -----------------------------------------------------------------
with tab_tanya:
    tampilkan_tip(LABEL_TAB[3])
    st.subheader("Tanya ontologi")
    st.caption("Tanpa model bahasa: pertanyaan dipecah menjadi tipe objek target, objek yang disebut, lalu jalur tautan di skema, "
               "dan disusun menjadi SQL yang bisa kamu baca. Coba contoh di bawah atau ketik sendiri.")
    kolom_contoh = st.columns(3)
    for i, contoh in enumerate(kueri.CONTOH_PERTANYAAN[:9]):
        if kolom_contoh[i % 3].button(contoh, key=f"contoh_{i}", width="stretch"):
            st.session_state["pertanyaan_tertunda"] = contoh
    with st.expander("Contoh lain"):
        for contoh in kueri.CONTOH_PERTANYAAN[9:] + ["Kapal yang pernah mengalami insiden", "Komoditas yang diangkut kapal asing",
                                                      "Kapal mana yang paling sering kena insiden", "Induk dari Nusantara Bulk Carriers"]:
            st.markdown(f"- {contoh}")

    def jawab(pertanyaan: str) -> dict:
        r = kueri.rencanakan(kon, pertanyaan, st.session_state["konteks_chat"])
        df, kalimat = kueri.jalankan(kon, r)
        if r.jangkar and any(e.id for e in r.jangkar):
            st.session_state["konteks_chat"] = [e for e in r.jangkar if e.id]
        return {"rencana": r, "df": df, "kalimat": kalimat}

    def tampilkan_jawaban(j: dict, key: str) -> None:
        r: kueri.Rencana = j["rencana"]
        if r.maksud == "bantuan":
            st.markdown("Pertanyaan belum dikenali. Sebutkan **tipe objek** yang kamu cari (kapal, pelabuhan, komoditas, perusahaan, provinsi, "
                        "pelayaran, insiden) dan/atau **nama objek** (Balikpapan, batu bara, Nusantara Bulk, Kaltim). Contoh: "
                        "*kapal apa saja yang dimiliki Meridian*, *berapa pelayaran ke Shanghai tahun 2025*, *pelabuhan tersibuk*.")
            return
        if r.maksud == "detail":
            e = r.jangkar[0]
            kartu_objek(e.tipe, e.id, key=key, dengan_aksi=False, ringkas=True)
            if st.button("Buka di tab Objects", key=f"{key}_buka"):
                buka_objek(e.tipe, e.id)
                st.toast("Objek dibuka di tab Objects.")
            return
        st.markdown(j["kalimat"])
        df: pd.DataFrame = j["df"]
        with st.expander("Bagaimana jawaban ini dihitung", expanded=mode_belajar):
            for baris in r.penjelasan:
                st.markdown(baris)
            st.code(r.sql + ("\n-- parameter: " + ", ".join(repr(p) for p in r.params) if r.params else ""), language="sql")
        if r.maksud == "hitung" or df.empty:
            return
        t = TIPE_OBJEK[r.tipe_target]
        if r.maksud == "peringkat":
            fig = px.bar(df.head(10), x="jumlah", y=t.kolom_judul, orientation="h", color_discrete_sequence=[t.warna],
                         labels={"jumlah": f"jumlah {TIPE_OBJEK[r.tipe_ukur].label_jamak.lower()}", t.kolom_judul: ""})
            fig.update_layout(yaxis=dict(autorange="reversed"))
            aksesibel.tampilkan_grafik(st, f"g2_{key}", rapikan(fig, 320), width="stretch", key=f"{key}_bar")
        tampil = kolom_tampil(r.tipe_target, df)
        if "jumlah" in df.columns:
            tampil.insert(1, "Jumlah", df["jumlah"].values)
        st.dataframe(tampil, hide_index=True, width="stretch", height=min(400, 38 + 35 * len(tampil)))
        if r.jangkar and r.jangkar[0].id:
            e = r.jangkar[0]
            if st.button(f"🕸️ Lihat {TIPE_OBJEK[e.tipe].label.lower()} «{e.nama}» di graph", key=f"{key}_graf"):
                st.session_state["graf_akar"] = (e.tipe, e.id)
                st.toast("Akar graf diganti. Buka tab Graph.")

    for i, (peran, isi) in enumerate(st.session_state["chat"]):
        with st.chat_message(peran):
            if peran == "user":
                st.markdown(isi)
            else:
                tampilkan_jawaban(isi, key=f"jawab_{i}")
    pertanyaan = st.chat_input("Tanya apa saja tentang kapal, pelabuhan, komoditas, perusahaan…", key="chat_input")
    if st.session_state["pertanyaan_tertunda"]:
        pertanyaan = st.session_state["pertanyaan_tertunda"]
        st.session_state["pertanyaan_tertunda"] = None
    if pertanyaan:
        st.session_state["chat"].append(("user", pertanyaan))
        st.session_state["chat"].append(("assistant", jawab(pertanyaan)))
        st.rerun()
    if st.session_state["chat"] and st.button("Bersihkan percakapan", key="bersih_chat"):
        st.session_state["chat"], st.session_state["konteks_chat"] = [], []
        st.rerun()
    belajar(
        "Mesin tanya-jawab ini (`src/kueri.py`) bekerja dalam lima langkah yang semuanya deterministik:\n\n"
        "1. **Entitas**: cocokkan nama/alias objek dari basis data (\"Balikpapan\", \"Kaltim\", \"batu bara\", \"KPL-057\").\n"
        "2. **Tipe target**: kata benda tipe objek yang ditanyakan (\"kapal apa\", \"berapa pelayaran\").\n"
        "3. **Maksud**: daftar, hitung (*berapa*), peringkat (*terbanyak*), urut properti (*terbesar*, *tertua*), atau detail.\n"
        "4. **Jalur**: BFS di graf *skema* dari tipe target ke tipe entitas; kata petunjuk (\"dari\", \"ke\", \"dimiliki\") memilih tautan "
        "kalau ada lebih dari satu (pelayaran berangkat dari / tiba di pelabuhan).\n"
        "5. **SQL**: `SELECT DISTINCT target JOIN ... JOIN ... WHERE entitas.id = ?` plus filter tahun/kategori.\n\n"
        "Konsep ini sama dengan **object set + search around** di Foundry: pertanyaan = himpunan objek yang didapat dengan melompat "
        "lewat tautan dari objek yang disebut. Pengembangan wajar berikutnya adalah menambahkan model bahasa untuk menerjemahkan "
        "pertanyaan bebas menjadi rencana terstruktur yang sama, seperti di proyek talk-to-the-data."
    )

# ---- 6.5 SQL -----------------------------------------------------------------
with tab_sql:
    tampilkan_tip(LABEL_TAB[4])
    st.subheader("Konsol SQL (read-only)")
    ks1, ks2 = st.columns([1.6, 1])
    with ks1:
        contoh_sql = (
            "-- Komoditas apa yang paling banyak diangkut, dan berapa total muatannya?\n"
            "SELECT k.nama AS komoditas, COUNT(*) AS pelayaran, SUM(v.muatan) AS total_muatan\n"
            "FROM pelayaran v\n"
            "JOIN komoditas k ON k.id = v.komoditas_id\n"
            "GROUP BY k.nama\n"
            "ORDER BY total_muatan DESC"
        )
        sql = st.text_area("SQL", value=contoh_sql, height=200, key="sql_teks")
        if st.button("Jalankan", type="primary", key="sql_jalankan"):
            try:
                hasil_sql = basis_data.jalankan_sql_aman(kon, sql)
                st.session_state["sql_hasil"] = hasil_sql
            except basis_data.KesalahanSQL as e:
                st.error(f"Kueri ditolak: {e}")
        if "sql_hasil" in st.session_state:
            hs = st.session_state["sql_hasil"]
            st.caption(f"{angka(len(hs))} baris (maksimal 500).")
            st.dataframe(hs, hide_index=True, width="stretch", height=min(420, 38 + 35 * len(hs)))
            st.download_button("Unduh CSV", hs.to_csv(index=False).encode(), "hasil_sql.csv", "text/csv", key="sql_unduh")
    with ks2:
        st.markdown("**Skema**")
        for t in TIPE_OBJEK.values():
            with st.expander(f"{t.ikon} {t.id}  ({JUMLAH_OBJEK[t.id]} baris)"):
                kolom_fk = [l.kolom_tujuan for l in TIPE_TAUTAN.values() if l.tabel == t.id and l.kolom_sumber == "id"]
                st.markdown("\n".join(f"- `{p.nama}` {p.tipe}" + (f" · {p.deskripsi}" if p.deskripsi else "") for p in t.properti)
                            + "".join(f"\n- `{k}` → {TIPE_OBJEK[[l.tujuan for l in TIPE_TAUTAN.values() if l.tabel == t.id and l.kolom_tujuan == k][0]].id}.id"
                                      for k in kolom_fk))
        for nama in basis_data.TABEL_PENGHUBUNG:
            with st.expander(f"🔗 {nama} (tabel penghubung)"):
                kolom = [c[1] for c in kon.execute(f"PRAGMA table_info({nama})")]
                st.markdown("\n".join(f"- `{k}`" for k in kolom))
        st.markdown("**Contoh lain**")
        st.code("SELECT p.nama, COUNT(*) AS n\nFROM insiden i JOIN pelabuhan p ON p.id = i.pelabuhan_id\n"
                "GROUP BY p.nama ORDER BY n DESC LIMIT 5", language="sql")
        st.code("SELECT k.nama, k.bendera, COUNT(i.id) AS insiden\nFROM kapal k LEFT JOIN insiden i ON i.kapal_id = k.id\n"
                "WHERE k.bendera <> 'Indonesia'\nGROUP BY k.id ORDER BY insiden DESC", language="sql")
    belajar(
        "Ontologi tidak menggantikan SQL; ia duduk di atasnya. Konsol ini membuka SQLite yang sama yang dipakai semua tab lain, dalam "
        "mode `PRAGMA query_only` dan dengan pemeriksaan tambahan (`basis_data.jalankan_sql_aman`): hanya satu pernyataan `SELECT`, "
        "kata kunci penulisan ditolak, hasil dibatasi 500 baris. Bandingkan SQL yang kamu tulis sendiri dengan SQL yang dihasilkan "
        "tab *Ask* untuk pertanyaan yang sama."
    )

# ---- 6.6 DATA & SOURCES ------------------------------------------------------
with tab_data:
    tampilkan_tip(LABEL_TAB[5])
    st.subheader("Data & sumber")
    st.markdown(
        "| Data | Asal | Keterangan |\n|---|---|---|\n"
        "| `provinsi.csv` | Nyata | 38 provinsi, kode ISO 3166-2, pulau, ibu kota, penduduk pertengahan 2023 (BPS, dibulatkan 0,1 juta), koordinat ibu kota |\n"
        "| `pelabuhan.csv` | Nyata | 30 pelabuhan Indonesia (kode UN/LOCODE, operator, kelas, koordinat perkiraan) dan 12 hub luar negeri |\n"
        "| `komoditas.csv`, `komoditas_provinsi.csv` | Nyata | 21 komoditas utama perdagangan laut, bab HS, moda angkut, arah perdagangan; provinsi penghasil utama dari statistik produksi BPS dan kementerian |\n"
        "| `perusahaan.csv` (operator pelabuhan) | Nyata | Pelindo dan empat regionalnya, Pelabuhan Patimban Internasional, BP Batam, Krakatau Bandar Samudera, dari informasi publik |\n"
        "| `perusahaan.csv` (lainnya), `perusahaan_komoditas.csv` | Sintetis | 29 perusahaan fiktif dengan struktur grup, kantor pusat, dan komoditas yang ditangani |\n"
        "| `kapal.csv` | Sintetis | 63 kapal: jenis mengikuti moda komoditas pemiliknya, DWT dalam rentang wajar per jenis, bendera asing untuk pemilik asing |\n"
        "| `pelayaran.csv` | Sintetis | 520 pelayaran 2024-2026: asal dari provinsi penghasil, tujuan pasar ekspor yang lazim atau hub domestik, durasi dari jarak haversine, aturan cabotage (rute domestik hanya kapal berbendera Indonesia) |\n"
        "| `insiden.csv` | Sintetis | 90 insiden: kapal tua dan berbendera asing lebih sering terkena, lokasi dan tanggal diambil dari pelayarannya |\n"
    )
    st.caption("Rincian, alasan pemilihan, dan keterbatasan ada di `data/SUMBER_DATA.md`. Bangun ulang dengan `python scripts/bangun_data.py`.")
    masalah = basis_data.cek_integritas(kon)
    if masalah:
        st.error("Integritas referensi: " + "; ".join(masalah))
    else:
        st.success(f"Integritas referensi OK: semua {angka(TOTAL_TAUTAN)} tautan menunjuk objek yang ada.")
    sendiri = basis_data.objek_terisolasi(kon)
    n_sendiri = int(sendiri["terisolasi"].sum())
    with st.expander(f"🏝️ Objek tanpa tautan ({n_sendiri})"):
        st.caption("Objek yang tidak terhubung ke objek lain tidak akan muncul di graf maupun jawaban pertanyaan berantai.")
        tampil = sendiri.assign(tipe=sendiri["tipe"].map(lambda t: f"{TIPE_OBJEK[t].ikon} {TIPE_OBJEK[t].label}"))
        st.dataframe(tampil, hide_index=True, width="stretch",
                     column_config={"tipe": "Tipe", "objek": "Objek", "terisolasi": "Tanpa tautan", "contoh": "Contoh id"})
    with st.expander("🩺 Cek kualitas isi data"):
        st.caption("Pemeriksaan isi di luar penunjuk antar tabel: tanggal terbalik, muatan melebihi DWT, koordinat mustahil, "
                   "kategori di luar daftar, pasangan ganda. Baris berstatus *perhatian* perlu dicek sebelum angkanya dikutip.")
        st.dataframe(laporan.cek_kualitas(kon), hide_index=True, width="stretch",
                     column_config={"pemeriksaan": "Pemeriksaan", "nilai": "Nilai", "status": "Status"})
    with st.expander("📖 Kamus kolom"):
        st.caption("Semua properti tiap tipe objek: tipe properti menurut ontologi, persen baris yang terisi, dan satu contoh nilai.")
        st.dataframe(laporan.kamus_kolom(kon), hide_index=True, width="stretch", column_config={
            "tabel": "Tabel", "kolom": "Kolom", "label": "Label", "tipe": "Tipe", "contoh": "Contoh",
            "terisi_persen": st.column_config.ProgressColumn("Terisi", format="%.0f%%", min_value=0, max_value=100)})
    with st.expander("📊 Ukuran tiap tabel"):
        st.caption("Jumlah baris dan kolom per tabel, serta persen sel kosong. Tabel penghubung menyimpan pasangan id untuk tautan N:N.")
        st.dataframe(laporan.ringkasan_tabel(kon), hide_index=True, width="stretch", column_config={
            "tabel": "Tabel", "jenis": "Jenis", "asal": "Asal", "baris": "Baris", "kolom": "Kolom",
            "kosong_persen": st.column_config.ProgressColumn("Sel kosong", format="%.1f%%", min_value=0, max_value=100)})
    st.download_button("📝 Unduh laporan Markdown", laporan.laporan_markdown(kon).encode("utf-8"), "laporan_ontology_playground.md",
                       "text/markdown", help="Objek dan tautan per tipe, rute tersibuk, insiden per tingkat, dan hasil cek kualitas.")
    with st.expander("📣 Teks ringkas untuk dibagikan"):
        st.caption("Satu paragraf (maks. 280 karakter) tentang ukuran ontologi dan rute tersibuk. Salin dari kotak di bawah.")
        st.code(laporan.teks_bagikan(kon), language=None)
    st.markdown("**Angka penting jaringan pelayaran**")
    with st.expander("🚢 Rute tersibuk", expanded=True):
        rute = statistik.rute_tersibuk(kon, n=10)
        st.dataframe(rute, hide_index=True, width="stretch", column_config={
            "asal": "Asal", "tujuan": "Tujuan", "pelayaran": "Pelayaran",
            "muatan": st.column_config.NumberColumn("Total muatan", format="%d"),
            "komoditas_utama": "Komoditas utama"})
        st.caption("Dihitung per pasangan pelabuhan asal → tujuan. Rute seri diurutkan menurut total muatan.")
    with st.expander("⚠️ Tren insiden per kuartal"):
        tren = statistik.insiden_per_kuartal(kon)
        if tren.empty:
            st.caption("Belum ada insiden bertanggal.")
        else:
            fig = px.bar(tren.melt("kuartal", statistik.URUTAN_TINGKAT, var_name="Tingkat", value_name="Insiden"),
                         x="kuartal", y="Insiden", color="Tingkat",
                         color_discrete_map={"rendah": "#94a3b8", "sedang": "#f59e0b", "tinggi": "#dc2626"},
                         category_orders={"Tingkat": statistik.URUTAN_TINGKAT}, title="Insiden per kuartal menurut tingkat")
            fig.update_layout(xaxis_title=None, legend_title=None, height=340, margin=dict(l=10, r=10, t=50, b=10))
            aksesibel.tampilkan_grafik(st, "g3", fig, width="stretch")
            st.caption(f"Total {angka(int(tren['hari_tertahan'].sum()))} hari kapal tertahan akibat insiden.")
    with st.expander("⚓ Pelabuhan dengan insiden terbanyak per 100 singgahan"):
        rawan = statistik.rasio_insiden_pelabuhan(kon, min_singgah=10, n=10)
        st.dataframe(rawan, hide_index=True, width="stretch", column_config={
            "pelabuhan": "Pelabuhan", "singgah": "Singgahan", "insiden": "Insiden",
            "per_100": st.column_config.ProgressColumn("Insiden per 100 singgahan", format="%.1f",
                                                       min_value=0, max_value=float(max(rawan["per_100"].max(), 1)) if not rawan.empty else 1.0)})
        st.caption("Singgahan = pelayaran yang berangkat dari atau tiba di pelabuhan itu. Pelabuhan dengan kurang dari "
                   "10 singgahan tidak ditampilkan supaya satu insiden tidak membuat rasionya melonjak.")
    with st.expander("🛠️ Apakah kapal tua lebih sering bermasalah?"):
        umur = statistik.insiden_per_umur_kapal(kon, tahun_acuan=pd.Timestamp.today().year)
        if not umur.empty:
            fig = px.bar(umur, x="kelompok_umur", y="per_kapal", text="per_kapal", custom_data=["kapal", "insiden"],
                         color_discrete_sequence=["#f59e0b"], title="Rata-rata insiden per kapal menurut umur kapal")
            fig.update_traces(texttemplate="%{text:.2f}", textposition="outside", cliponaxis=False,
                              hovertemplate="%{x}<br>%{customdata[0]} kapal, %{customdata[1]} insiden<extra></extra>")
            fig.update_layout(xaxis_title=None, yaxis_title="insiden per kapal", height=320, margin=dict(l=10, r=10, t=50, b=10))
            aksesibel.tampilkan_grafik(st, "g4", fig, width="stretch")
            st.caption("Data kapal dan insiden di sini sintetis; generatornya memang membuat kapal tua lebih sering terkena insiden.")
    st.markdown("**Unduh**")
    kol_unduh = st.columns(4)
    for i, nama in enumerate(list(TIPE_OBJEK) + basis_data.TABEL_PENGHUBUNG):
        df = basis_data.sql_df(kon, f"SELECT * FROM {nama}")
        kol_unduh[i % 4].download_button(f"{nama}.csv ({len(df)})", df.to_csv(index=False).encode(), f"{nama}.csv", "text/csv",
                                         key=f"unduh_{nama}", width="stretch")
    st.markdown("**Mengapa sebagian data disintesis?** Data AIS pelayaran per kapal, manifes muatan, dan daftar pemilik kapal yang lengkap tidak "
                "tersedia sebagai data terbuka. Daripada menebak-nebak perusahaan nyata, generator membuat dunia kecil yang konsisten: "
                "setiap pelayaran punya kapal yang jenisnya cocok dengan komoditas, berangkat dari provinsi yang memang menghasilkan komoditas itu, "
                "dan menuju pasar yang memang membelinya. Fokus proyek ini adalah **cara ontologi menghubungkan data**, bukan angkanya.")

# ---- 6.7 HOW IT WORKS --------------------------------------------------------
with tab_cara:
    tampilkan_tip(LABEL_TAB[6])
    # APA: cakupan dan umur setiap dataset. MENGAPA: rincian dari lencana 🕒 di sidebar.
    with st.expander("📅 Cakupan & kesegaran data"):
        st.caption("Tanggal terakhir tiap dataset dibanding hari ini. Status mengikuti jadwal pembaruan sumbernya: "
                   "🟢 sesuai jadwal, 🟡 mulai terlambat, 🔴 jauh lewat jadwal, ⚪ arsip yang memang tidak diperbarui.")
        st.dataframe(kesegaran.tabel_kesegaran(KESEGARAN), hide_index=True, width="stretch")
    # APA: kamus data per berkas dan kolom. MENGAPA: jenis, isi kosong, dan rentang tiap kolom kelihatan tanpa membuka
    # berkasnya; dokumen Markdown-nya bisa diunduh.
    with st.expander(kamus_data.JUDUL):
        st.caption(kamus_data.PENGANTAR)
        kamus = muat_kamus_data()
        if not kamus:
            st.info(kamus_data.TANPA_DATA)
        else:
            st.caption(kamus_data.teks_ringkasan(kamus))
            st.dataframe(pd.DataFrame(kamus_data.tabel_berkas(kamus)), hide_index=True, width="stretch")
            pilihan_kamus = st.selectbox("Berkas", [b.nama for b in kamus], key="kamus_berkas")
            berkas_kamus = next(b for b in kamus if b.nama == pilihan_kamus)
            st.dataframe(pd.DataFrame(kamus_data.tabel_kolom(berkas_kamus)), hide_index=True, width="stretch")
            st.download_button("⬇️ Unduh kamus data (.md)", kamus_data.teks_markdown(kamus),
                               kamus_data.NAMA_BERKAS, "text/markdown", key="unduh_kamus")
    # APA: korelasi dua kolom angka. MENGAPA: "apakah X naik kalau Y naik?" sering dijawab dengan perasaan; dua ukuran yang
    # berdampingan plus diagram pencarnya menunjukkan kapan jawabannya kuat dan kapan hanya ditarik satu nilai ekstrem.
    with st.expander(korelasi.JUDUL):
        st.caption(korelasi.PENGANTAR)
        kr_tabel = muat_tabel_korelasi()
        if not kr_tabel:
            st.info(korelasi.TANPA_DATA)
        else:
            kr_nama = list(kr_tabel)
            kr_berkas = st.selectbox(
                "Berkas data", kr_nama, key="korelasi_berkas",
                index=kr_nama.index(korelasi.BERKAS_CONTOH) if korelasi.BERKAS_CONTOH in kr_nama else 0,
            )
            kr_df = kr_tabel[kr_berkas]
            kr_pasangan = korelasi.semua_pasangan(kr_df, korelasi.kolom_angka(kr_df))
            kr_opsi = [k.label for k in kr_pasangan]
            kr_contoh = " × ".join(korelasi.CONTOH)
            kr_pilihan = st.selectbox("Pasangan kolom (paling erat di atas)", kr_opsi, key="korelasi_pasangan",
                                      index=kr_opsi.index(kr_contoh) if kr_contoh in kr_opsi else 0)
            kr_hasil = kr_pasangan[kr_opsi.index(kr_pilihan)]
            st.caption(korelasi.teks_ringkasan(kr_hasil))
            aksesibel.tampilkan_grafik(st, "korelasi", korelasi.grafik(kr_df, kr_hasil, template=TEMPLATE),
                                       deskripsi=korelasi.deskripsi(kr_df, kr_hasil), width="stretch",
                                       key="grafik_korelasi")
            st.dataframe(pd.DataFrame(korelasi.tabel_pasangan(kr_pasangan)), hide_index=True, width="stretch")
            st.download_button("⬇️ Unduh semua pasangan (.csv)", korelasi.csv_pasangan(kr_pasangan),
                               "korelasi_pasangan.csv", "text/csv", key="unduh_korelasi")
    # APA: sebaran satu kolom angka dan baris yang menyimpang. MENGAPA: satu nilai ekstrem cukup untuk menggeser rata-rata
    # dan skala grafik; median, kuartil, dan daftar pencilan menunjukkan baris mana yang perlu dicek lebih dulu.
    with st.expander(sebaran.JUDUL):
        st.caption(sebaran.PENGANTAR)
        sb_tabel = muat_tabel_sebaran()
        if not sb_tabel:
            st.info(sebaran.TANPA_DATA)
        else:
            sb_nama = list(sb_tabel)
            sb_berkas = st.selectbox(
                "Berkas data", sb_nama, key="sebaran_berkas",
                index=sb_nama.index(sebaran.BERKAS_CONTOH) if sebaran.BERKAS_CONTOH in sb_nama else 0,
            )
            sb_df = sb_tabel[sb_berkas]
            sb_opsi = sebaran.kolom_angka(sb_df)
            sb_awal = sebaran.kolom_bawaan(sb_df)
            sb_kiri, sb_kanan = st.columns(2)
            sb_kolom = sb_kiri.selectbox("Kolom angka", sb_opsi, key="sebaran_kolom",
                                         index=sb_opsi.index(sb_awal) if sb_awal in sb_opsi else 0)
            sb_pengali = sb_kanan.radio("Batas pencilan", sebaran.PILIHAN_PENGALI, horizontal=True,
                                        key="sebaran_pengali", format_func=sebaran.format_pengali)
            sb_hasil = sebaran.ringkas(sb_df, sb_kolom, sb_pengali)
            st.caption(sebaran.teks_ringkasan(sb_hasil))
            aksesibel.tampilkan_grafik(st, "sebaran", sebaran.grafik(sb_df, sb_hasil, template=TEMPLATE),
                                       width="stretch", key="grafik_sebaran")
            st.dataframe(pd.DataFrame(sebaran.tabel_statistik(sb_hasil)), hide_index=True, width="stretch")
            sb_luar = sebaran.pencilan(sb_df, sb_hasil)
            if sb_luar.empty:
                st.info(sebaran.TANPA_PENCILAN)
            else:
                st.dataframe(sb_luar, hide_index=True, width="stretch")
                st.download_button("⬇️ Unduh baris pencilan (.csv)", sebaran.csv_pencilan(sb_df, sb_hasil),
                                   sebaran.nama_berkas_csv(sb_berkas, sb_hasil), "text/csv", key="unduh_pencilan")
    # APA: tabel silang dua kolom kategori. MENGAPA: "berapa per X per Y?" butuh dua sumbu sekaligus, dan di spreadsheet
    # ini berarti pivot table manual yang mudah salah; di sini jumlah di tepi selalu utuh walau kategorinya dilipat.
    with st.expander(tabel_silang.JUDUL):
        st.caption(tabel_silang.PENGANTAR)
        ts_tabel = muat_tabel_silang()
        if not ts_tabel:
            st.info(tabel_silang.TANPA_DATA)
        else:
            ts_nama = list(ts_tabel)
            ts_berkas = st.selectbox(
                "Berkas data", ts_nama, key="silang_berkas",
                index=ts_nama.index(tabel_silang.BERKAS_CONTOH) if tabel_silang.BERKAS_CONTOH in ts_nama else 0,
            )
            ts_df = ts_tabel[ts_berkas]
            ts_baris_awal, ts_kolom_awal, ts_ukuran_awal, ts_angka_awal = tabel_silang.bawaan(ts_df)
            ts_sumbu = tabel_silang.kolom_silang(ts_df)
            ts_kiri, ts_kanan = st.columns(2)
            ts_baris = ts_kiri.selectbox("Baris", ts_sumbu, key="silang_baris", index=ts_sumbu.index(ts_baris_awal))
            ts_opsi_kolom = [s for s in ts_sumbu if s != ts_baris]
            ts_kolom = ts_kanan.selectbox("Kolom", ts_opsi_kolom, key="silang_kolom",
                                          index=ts_opsi_kolom.index(ts_kolom_awal) if ts_kolom_awal in ts_opsi_kolom else 0)
            ts_opsi_ukuran = tabel_silang.ukuran_tersedia(ts_df)
            ts_ukuran = ts_kiri.selectbox("Isi sel", ts_opsi_ukuran, key="silang_ukuran",
                                          index=ts_opsi_ukuran.index(ts_ukuran_awal))
            ts_angka = None
            if ts_ukuran != tabel_silang.BARIS:
                ts_opsi_angka = tabel_silang.kolom_angka(ts_df)
                ts_angka = ts_kanan.selectbox("Kolom angka", ts_opsi_angka, key="silang_angka",
                                              index=ts_opsi_angka.index(ts_angka_awal) if ts_angka_awal in ts_opsi_angka else 0)
            ts_maks = st.radio("Kategori per sumbu", tabel_silang.PILIHAN_MAKS, horizontal=True, key="silang_maks",
                               index=tabel_silang.PILIHAN_MAKS.index(tabel_silang.MAKS_KATEGORI))
            ts_hasil = tabel_silang.hitung(ts_df, ts_baris, ts_kolom, ts_ukuran, ts_angka, ts_maks)
            st.caption(tabel_silang.teks_ringkasan(ts_hasil))
            ts_mode = st.radio("Tampilan", tabel_silang.tampilan_tersedia(ts_hasil), horizontal=True, key="silang_tampilan")
            st.dataframe(tabel_silang.tabel_teks(ts_hasil, ts_mode), hide_index=True, width="stretch")
            if ts_hasil.jumlah_data:
                aksesibel.tampilkan_grafik(st, "silang", tabel_silang.grafik(ts_hasil, template=TEMPLATE),
                                           width="stretch", key="grafik_silang")
            st.download_button("⬇️ Unduh tabel silang (.csv)", tabel_silang.csv_silang(ts_hasil, ts_mode),
                               tabel_silang.nama_berkas_csv(ts_berkas, ts_hasil, ts_mode), "text/csv", key="unduh_silang")
    # APA: saring baris satu berkas data dengan syarat per kolom. MENGAPA: "tunjukkan hanya baris yang ..." adalah langkah
    # pertama sebelum menghitung apa pun, dan hasilnya harus bisa dibawa pulang sebagai CSV, bukan hanya dilihat di layar.
    with st.expander(penyaring.JUDUL):
        st.caption(penyaring.PENGANTAR)
        ps_tabel = muat_tabel_penyaring()
        if not ps_tabel:
            st.info(penyaring.TANPA_DATA)
        else:
            ps_nama = list(ps_tabel)
            ps_berkas = st.selectbox(
                "Berkas data", ps_nama, key="saring_berkas",
                index=ps_nama.index(penyaring.BERKAS_CONTOH) if penyaring.BERKAS_CONTOH in ps_nama else 0,
            )
            ps_df = ps_tabel[ps_berkas]
            ps_jenis = penyaring.jenis_kolom(ps_df)
            ps_kolom = st.multiselect("Kolom yang disaring", list(ps_jenis), key="saring_kolom",
                                      placeholder="pilih satu kolom atau lebih")
            ps_syarat = []
            for ps_k in ps_kolom:
                ps_seri = ps_df[ps_k]
                if ps_jenis[ps_k] == penyaring.ANGKA:
                    ps_bawah, ps_atas = penyaring.rentang(ps_seri)
                    if penyaring.bulat(ps_seri):
                        ps_bawah, ps_atas = int(ps_bawah), int(ps_atas)
                    if ps_bawah == ps_atas:
                        st.caption(f"{ps_k}: semua nilainya {penyaring.format_angka(ps_bawah)}, tidak perlu disaring.")
                        continue
                    ps_pilih = st.slider(f"{ps_k} (angka)", ps_bawah, ps_atas, (ps_bawah, ps_atas),
                                         key=f"saring_nilai_{ps_k}")
                    ps_syarat.append(penyaring.syarat_rentang(ps_k, *ps_pilih))
                elif ps_jenis[ps_k] == penyaring.KATEGORI:
                    ps_pilih = st.multiselect(f"{ps_k} (kategori)", penyaring.pilihan(ps_seri),
                                              key=f"saring_nilai_{ps_k}", placeholder="semua nilai")
                    if ps_pilih:
                        ps_syarat.append(penyaring.syarat_pilihan(ps_k, ps_pilih))
                else:
                    ps_kata = st.text_input(f"{ps_k} (teks)", key=f"saring_nilai_{ps_k}", placeholder="potongan kata")
                    if ps_kata.strip():
                        ps_syarat.append(penyaring.syarat_teks(ps_k, ps_kata))
            ps_hasil = penyaring.terapkan(ps_df, ps_syarat)
            st.caption(penyaring.teks_ringkasan(len(ps_df), len(ps_hasil), ps_syarat))
            if ps_syarat:
                st.dataframe(pd.DataFrame(penyaring.tabel_syarat(ps_syarat)), hide_index=True, width="stretch")
            st.dataframe(penyaring.tabel_tampil(ps_hasil), hide_index=True, width="stretch")
            if len(ps_hasil) > penyaring.MAKS_TAMPIL:
                st.caption(f"Hanya {penyaring.MAKS_TAMPIL} baris pertama yang tampil; berkas unduhannya memuat semua baris.")
            st.download_button("⬇️ Unduh hasil saringan (.csv)", penyaring.csv_hasil(ps_hasil),
                               penyaring.nama_berkas_csv(ps_berkas, ps_syarat), "text/csv", key="unduh_saringan")
    # APA: seberapa terpusat satu ukuran di segelintir kategori. MENGAPA: klasemen menunjukkan siapa yang terbesar, tetapi
    # belum menjawab apakah yang terbesar itu menguasai semuanya; diagram Pareto dan HHI menjawabnya dengan angka.
    with st.expander(konsentrasi.JUDUL):
        st.caption(konsentrasi.PENGANTAR)
        ks_tabel = muat_tabel_klasemen()
        if not ks_tabel:
            st.info(konsentrasi.TANPA_DATA)
        else:
            ks_nama = list(ks_tabel)
            ks_berkas = st.selectbox(
                "Berkas data", ks_nama, key="konsentrasi_berkas",
                index=ks_nama.index(konsentrasi.BERKAS_CONTOH) if konsentrasi.BERKAS_CONTOH in ks_nama else 0,
            )
            ks_df = ks_tabel[ks_berkas]
            ks_kategori_awal, ks_ukuran_awal, ks_angka_awal = konsentrasi.bawaan(ks_df)
            ks_opsi_kategori = klasemen.kolom_kategori(ks_df)
            ks_opsi_ukuran = [u for u in konsentrasi.UKURAN if u in klasemen.ukuran_tersedia(ks_df)]
            ks_kiri, ks_kanan = st.columns(2)
            ks_kategori = ks_kiri.selectbox("Kolom kategori", ks_opsi_kategori, key="konsentrasi_kategori",
                                            index=ks_opsi_kategori.index(ks_kategori_awal))
            ks_ukuran = ks_kanan.selectbox("Ukuran", ks_opsi_ukuran, key="konsentrasi_ukuran",
                                           index=ks_opsi_ukuran.index(ks_ukuran_awal))
            ks_angka = None
            if ks_ukuran == konsentrasi.TOTAL:
                ks_opsi_angka = klasemen.kolom_angka(ks_df)
                ks_angka = st.selectbox("Kolom angka", ks_opsi_angka, key="konsentrasi_angka",
                                        index=ks_opsi_angka.index(ks_angka_awal) if ks_angka_awal in ks_opsi_angka else 0)
            ks_target = st.radio("Target pangsa kumulatif (%)", konsentrasi.PILIHAN_TARGET, horizontal=True,
                                 key="konsentrasi_target", index=konsentrasi.PILIHAN_TARGET.index(konsentrasi.TARGET))
            try:
                ks_hasil = konsentrasi.hitung(ks_df, ks_kategori, ks_ukuran, ks_angka, ks_target)
            except ValueError as e:
                st.info(f"Konsentrasi tidak bisa dihitung: {e}.")
            else:
                st.caption(konsentrasi.teks_ringkasan(ks_hasil))
                aksesibel.tampilkan_grafik(st, "konsentrasi", konsentrasi.grafik(ks_hasil, template=TEMPLATE),
                                           deskripsi=konsentrasi.deskripsi(ks_hasil), width="stretch",
                                           key="grafik_konsentrasi")
                st.dataframe(pd.DataFrame(konsentrasi.tabel_kunci(ks_hasil)), hide_index=True, width="stretch")
                st.download_button("⬇️ Unduh semua kategori (.csv)", konsentrasi.csv_konsentrasi(ks_hasil),
                                   "konsentrasi.csv", "text/csv", key="unduh_konsentrasi")
    # APA: klasemen kategori menurut satu ukuran. MENGAPA: "siapa yang paling besar?" adalah pertanyaan pertama pada
    # tabel apa pun, dan jawabannya tidak boleh bergantung pada pengurutan manual di spreadsheet.
    with st.expander(klasemen.JUDUL):
        st.caption(klasemen.PENGANTAR)
        kl_tabel = muat_tabel_klasemen()
        if not kl_tabel:
            st.info(klasemen.TANPA_DATA)
        else:
            kl_nama = list(kl_tabel)
            kl_berkas = st.selectbox(
                "Berkas data", kl_nama, key="klasemen_berkas",
                index=kl_nama.index(klasemen.BERKAS_CONTOH) if klasemen.BERKAS_CONTOH in kl_nama else 0,
            )
            kl_df = kl_tabel[kl_berkas]
            kl_kategori_awal, kl_ukuran_awal, kl_angka_awal = klasemen.bawaan(kl_df)
            kl_opsi_kategori = klasemen.kolom_kategori(kl_df)
            kl_opsi_ukuran = klasemen.ukuran_tersedia(kl_df)
            kl_kiri, kl_kanan = st.columns(2)
            kl_kategori = kl_kiri.selectbox("Kolom kategori", kl_opsi_kategori, key="klasemen_kategori",
                                            index=kl_opsi_kategori.index(kl_kategori_awal))
            kl_ukuran = kl_kanan.selectbox("Ukuran", kl_opsi_ukuran, key="klasemen_ukuran",
                                           index=kl_opsi_ukuran.index(kl_ukuran_awal))
            kl_angka = None
            if kl_ukuran != klasemen.BARIS:
                kl_opsi_angka = klasemen.kolom_angka(kl_df)
                kl_angka = st.selectbox("Kolom angka", kl_opsi_angka, key="klasemen_angka",
                                        index=kl_opsi_angka.index(kl_angka_awal) if kl_angka_awal in kl_opsi_angka else 0)
            kl_kiri, kl_kanan = st.columns(2)
            kl_n = kl_kiri.radio("Tampilkan", klasemen.PILIHAN_N, horizontal=True, key="klasemen_n",
                                 index=klasemen.PILIHAN_N.index(klasemen.N_BAWAAN))
            kl_arah = kl_kanan.radio("Urutan", klasemen.ARAH, horizontal=True, key="klasemen_arah")
            kl_hasil = klasemen.susun(kl_df, kl_kategori, kl_ukuran, kl_angka, kl_n, kl_arah)
            st.caption(klasemen.teks_ringkasan(kl_hasil))
            if kl_hasil.baris:
                aksesibel.tampilkan_grafik(st, "klasemen", klasemen.grafik(kl_hasil, template=TEMPLATE),
                                           width="stretch", key="grafik_klasemen")
                st.dataframe(pd.DataFrame(klasemen.tabel_klasemen(kl_hasil)), hide_index=True, width="stretch")
                st.download_button("⬇️ Unduh klasemen (.csv)", klasemen.csv_klasemen(kl_hasil),
                                   klasemen.nama_berkas_csv(kl_berkas, kl_hasil), "text/csv", key="unduh_klasemen")
    # APA: naik turunnya satu ukuran dari periode pertama sampai terakhir. MENGAPA: membandingkan dua periode bisa
    # menyesatkan kalau salah satunya kebetulan ekstrem; di sini kelihatan juga jeda data dan periode yang belum penuh.
    with st.expander(tren_periode.JUDUL):
        st.caption(tren_periode.PENGANTAR)
        tp_tabel = muat_tabel_periode()
        if not tp_tabel:
            st.info(tren_periode.TANPA_DATA)
        else:
            tp_nama = list(tp_tabel)
            tp_berkas = st.selectbox(
                "Berkas data", tp_nama, key="tren_berkas",
                index=tp_nama.index(tren_periode.BERKAS_CONTOH) if tren_periode.BERKAS_CONTOH in tp_nama else 0,
            )
            tp_df = tp_tabel[tp_berkas]
            tp_jenis = dua_periode.kolom_waktu(tp_df)
            tp_ukuran_awal, tp_angka_awal = tren_periode.bawaan(tp_df)
            tp_kiri, tp_kanan = st.columns(2)
            tp_waktu = tp_kiri.selectbox("Kolom waktu", list(tp_jenis), key="tren_waktu")
            tp_opsi_ukuran = tren_periode.ukuran_tersedia(tp_df)
            tp_ukuran = tp_kanan.selectbox("Ukuran", tp_opsi_ukuran, key="tren_ukuran",
                                           index=tp_opsi_ukuran.index(tp_ukuran_awal))
            tp_angka = None
            if tp_ukuran != tren_periode.BARIS:
                tp_opsi_angka = dua_periode.kolom_angka(tp_df)
                tp_angka = st.selectbox("Kolom angka", tp_opsi_angka, key="tren_angka",
                                        index=tp_opsi_angka.index(tp_angka_awal) if tp_angka_awal in tp_opsi_angka else 0)
            tp_kelompok, tp_isi = tren_periode.KELOMPOK_BAWAAN.get(tp_berkas, (tren_periode.SEMUA, None))
            tp_opsi_kelompok = [tren_periode.SEMUA, *klasemen.kolom_kategori(tp_df)]
            tp_kiri, tp_kanan = st.columns(2)
            tp_kelompok = tp_kiri.selectbox("Persempit menurut", tp_opsi_kelompok, key="tren_kelompok",
                                            index=tp_opsi_kelompok.index(tp_kelompok))
            if tp_kelompok != tren_periode.SEMUA:
                tp_opsi_isi = tren_periode.nilai_kelompok(tp_df, tp_kelompok)
                tp_isi = tp_kanan.selectbox("Hanya", tp_opsi_isi, key="tren_isi",
                                            index=tp_opsi_isi.index(tp_isi) if tp_isi in tp_opsi_isi else 0)
                tp_df = tren_periode.pilih_kelompok(tp_df, tp_kelompok, tp_isi)
            tp_satuan_awal = dua_periode.satuan_bawaan(dua_periode.ke_waktu(tp_df[tp_waktu], tp_jenis[tp_waktu]),
                                                       tp_jenis[tp_waktu])
            tp_opsi_satuan = tren_periode.satuan_tersedia(tp_jenis[tp_waktu])
            tp_kiri, tp_kanan = st.columns(2)
            tp_satuan = tp_kiri.radio("Satuan periode", tp_opsi_satuan, horizontal=True, key="tren_satuan",
                                      index=tp_opsi_satuan.index(tp_satuan_awal))
            tp_jendela = tp_kanan.radio("Rata-rata bergerak (periode)", tren_periode.PILIHAN_JENDELA, horizontal=True,
                                        key="tren_jendela", index=tren_periode.PILIHAN_JENDELA.index(tren_periode.JENDELA),
                                        help="1 berarti tanpa rata-rata bergerak")
            try:
                tp_hasil = tren_periode.susun(tp_df, tp_waktu, tp_satuan, tp_ukuran, tp_angka, tp_jendela)
            except ValueError as e:
                st.info(f"Tren tidak bisa dihitung: {e}.")
            else:
                st.caption(tren_periode.teks_ringkasan(tp_hasil))
                aksesibel.tampilkan_grafik(st, "tren_periode", tren_periode.grafik(tp_hasil, template=TEMPLATE),
                                           deskripsi=tren_periode.deskripsi(tp_hasil), width="stretch",
                                           key="grafik_tren_periode")
                st.dataframe(pd.DataFrame(tren_periode.tabel_tren(tp_hasil)), hide_index=True, width="stretch")
                st.download_button("⬇️ Unduh semua periode (.csv)", tren_periode.csv_tren(tp_hasil),
                                   "tren_per_periode.csv", "text/csv", key="unduh_tren")
    # APA: dua periode dari satu berkas data berdampingan. MENGAPA: pertanyaan "dibanding periode sebelumnya naik
    # atau turun?" bisa dijawab langsung dari data yang ada, tanpa mengunduh dan mengolahnya di spreadsheet.
    with st.expander(dua_periode.JUDUL):
        st.caption(dua_periode.PENGANTAR)
        bp_tabel = muat_tabel_periode()
        if not bp_tabel:
            st.info(dua_periode.TANPA_DATA)
        else:
            bp_nama = list(bp_tabel)
            bp_berkas = st.selectbox(
                "Berkas data", bp_nama, key="periode_berkas",
                index=bp_nama.index(dua_periode.BERKAS_CONTOH) if dua_periode.BERKAS_CONTOH in bp_nama else 0,
            )
            bp_df = bp_tabel[bp_berkas]
            bp_jenis = dua_periode.kolom_waktu(bp_df)
            bp_kolom = st.selectbox("Kolom waktu", list(bp_jenis), key="periode_kolom")
            bp_waktu = dua_periode.ke_waktu(bp_df[bp_kolom], bp_jenis[bp_kolom])
            bp_satuan = st.radio(
                "Satuan periode", dua_periode.SATUAN, horizontal=True, key="periode_satuan",
                index=dua_periode.SATUAN.index(dua_periode.satuan_bawaan(bp_waktu, bp_jenis[bp_kolom])),
            )
            bp_daftar = dua_periode.daftar_periode(bp_waktu, bp_satuan)
            bp_bawaan = dua_periode.periode_bawaan(bp_daftar)
            if bp_bawaan is None:
                st.info(dua_periode.TANPA_DATA)
            else:
                bp_label = [p.label for p in bp_daftar]
                bp_kiri, bp_kanan = st.columns(2)
                bp_a = dua_periode.cari_periode(bp_daftar, bp_kiri.selectbox(
                    "Periode A", bp_label, index=bp_label.index(bp_bawaan[0].label), key="periode_a"))
                bp_b = dua_periode.cari_periode(bp_daftar, bp_kanan.selectbox(
                    "Periode B", bp_label, index=bp_label.index(bp_bawaan[1].label), key="periode_b"))
                bp_baris = dua_periode.bandingkan(bp_df, bp_kolom, bp_a, bp_b)
                st.caption(dua_periode.teks_ringkasan(bp_baris, bp_a.label, bp_b.label))
                st.dataframe(pd.DataFrame(dua_periode.tabel_banding(bp_baris, bp_a.label, bp_b.label)),
                             hide_index=True, width="stretch")
                st.download_button(
                    "⬇️ Unduh perbandingan (.csv)", dua_periode.csv_banding(bp_baris, bp_a.label, bp_b.label),
                    dua_periode.nama_berkas_csv(bp_berkas, bp_a, bp_b), "text/csv", key="unduh_periode",
                )
    # APA: satu kotak pencarian untuk semua berkas data. MENGAPA: pertanyaan "kata ini ada di berkas mana?" tidak perlu
    # membuka berkas satu per satu.
    with st.expander(pencarian.JUDUL):
        st.caption(pencarian.PENGANTAR)
        kata_cari = st.text_input("Kata kunci", placeholder=f"contoh: {pencarian.CONTOH}", key="cari_data")
        if kata_cari.strip():
            tabel_cari = muat_tabel_pencarian()
            hasil_cari = pencarian.cari(tabel_cari, kata_cari)
            (st.success if hasil_cari else st.info)(pencarian.teks_ringkasan(hasil_cari, kata_cari, len(tabel_cari)))
            if hasil_cari:
                st.dataframe(pd.DataFrame(pencarian.tabel_hasil(hasil_cari)), hide_index=True, width="stretch")
                for cocokan in hasil_cari:
                    st.markdown(pencarian.contoh_markdown(cocokan, kata_cari))
                st.download_button("⬇️ Unduh hasil pencarian (.csv)", pencarian.hasil_csv(hasil_cari),
                                   pencarian.nama_berkas_hasil(kata_cari), "text/csv", key="unduh_hasil_cari")
    with st.expander(cuplikan.JUDUL):
        st.caption(cuplikan.PENGANTAR)
        cuplikan_lama = cuplikan.muat_cuplikan()
        if cuplikan_lama is None:
            st.info(cuplikan.TANPA_CUPLIKAN)
        else:
            daftar_perubahan = cuplikan.bandingkan(cuplikan_lama, cuplikan.buat_cuplikan())
            pesan = st.warning if cuplikan.ada_perubahan(daftar_perubahan) else st.success
            pesan(cuplikan.teks_ringkasan(daftar_perubahan, cuplikan_lama.get("dibuat")))
            st.dataframe(pd.DataFrame(cuplikan.tabel_perubahan(daftar_perubahan)), hide_index=True, width="stretch")
            st.download_button("⬇️ Unduh laporan perubahan (.md)",
                               cuplikan.laporan_markdown(daftar_perubahan, cuplikan_lama.get("dibuat"), sitasi.PROYEK.judul),
                               cuplikan.nama_berkas_laporan(), "text/markdown", key="unduh_perubahan")

    # APA: kolom dari satu berkas data ditambahkan ke berkas lain lewat kode yang sama. MENGAPA: datanya terpecah ke
    # beberapa berkas, dan menggabungkannya di spreadsheet mudah menghilangkan atau melipatgandakan baris diam-diam.
    with st.expander(gabung_berkas.JUDUL):
        st.caption(gabung_berkas.PENGANTAR)
        gb_nama = list(muat_tabel_cetak(paket_data.tanda_isi()))
        if len(gb_nama) < 2:
            st.info(gabung_berkas.TANPA_DATA)
        else:
            gb_atas_kiri, gb_atas_kanan = st.columns(2)
            gb_utama = gb_atas_kiri.selectbox("Berkas utama", gb_nama, key="gabung_utama",
                                              index=gb_nama.index(gabung_berkas.BERKAS_KIRI))
            gb_opsi = [n for n in gb_nama if n != gb_utama]
            gb_pelengkap = gb_atas_kanan.selectbox(
                "Berkas pelengkap", gb_opsi, key="gabung_pelengkap",
                index=gb_opsi.index(gabung_berkas.BERKAS_KANAN) if gabung_berkas.BERKAS_KANAN in gb_opsi else 0,
            )
            gb_saran = {k.label: k for k in saran_kunci_gabung(paket_data.tanda_isi(), gb_utama, gb_pelengkap)}
            if not gb_saran:
                st.info(gabung_berkas.TANPA_KUNCI)
            else:
                gb_kunci = gb_saran[st.selectbox("Kolom yang dicocokkan (utama = pelengkap)", list(gb_saran),
                                                 key="gabung_kunci")]
                gb_cara = st.radio("Baris yang disimpan", gabung_berkas.CARA, horizontal=True, key="gabung_cara")
                try:
                    gb_hasil, gb_csv = susun_gabungan(paket_data.tanda_isi(), gb_utama, gb_pelengkap, gb_kunci.kiri,
                                                      gb_kunci.kanan, gb_cara)
                except ValueError as e:
                    st.info(f"Kedua berkas tidak bisa digabung: {e}.")
                else:
                    st.caption(gabung_berkas.teks_ringkasan(gb_hasil))
                    st.dataframe(gb_hasil.tabel.head(gabung_berkas.MAKS_TAMPIL), hide_index=True, width="stretch")
                    st.download_button("⬇️ Unduh hasil gabungan (.csv)", gb_csv,
                                       gabung_berkas.nama_berkas_csv(gb_utama, gb_pelengkap), "text/csv",
                                       key="unduh_gabungan")

    # APA: satu berkas data sebagai halaman HTML A4 yang siap dicetak. MENGAPA: mencetak aplikasinya langsung ikut
    # membawa menu dan tombol, dan tabelnya terpotong di tepi layar.
    with st.expander(halaman_cetak.JUDUL):
        st.caption(halaman_cetak.PENGANTAR)
        tabel_cetak = muat_tabel_cetak(paket_data.tanda_isi())
        if not tabel_cetak:
            st.info(halaman_cetak.TANPA_DATA)
        else:
            hc_nama = list(tabel_cetak)
            hc_berkas = st.selectbox(
                "Berkas data", hc_nama, key="cetak_berkas",
                index=hc_nama.index(halaman_cetak.BERKAS_CONTOH) if halaman_cetak.BERKAS_CONTOH in hc_nama else 0,
            )
            hc_df = tabel_cetak[hc_berkas]
            hc_kolom = st.multiselect("Kolom yang dicetak", list(hc_df.columns), halaman_cetak.kolom_bawaan(hc_df),
                                      key="cetak_kolom")
            hc_baris = st.radio("Baris pertama yang dicetak", halaman_cetak.PILIHAN_BARIS, horizontal=True,
                                index=halaman_cetak.PILIHAN_BARIS.index(halaman_cetak.BARIS_BAWAAN), key="cetak_baris")
            try:
                hc_cetak = halaman_cetak.siapkan(hc_df, hc_kolom, hc_baris)
            except ValueError as e:
                st.info(f"Halaman belum bisa dibuat: {e}.")
            else:
                st.caption(halaman_cetak.teks_ringkasan(hc_df, hc_cetak))
                st.download_button("⬇️ Unduh halaman cetak (.html)",
                                   susun_halaman_cetak(paket_data.tanda_isi(), hc_berkas, tuple(hc_kolom), hc_baris,
                                                       sitasi.hari_ini()),
                                   halaman_cetak.nama_berkas_html(hc_berkas), "text/html", key="unduh_cetak")

    # APA: semua berkas tabel di data/ dalam satu buku kerja Excel, satu lembar per berkas plus lembar Daftar isi.
    # MENGAPA: banyak orang lebih nyaman mengolah angka di spreadsheet daripada membuka belasan CSV satu per satu.
    with st.expander(ekspor_excel.JUDUL):
        st.caption(ekspor_excel.PENGANTAR)
        daftar_excel, buku_excel = muat_ekspor_excel(paket_data.tanda_isi())
        st.caption(ekspor_excel.teks_ringkasan(daftar_excel))
        if daftar_excel:
            st.dataframe(ekspor_excel.tabel_daftar(daftar_excel), hide_index=True, width="stretch")
            st.download_button("⬇️ Unduh semua tabel (.xlsx)", buku_excel, ekspor_excel.nama_berkas_excel(),
                               "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="unduh_excel")

    # APA: semua berkas data plus kamus, sumber, sitasi, dan lisensi dalam satu ZIP. MENGAPA: orang yang ingin
    # mengolah ulang angkanya cukup mengunduh sekali, lalu bisa mengecek keasliannya lewat MANIFEST.csv.
    with st.expander(paket_data.JUDUL):
        st.caption(paket_data.PENGANTAR)
        isi_paket, zip_paket = muat_paket_data(paket_data.tanda_isi())
        st.caption(paket_data.teks_ringkasan(isi_paket))
        st.dataframe(pd.DataFrame(paket_data.tabel_isi(isi_paket)), hide_index=True, width="stretch")
        if isi_paket:
            st.download_button("⬇️ Unduh paket data (.zip)", zip_paket, paket_data.nama_berkas_zip(), "application/zip",
                               key="unduh_paket_data")

    # APA: glosarium yang bisa dicari. MENGAPA: banyak singkatan teknis; pembaca baru bisa langsung mencari artinya.
    with st.expander(sitasi.JUDUL):
        st.markdown(sitasi.PENGANTAR)
        gaya_sitasi = st.radio("Gaya kutipan", sitasi.GAYA, horizontal=True, key="gaya_sitasi")
        tanggal_akses = sitasi.hari_ini()
        st.code(sitasi.sitasi_proyek(gaya_sitasi, tanggal_akses), language=sitasi.bahasa_kode(gaya_sitasi),
                wrap_lines=True)
        st.markdown("**Sumber data asli**")
        st.dataframe(pd.DataFrame(sitasi.tabel_sumber()), hide_index=True, width="stretch",
                     column_config={"Tautan": st.column_config.LinkColumn("Tautan")})
        st.code(sitasi.sitasi_sumber(gaya_sitasi, tanggal_akses), language=sitasi.bahasa_kode(gaya_sitasi),
                wrap_lines=True)
        st.download_button("⬇️ Unduh semua kutipan (.bib)", sitasi.berkas_bib(tanggal_akses),
                           sitasi.nama_berkas_bib(), "application/x-bibtex", key="unduh_bib")
    with st.expander("💡 Semua tips"):
        st.caption("Tips yang sama tampil bergiliran di atas setiap tab, satu per hari.")
        st.markdown(panduan.tips_markdown(LABEL_TAB))
    with st.expander("📖 Glosarium istilah"):
        kueri_istilah = st.text_input("Cari istilah", placeholder="contoh: ontologi", key="cari_istilah")
        # Tipe objek dari src/ontologi.py ikut masuk glosarium, jadi tipe baru otomatis terjelaskan.
        isi_glosarium = {**glosarium.GLOSARIUM, **glosarium.istilah_dari_ontologi(TIPE_OBJEK)}
        hasil_istilah = glosarium.cari_istilah(kueri_istilah, isi_glosarium)
        if not hasil_istilah:
            st.caption("Istilah tidak ditemukan. Coba kata lain.")
        for istilah, arti in hasil_istilah:
            st.markdown(f"**{istilah}**: {arti}")
        st.download_button("⬇️ Unduh glosarium (.md)", glosarium.glosarium_markdown(isi_glosarium), "glosarium.md", "text/markdown",
                           key="unduh_glosarium")

    st.subheader("Cara kerja")
    st.graphviz_chart(
        'digraph alur { rankdir=LR; bgcolor="transparent"; node [shape=box style="rounded,filled" fillcolor="#141b2d" fontcolor="#e6edf3" '
        'color="#3b4863" fontname="Helvetica" fontsize=11]; edge [color="#7d8aa0"];\n'
        'gen [label="scripts/bangun_data.py\\nreferensi nyata + generator sintetis"];\n'
        'csv [label="data/*.csv\\n7 tabel objek + 2 tabel penghubung" shape=cylinder];\n'
        'onto [label="src/ontologi.py\\ntipe objek · properti · tipe tautan" fillcolor="#3a2f0b" color="#fbbf24"];\n'
        'db [label="src/basis_data.py\\nSQLite in-memory, akses generik"];\n'
        'q [label="src/kueri.py\\npertanyaan → himpunan objek → SQL"];\n'
        'g [label="src/graf.py\\nBFS + networkx + Plotly"];\n'
        'a [label="src/aksi.py\\naksi + jejak audit"];\n'
        'ui [label="app.py\\nObjects · Graph · Ask · SQL" fillcolor="#0f2a3a" color="#22d3ee"];\n'
        'gen -> csv -> db; onto -> db; onto -> q; onto -> g; db -> q; db -> g; q -> ui; g -> ui; a -> ui; db -> ui; }',
        width="stretch")
    st.markdown(
        "| Istilah Foundry | Di proyek ini | File |\n|---|---|---|\n"
        "| Object type | `TipeObjek` (Provinsi, Pelabuhan, Kapal, …) | `src/ontologi.py` |\n"
        "| Property | `Properti` dengan tipe teks/angka/tanggal/kategori | `src/ontologi.py` |\n"
        "| Link type | `TipeTautan` dengan label dua arah dan kolom penyimpan | `src/ontologi.py` |\n"
        "| Backing dataset | tabel SQLite yang dimuat dari CSV | `src/basis_data.py` |\n"
        "| Object view | kartu objek + tautan per tipe + tombol pivot | `app.py` (tab Objects) |\n"
        "| Object set / search around | `Rencana` dari pertanyaan: target, pivot, filter | `src/kueri.py` |\n"
        "| Graph explorer | BFS dari akar, gambar Plotly | `src/graf.py` |\n"
        "| Action + audit | `DefinisiAksi`, `CatatanAudit` | `src/aksi.py` |\n"
    )
    st.markdown("**Modul**")
    st.markdown(
        "| Modul | Yang dilakukan |\n|---|---|\n"
        "| `scripts/bangun_data.py` | Menulis data referensi nyata dan membangkitkan data operasional sintetis dengan seed tetap |\n"
        "| `src/ontologi.py` | Mendefinisikan skema; BFS jalur antar tipe; diagram DOT |\n"
        "| `src/basis_data.py` | Memuat CSV ke SQLite; pencarian, tetangga, konsol SQL aman, cek integritas |\n"
        "| `src/kueri.py` | Perencana pertanyaan: entitas, tipe target, maksud, jalur, SQL, kalimat jawaban |\n"
        "| `src/graf.py` | Subgraf BFS, tata letak, gambar Plotly, ringkasan |\n"
        "| `src/aksi.py` | Definisi aksi, validasi parameter, jejak audit |\n"
        "| `app.py` | UI Streamlit: sidebar, tujuh tab, learning mode |\n"
    )
    belajar(
        "Kalau kamu ingin **menambah tipe objek baru** (misalnya *Smelter*): (1) tambahkan daftar referensinya di `scripts/bangun_data.py` dan "
        "jalankan ulang, (2) daftarkan `TipeObjek(\"smelter\", ...)` plus `TipeTautan` yang menghubungkannya (misalnya Smelter —memproses→ Komoditas, "
        "Smelter —terletak di→ Provinsi) di `src/ontologi.py`, (3) jalankan `pytest`. Tab Objects, Graph, Ask, dan SQL otomatis mengenalnya, "
        "termasuk pertanyaan seperti *smelter di Sulawesi Tengah*."
    )

# APA: objek yang sedang dibuka ditulis ke URL di akhir setiap putaran. MENGAPA: alamat halaman bisa disalin untuk
# membagikan objek itu; objek bawaan tidak ditulis supaya tautan tetap pendek.
tipe_url, id_url = st.session_state["objek"]
tautan.terapkan(st.query_params, tautan.buat_params({"objek": f"{tipe_url}:{id_url}"}, {"objek": "pelabuhan:IDBPN"}),
                ["objek"])
st.sidebar.caption("🔗 Objek yang sedang dibuka tersimpan di alamat halaman. Salin URL untuk membagikannya.")
