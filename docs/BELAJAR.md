# Belajar dari Ontology Playground

Panduan ini menjelaskan konsep di balik proyek, dari apa itu ontologi sampai cara pertanyaan berubah menjadi SQL.
Setiap bagian menunjuk ke file dan fungsi yang bisa kamu buka sambil membaca.

## 1. Apa itu ontologi (versi Palantir)

Dalam filsafat, ontologi adalah studi tentang "apa yang ada". Dalam Palantir Foundry, **ontology** adalah lapisan
perangkat lunak yang mendeskripsikan dunia sebuah organisasi sebagai *objek* dan *tautan*, lalu menempelkannya pada
data mentah:

| Konsep | Arti | Contoh di proyek ini |
|---|---|---|
| **Object type** | Jenis benda yang ada di dunia itu | Pelabuhan, Kapal, Komoditas, Perusahaan, Provinsi, Pelayaran, Insiden |
| **Property** | Atribut sebuah objek, dengan tipe | Kapal punya `dwt` (angka), `bendera` (kategori), `tahun_dibangun` (angka) |
| **Link type** | Relasi bernama antar dua tipe objek, dibaca dua arah | Kapal *dimiliki oleh* Perusahaan; Perusahaan *memiliki kapal* Kapal |
| **Backing dataset** | Tabel sumber yang "mendukung" tipe objek | tabel SQLite `kapal` dimuat dari `data/kapal.csv` |
| **Object set** | Himpunan objek hasil pencarian atau pivot | "semua Kapal yang dimiliki Perusahaan X" |
| **Search around** | Melompat dari satu himpunan ke himpunan lain lewat tautan | dari Pelabuhan → Pelayaran → Kapal → Perusahaan |
| **Action** | Perubahan terkendali pada objek, tercatat | "tandai kapal untuk pemeriksaan" |

Mengapa ini bernilai? Karena **semua aplikasi di atasnya tidak perlu tahu nama tabel**. Penjelajah objek, graf, pencarian,
dan tanya-jawab cukup membaca definisi ontologi. Menambah tipe objek baru berarti menambah definisi, bukan mengubah
setiap aplikasi.

## 2. Memodelkan ontologi dalam kode

Buka `src/ontologi.py`. Ada tiga dataclass:

```python
Properti(nama="dwt", label="Bobot mati (DWT)", tipe="angka", satuan="ton")

TipeObjek(id="kapal", label="Kapal", ikon="🚢", warna="#60a5fa", properti=(...),
          sinonim=("kapal", "vessel", "ship", "tanker"), kolom_alias="alias")

TipeTautan(id="kapal_dimiliki_oleh", label="dimiliki oleh", label_balik="memiliki kapal",
           sumber="kapal", tujuan="perusahaan",
           tabel="kapal", kolom_sumber="id", kolom_tujuan="pemilik_id", kardinalitas="N:1")
```

Kuncinya ada di `TipeTautan`: ia tidak hanya menyebut *makna* ("dimiliki oleh"), tetapi juga *di mana relasi itu
disimpan*. Ada dua pola:

- **N:1 dengan kolom penunjuk** (foreign key): tabelnya adalah tabel sumber sendiri, `kolom_sumber="id"`, `kolom_tujuan`
  adalah kolom penunjuk. Contoh: `kapal.pemilik_id`, `pelayaran.asal_id`.
- **N:N dengan tabel penghubung**: tabelnya tabel terpisah berisi dua kolom id. Contoh: `komoditas_provinsi`
  (`komoditas_id`, `provinsi_id`).

Karena keduanya dideskripsikan dengan tiga nama yang sama (`tabel`, `kolom_sumber`, `kolom_tujuan`), satu SQL generik
cukup untuk semua tautan:

```sql
SELECT t.* FROM {tujuan} t
JOIN {tabel} r ON r.{kolom_tujuan} = t.id
WHERE r.{kolom_sumber} = ?
```

Itulah isi `basis_data.tetangga()`. Fungsi itu dipakai object view (tab Objects), BFS graf, dan mesin tanya-jawab.

Catatan desain lain:

- `sinonim` adalah kata dalam pertanyaan yang menunjuk tipe ini ("kapal", "vessel"). Tes memastikan tidak ada sinonim
  yang dipakai dua tipe.
- `kata_kunci` pada tautan adalah kata yang membantu memilih tautan ketika dua tipe dihubungkan lebih dari satu tautan
  ("dari" → berangkat dari, "ke" → tiba di).
- Tautan ke tipe sendiri (`perusahaan_anak_dari`) dibaca dua arah: "anak usaha dari" dan "induk dari".

## 3. SQLite sebagai backing store

`src/basis_data.py` memuat setiap CSV ke SQLite **in-memory** dengan `pandas.DataFrame.to_sql`, membuat indeks pada
setiap kolom penunjuk, lalu menyalakan `PRAGMA query_only = 1` supaya koneksi tidak bisa menulis. Semua modul lain
memakai koneksi yang sama; di Streamlit koneksi itu dibungkus `st.cache_resource` supaya dibangun sekali per proses.

Mengapa SQLite dan bukan DuckDB atau Postgres? Karena bawaan Python, tanpa instalasi, dan SQL yang dihasilkan bisa
ditampilkan apa adanya ke pengguna. Untuk ribuan baris, kecepatannya lebih dari cukup.

`cek_integritas()` memeriksa bahwa setiap kolom penunjuk menunjuk id yang ada. Inilah "referential integrity" yang di
Foundry dijaga saat *object sync*. Di sini dijalankan di tab Data & Sources dan di tes.

## 4. Graf skema dan BFS

Ada dua graf yang mudah tertukar:

1. **Graf skema**: simpulnya *tipe objek*, sisinya *tipe tautan*. Hanya 7 simpul dan 15 sisi. Dipakai untuk mencari
   jalur antar tipe: dari Kapal ke Provinsi lewat apa? (`ontologi.jalur_terpendek`, BFS biasa dengan `collections.deque`.)
2. **Graf instans**: simpulnya *objek* (KPL-001, Balikpapan, ...), sisinya *tautan nyata*. Ribuan simpul. Dipakai tab
   Graph (`graf.subgraf`, BFS dari satu objek sampai kedalaman N, dengan batas simpul agar tidak meledak).

BFS (breadth-first search) menjelajah lapis demi lapis: semua tetangga jarak 1, lalu jarak 2, dan seterusnya. Karena
itu jalur pertama yang menemukan tujuan pasti yang terpendek.

```python
antrean = deque([[dari]])
dikunjungi = {dari}
while antrean:
    jalur = antrean.popleft()
    for lanjut in tetangga_tipe(jalur[-1]):
        if lanjut == ke:
            return jalur + [lanjut]
        if lanjut not in dikunjungi:
            dikunjungi.add(lanjut)
            antrean.append(jalur + [lanjut])
```

Untuk graf instans, `networkx.spring_layout` menata simpul: simpul yang terhubung saling tarik, yang tidak saling tolak.
Plotly menggambarnya sebagai satu trace per tipe tautan (garis) dan satu trace per tipe objek (titik), sehingga legenda
otomatis rapi dan klik simpul bisa ditangkap lewat `customdata`.

## 5. Dari pertanyaan ke SQL tanpa model bahasa

`src/kueri.py` adalah bagian paling menarik. Pertanyaan *"Kapal berbendera asing mana yang mengangkut nikel?"* diproses
begini:

1. **Entitas.** `indeks_entitas()` membangun daftar semua nama, alias, dan id objek, diurutkan dari yang terpanjang.
   Pencocokan dilakukan dengan regex berbatas kata, dan teks yang cocok dihapus supaya tidak dihitung dua kali.
   Hasil: `nikel` → Komoditas `nikel`.
2. **Tipe target.** Sisa teks dipindai dengan sinonim tipe objek. "kapal" → target Kapal. Kalau ada beberapa tipe, tipe
   yang diikuti kata tanya ("mana", "apa", "dengan") menjadi target.
3. **Maksud.** Ada "berapa"? → hitung. "terbanyak"? → peringkat. "terbesar", "tertua"? → urut properti. Tidak ada tipe
   tetapi ada entitas? → detail objek.
4. **Jalur.** BFS skema dari Kapal ke Komoditas: `kapal → pelayaran → komoditas` (dua lompatan). Kalau ada beberapa
   jalur dengan panjang sama, yang tautannya cocok dengan kata petunjuk atau melewati tipe yang disebut dalam pertanyaan
   mendapat skor lebih tinggi.
5. **Filter.** Nilai kategori yang muncul dalam teks dicocokkan ke properti kategori tipe yang ada di jalur ("asing" →
   `kapal.bendera <> 'Indonesia'`; "tanker" → `kapal.jenis = 'tanker'`; tahun empat digit → kolom tanggal/tahun).
6. **SQL.** `susun_sql()` menulis JOIN per langkah jalur. Untuk kolom penunjuk di tabel sumber: `JOIN b ON b.id = a.fk`;
   di tabel tujuan: `JOIN b ON b.fk = a.id`; tabel penghubung: dua JOIN; dua tautan sekaligus (asal atau tujuan):
   `b.id IN (a.asal_id, a.tujuan_id)`.

```sql
SELECT DISTINCT a0.*
FROM kapal a0
  JOIN pelayaran a1_1 ON a1_1.kapal_id = a0.id
  JOIN komoditas a1_2 ON a1_2.id = a1_1.komoditas_id
WHERE a1_2.id = ?
  AND a0.bendera <> ?
ORDER BY a0.nama
LIMIT 50
```

Tiga trik yang membuatnya terasa pintar padahal sederhana:

- **Penjelas vs target.** Pada "berapa insiden kapal Celebes Sentosa 8", kata "kapal" menempel pada entitas bertipe
  Kapal, jadi ia hanya penjelas; targetnya Insiden.
- **Pivot keberadaan.** Pada "kapal tertua yang pernah mengalami insiden tingkat tinggi", Insiden disebut tanpa nama.
  Mesin tetap menambahkannya ke jalur (tanpa `WHERE id = ?`) supaya filter `tingkat = tinggi` punya tempat.
- **Konteks.** Kalau pertanyaan tidak menyebut objek tetapi memuat "itu", "tersebut", "-nya", entitas dari pertanyaan
  sebelumnya dipakai lagi.

Batasnya juga jelas: mesin ini hanya memahami pola yang diprogramkan. Pertanyaan "mengapa" atau perbandingan dua
himpunan tidak bisa dijawab. Di situlah model bahasa berguna, bukan untuk menghitung, tetapi untuk menerjemahkan
pertanyaan bebas menjadi `Rencana` terstruktur yang sama. Proyek talk-to-the-data memakai pola itu.

## 6. Aksi dan jejak audit

Di Foundry, pengguna tidak mengubah tabel langsung. Mereka menjalankan **Action** yang punya definisi: objek apa yang
boleh menerimanya, parameter apa yang wajib, nilai apa yang sah. Setiap eksekusi tercatat (siapa, kapan, apa).
`src/aksi.py` meniru ini: `DefinisiAksi` + `jalankan()` yang memvalidasi lalu menambah `CatatanAudit`. Jejaknya disimpan
di `st.session_state`, bukan di basis data, supaya setiap pengunjung aplikasi punya ruang kerja sendiri dan basis data
tetap read-only.

## 7. Data sintetis yang jujur

Generator di `scripts/bangun_data.py` sengaja memisahkan data **nyata** (provinsi, pelabuhan, komoditas, operator) dari
data **sintetis** (perusahaan swasta, kapal, pelayaran, insiden). Yang sintetis tetap mengikuti aturan dunia nyata:
kapal curah mengangkut batu bara, bukan garmen; batu bara berangkat dari Kalimantan Timur, bukan Bali; rute domestik
hanya kapal berbendera Indonesia (cabotage). Dengan `random.Random(42)` hasilnya selalu sama, dan tes membandingkan
keluaran skrip dengan CSV yang di-commit. Kejujuran ini penting di README dan di aplikasi: pembaca harus tahu angka mana
yang bisa dikutip dan mana yang hanya ilustrasi.

## 8. Cara kode ini disusun

| Lapisan | File | Tanggung jawab |
|---|---|---|
| Skema | `src/ontologi.py` | definisi + navigasi skema |
| Penyimpanan | `src/basis_data.py` | SQLite, akses generik |
| Logika | `src/kueri.py`, `src/graf.py`, `src/aksi.py` | tanya-jawab, graf, aksi |
| UI | `app.py` | Streamlit, tanpa logika bisnis |
| Data | `scripts/bangun_data.py`, `data/` | generator + hasil |
| Uji | `tests/` | 79 tes, dijalankan CI |

Aturan yang dijaga: `app.py` tidak pernah menulis nama tabel; modul logika tidak pernah memanggil Streamlit. Dengan begitu
semua logika bisa diuji dengan `pytest` tanpa browser.

## 9. Tips yang bergilir tanpa angka acak

Tips di atas setiap tab (`src/panduan.py`) berganti setiap hari, tetapi tidak memakai `random`. Indeksnya dihitung dari
tanggal:

```python
geser = sum(map(ord, kunci_halaman(halaman)))       # setiap tab punya geseran sendiri
tip = daftar[(tanggal.toordinal() + geser) % len(daftar)]
```

`toordinal()` mengubah tanggal menjadi bilangan bulat yang naik satu setiap hari, dan sisa bagi (`%`) membuatnya
berputar di dalam daftar. Hasilnya **deterministik**: tanggal yang sama selalu memberi tips yang sama, jadi tips tidak
melompat setiap kali Streamlit menjalankan ulang skrip, dan tes bisa memastikan semua tips akan muncul dalam
`len(daftar)` hari berturut-turut. Geseran per tab mencegah semua tab menampilkan tips nomor sama di hari yang sama.

Dua detail kecil yang mudah terlewat:

- **Zona waktu.** Server Streamlit Cloud berjalan dalam UTC. Tanpa `ZoneInfo("Asia/Jakarta")`, tips akan berganti pukul
  07.00 WIB, bukan tengah malam.
- **Kunci tanpa emoji.** Label tab seperti `"🕸️ Graph"` diubah dulu menjadi `"graph"` oleh `kunci_halaman()`, sehingga
  ikon tab bisa diganti tanpa menyentuh daftar tips. Emoji bendera dan *variation selector* (`U+FE0F`) bukan huruf
  atau angka, jadi cukup dibuang dari depan sampai bertemu karakter pertama yang `isalnum()`.

Latihan: tambahkan tips ketiga untuk tab **🧪 SQL**, lalu jalankan `pytest tests/test_panduan.py`. Coba juga tulis
tips sepanjang 200 karakter dan lihat tes mana yang gagal.

## 10. Mengutip data dengan benar

Aplikasi ini memakai data nyata (BPS, UN/LOCODE) dan data sintetis. Siapa pun yang memakai angkanya perlu tahu
mana yang mana dan dari mana asalnya. Karena itu ada `src/sitasi.py`:

- `PROYEK` dan `SUMBER` menyimpan metadata di satu tempat: judul, penerbit, tautan, tahun, lisensi, dan jenis.
- `apa_sumber` / `bibtex_sumber` mengubah metadata menjadi kutipan gaya APA dan entri BibTeX. Karakter khusus
  LaTeX (`#`, `&`, `%`, `_`) di-*escape* oleh `escape_bibtex` agar berkas `.bib` tetap bisa dikompilasi.
- `periksa_sumber` menolak kunci ganda, tautan tanpa `http(s)://`, dan tahun yang tidak masuk akal. Tesnya gagal
  begitu ada sumber baru yang ditulis asal-asalan.
- `teks_cff` menulis `CITATION.cff` (Citation File Format 1.2.0). GitHub membaca berkas ini dan menampilkan tombol
  **Cite this repository**. Tes memastikan isi berkas selalu sama dengan keluaran fungsi, jadi metadata tidak
  pernah tertinggal di dua tempat.

Latihan: tambahkan gaya kutipan ketiga (misalnya IEEE) ke `GAYA`, lalu tulis tesnya lebih dulu.

## 11. Mendeteksi data yang berubah diam-diam

Berkas di `data/` bisa berubah tanpa ada yang sadar: skrip pembaruan jalan, kolom ditambah, atau baris terhapus.
`src/cuplikan.py` menjawabnya dengan ide sederhana dari dunia *data engineering*: simpan **cuplikan** (snapshot)
keadaan setiap berkas, lalu bandingkan dengan keadaan sekarang.

Satu cuplikan per berkas hanya berisi empat hal:

| Kunci    | Isi                                    | Gunanya                                   |
|----------|----------------------------------------|-------------------------------------------|
| `baris`  | jumlah baris data (tanpa header)       | tahu data bertambah/berkurang berapa      |
| `kolom`  | daftar kolom atau kunci                | tahu skema berubah                        |
| `ukuran` | ukuran berkas dalam byte               | pembanding kasar untuk berkas biner       |
| `sidik`  | 12 huruf pertama SHA-256 dari isinya   | tahu isinya berubah walau baris dan kolom tetap |

Kenapa pakai SHA-256, bukan menyimpan seluruh isi lama? Karena sidik itu kecil dan **deterministik**: isi yang
sama selalu menghasilkan sidik yang sama, dan satu byte yang berubah menghasilkan sidik yang sama sekali berbeda.
Itu cukup untuk menjawab "berubah atau tidak" tanpa menyimpan salinan data.

`bandingkan(lama, baru)` lalu memetakan setiap nama berkas ke salah satu dari empat jenis: `baru`, `hilang`,
`berubah`, `sama`. Perhatikan urutan hasilnya dibuat tetap (yang paling perlu dilihat lebih dulu, lalu abjad),
supaya tabel di aplikasi tidak melompat-lompat setiap dimuat ulang.

Coba sendiri:

```bash
python -m src.cuplikan --cek    # bandingkan tanpa menulis apa pun
python -m src.cuplikan          # terima keadaan sekarang sebagai cuplikan baru
```

Tambahkan satu baris ke `data/insiden.csv`, jalankan `--cek` lagi, dan lihat berkas itu ditandai `✏️ berubah`
dengan keterangan `+1 baris`. Pola yang sama (cuplikan kecil + perbandingan) dipakai alat seperti dbt, Great
Expectations, dan pengecekan skema di pipeline data sungguhan.

## 12. Mencari satu kata di semua berkas sekaligus

Sepuluh berkas CSV di `data/` saling terkait, dan pertanyaan yang paling sering muncul sederhana: "kata ini ada
di berkas mana?". `src/pencarian.py` menjawabnya tanpa basis data: semua berkas dimuat sebagai tabel teks, lalu
kata kunci dicari di setiap kolom.

Tiga keputusan kecil di dalamnya layak ditiru:

| Keputusan | Alasannya |
|-----------|-----------|
| semua sel dibaca sebagai `str` (`dtype=str`, `keep_default_na=False`) | angka `007` tetap `007`, sel kosong tetap `""`, dan tidak ada `NaN` yang berubah jadi teks `nan` |
| kata kunci dan isi sel sama-sama dirapikan (huruf kecil, aksen dibuang, spasi dipadatkan) | `Jákarta`, `JAKARTA`, dan `jakarta` dianggap sama; pembaca tidak perlu tahu ejaan persis di data |
| pencarian memakai operasi vektor pandas (`Series.str.contains(..., regex=False)`) | satu panggilan per kolom, bukan satu panggilan per sel; `regex=False` supaya titik dan kurung dicari apa adanya |

Hasil per berkas dibungkus `Cocokan`: jumlah baris cocok, kolom mana saja yang memuat kata itu (urut jumlah
menurun), dan beberapa contoh baris. Daftar hasil diurutkan menurut baris cocok terbanyak lalu nama berkas, jadi
urutannya **deterministik**: dua pencarian yang sama selalu memberi tabel yang sama.

Coba sendiri dari terminal:

```bash
python -c "from src import pencarian; print(pencarian.tabel_hasil(pencarian.cari_di_data('Palantir')))"
```

Di aplikasi, kotak **🔍 Cari di semua data** memanggil `muat_semua()` sekali lewat `st.cache_data`, lalu `cari()`
setiap kali kata kuncinya berubah. Memuat sekali dan mencari berkali-kali adalah pola yang sama dengan membangun
indeks di basis data: biaya mahalnya dibayar di depan, pencariannya murah.

## 13. Membandingkan dua periode tanpa menulis ulang analisis

Setelah data bisa dicari (bab 12), pertanyaan berikutnya hampir selalu soal waktu: "pelayaran bulan ini lebih
banyak dari bulan lalu?" `src/dua_periode.py` menjawabnya untuk berkas mana pun di `data/`, dan ada tiga ide yang
layak dipelajari dari dalamnya.

**Kolom waktu dikenali dari isinya, bukan dari daftar nama.** `jenis_kolom` mencoba membaca tiap kolom sebagai
angka lalu sebagai tanggal; kolom disebut `tahun` kalau isinya bilangan bulat 1800–2100 dengan nama berbau tahun,
`epoch` kalau stempel waktu Unix (detik atau milidetik), dan `tanggal` kalau 80% isinya lolos `pd.to_datetime`.
Ambang 80% itu sengaja: satu-dua sel rusak tidak boleh membuat seluruh kolom tidak terbaca, tetapi kolom teks
yang kebetulan memuat satu tanggal juga tidak boleh ikut dianggap waktu.

**Periode dibentuk dengan `Series.dt.to_period`, lalu disaring yang ada isinya.** Satu baris kode mengubah
tanggal menjadi tahun, bulan, minggu, hari, atau jam (`freq` `Y`, `M`, `W-SUN`, `D`, `h`), dan `value_counts`
langsung memberi tahu periode mana yang benar-benar punya baris. Periode kosong tidak ditawarkan ke pengguna,
sehingga perbandingan bawaan (dua periode terakhir) selalu bermakna.

**Persentase perubahan punya kasus tepi yang harus eksplisit.** Pembagi nol (periode A tanpa isi) menghasilkan
`None`, bukan tak hingga; rata-rata periode kosong juga `None`, bukan nol, karena "tidak ada data" berbeda dari
"nilainya nol". Kolom pengenal seperti `id`, `kode`, `imo`, dan `mmsi` serta koordinat sengaja tidak dijumlahkan:
angkanya memang angka, tetapi jumlahnya tidak berarti apa-apa.

Coba di terminal: `python -m src.dua_periode data/pelayaran.csv berangkat bulan 2026-10 2026-11`, lalu ganti
satuannya menjadi `minggu` dan perhatikan bagaimana labelnya berubah.

## 14. Klasemen: mengurutkan dengan benar itu tidak sesederhana `sort_values`

Setelah dua periode bisa dibandingkan (bab 13), pertanyaan berikutnya adalah "siapa yang paling besar?".
`src/klasemen.py` menjawabnya untuk berkas mana pun di `data/`, dan ada tiga keputusan di dalamnya yang layak ditiru.

**Kolom kategori dikenali dari isinya, dengan daftar pengecualian yang eksplisit.** Kolom teks dengan 2–500 nilai
berbeda dianggap kategori, tetapi tautan, keterangan panjang, pengenal (`id`, `imo`, `callsign`), kode ISO, dan
kolom terjemahan (`nama_en`) dilewati lewat satu pola regex yang diberi komentar. Daftar pengecualian yang bisa
dibaca lebih baik daripada ambang statistik yang "kebetulan cocok", karena saat salah tebak kita tahu persis mana yang
harus diubah.

**Peringkat memakai aturan kompetisi, bukan nomor urut.** `Series.rank(method="min")` memberi dua kategori bernilai
sama posisi yang sama dan melompati posisi berikutnya (1, 1, 3), persis seperti klasemen liga. Nomor urut biasa
(`range`) akan memaksa salah satu "kalah" hanya karena namanya lebih dulu secara alfabet. Pengurutan sekundernya
tetap nama, supaya hasilnya stabil setiap kali dijalankan.

**Yang dibuang harus dihitung.** Baris tanpa kategori tidak hilang diam-diam: jumlahnya ikut di ringkasan
("3 baris tanpa bendera diabaikan"). Kategori di luar N teratas dilipat menjadi satu baris "lainnya" supaya pangsa
yang ditampilkan tetap berjumlah 100 %, dan pangsa sengaja tidak dihitung untuk rata-rata atau maksimum karena
menjumlahkan rata-rata tidak bermakna.

Coba di terminal: `python -m src.klasemen data/kapal.csv bendera total dwt 5`, lalu ganti ukurannya menjadi
`rata-rata` dan perhatikan kolom pangsa menghilang.

## 15. Menyaring tabel: tiga jenis kolom, satu topeng boolean

Klasemen (bab 14) menjawab "siapa yang paling besar", tetapi sering kali kebutuhannya lebih sederhana: "tunjukkan
hanya tanker di atas 50.000 DWT". `src/penyaring.py` melakukannya untuk berkas mana pun di `data/`, dan ada tiga
keputusan di dalamnya yang layak ditiru.

**Jenis kolom menentukan bentuk syaratnya, dan jenisnya dibaca dari isi, bukan dari `dtype`.** Kolom yang 80 % selnya
terbaca lewat `pd.to_numeric(errors="coerce")` dianggap angka dan disaring dengan rentang; kolom teks dengan 30 nilai
berbeda atau kurang dianggap kategori dan disaring dengan daftar pilihan; sisanya teks bebas yang disaring dengan
potongan kata. Mengandalkan `dtype` saja akan salah pada CSV yang satu selnya berisi "n/a" di tengah kolom angka.

**Setiap syarat menjadi satu topeng boolean, lalu semuanya digabung dengan `&`.** `cocok()` mengembalikan `Series`
True/False sepanjang tabel, `topeng()` mengalikannya, dan `terapkan()` tinggal mengindeks. Pola ini membuat syarat
baru mudah ditambah tanpa menyentuh yang lama, dan sel kosong otomatis tidak lolos karena perbandingan dengan NaN
selalu False. Indeks asli tabel dipertahankan, jadi hasil saringan masih bisa dicocokkan kembali ke sumbernya.

**Sintaks teks kecil membuat fitur yang sama bisa dipakai dari terminal dan diuji tanpa Streamlit.** `kolom=a..b`,
`kolom=a|b`, dan `kolom~kata` diurai oleh `urai()` menjadi `Syarat` yang persis sama dengan yang dibuat widget, sehingga
tes cukup membandingkan hasil keduanya. Normalisasi teksnya (huruf kecil, tanpa aksen) dipinjam dari modul pencarian,
bukan ditulis ulang.

Coba di terminal: `python -m src.penyaring data/kapal.csv "jenis=tanker" "dwt=50000..200000"`, lalu ganti syarat
pertama menjadi `jenis~tank` dan perhatikan hasilnya sama walau sintaksnya berbeda.
