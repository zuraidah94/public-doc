# Studio Watak (hf233): audit dan reka bentuk

Rujukan pemilik: skrin "Character Studio" dalam permainan lain (rujukan sahaja; tiada gambar, nama atau aset daripadanya dalam repo).
Matlamat: ciri yang serupa dalam Rumah Kita HF (2D lukisan tangan, Malaysia). Dokumen ini menulis apa yang SUDAH ADA, apa yang SEBAHAGIAN,
apa yang TIADA, kos dan risiko, serta apa yang tidak boleh dibuat kerana watak ialah helaian lukisan tangan bertopeng.

## 1. Fakta teknikal yang menentukan segalanya

- Pencipta watak = "Ubah rupa" / "Cipta Teman" (`openCAC`, `renderCAC`, `cacPane`, `cacPane2`). Datanya satu objek `cac.ap` (disalin daripada `sim.ap`, ditulis semula oleh "Simpan rupa").
  Medan: `skin, face, jaw, eye, eyeSize, eyeGap, eyeColor, brow, browW, nose, noseSize, lips, mouthW, lipColor, lipstick, liner, blush, facial, freckles, mark, glasses, earrings, hat, hair, hairColor, hijab, hijabColor, height, build, shape, btype, lashes, smile, wear, casual{top,topC,bottom,botC,pat,shoe,bag,hacc,accM}, work, trad, sleep, mu{...}`.
- Hampir semua watak (termasuk kanak-kanak dan Teman rawak) ialah **muka dan badan lukisan tangan**: helaian (sheet) PNG/webp + topeng kulit/rambut/pakaian, diwarnakan semula oleh kod (`pntHead`, §10, §132).
  Helaian itu TIDAK boleh dibengkokkan: bentuk muka, rahang, bentuk mata, hidung, bibir dan kening yang dilukis dalam helaian tidak berubah bila slider digerakkan.
  Pencipta sedia ada (§131, kelas `hfrx`) sudah menyembunyikan kawalan yang tidak mengubah lukisan, dan menulis "hanya pilihan yang mengubah lukisannya ditunjukkan di sini".
  Kawalan bentuk (`face, jaw, eye, brow, nose, lips`) hanya berkesan pada avatar lukisan kod (SVG `headSVG`), yang kini hanya digunakan bila lukisan tangan belum sampai atau tidak ada.
- Maka **slider bentuk muka 3D sebenar TIDAK MUNGKIN**, dan slider bentuk pada muka lukisan tangan akan berpura-pura. Pendekatan jujur yang dipakai: kad pratetap, warna melalui topeng, solek yang dilukis pada titik muka (`muPaint`), gaya muka lukisan lain (tab Gaya), rambut/tudung/pakaian yang memang dilukis semula.
- `game.js` dijana (`tools/patch.py` + `tools/splice.py` memasukkan `tools/rk-hf-layer.js`); kod baharu di §800+ di hujung lapisan, setiap kepingan di sebalik bendera `RKHF.*`.

## 2. Jadual ciri rujukan

| Ciri rujukan | Status | Apa yang ada / apa yang kurang | Kos / risiko |
|---|---|---|---|
| Skrin studio satu halaman, pratonton di atas | SEBAHAGIAN | Skrin Ubah rupa penuh (kepala, pratonton melekat, tab, anak tetingkap). Pratonton ada Muka / Seluruh badan. Tiada zum. | Rendah: hanya susun atur (§800) |
| Zum +/-, undur/ulang | TIADA | Tiada undur/ulang; hanya "Rawak" dan "Batal". | Rendah (§800): sejarah `cac.ap` dalam memori, zum CSS |
| Tab ikon di bawah | SEBAHAGIAN | 7 tab teks berbungkus (Pakaian, Gaya, Wajah, Mata, Bibir, Badan, Rambut & tudung). | Rendah (§800) |
| Sub-tab dalam setiap tab | TIADA | Satu skrol panjang bagi setiap tab; ada lipatan mengikut jenis pakaian (§ lt-gaya). | Sederhana: kawalan disusun ke sub-tab mengikut apa yang diubahnya; tab kosong dijelaskan |
| Tukar umur satu ketik, rupa kekal | SEBAHAGIAN | Peringkat hidup (kanak-kanak, remaja, dewasa, warga emas) ada dan helaian lukisan wujud bagi tiap peringkat, tetapi umur hanya naik mengikut masa; tiada pemilih. | Sederhana: pratonton umur (§801); umur sebenar sim TIDAK diubah kerana ia mengawal sekolah/kerja |
| Slider muka/hidung/mata/bibir/kening/badan, label hujung | SEBAHAGIAN | `cRange` ada label hujung (Sempit–Lebar dll.) tetapi tiada nombor dan tiada set semula; berkesan pada lukisan kod sahaja, disembunyikan bagi lukisan tangan (jujur). Badan: Ketinggian, Saiz, Bentuk, dan 8 "Bentuk tubuh" (RKShape) berfungsi pada lukisan tangan. | Rendah (§800): nombor 0-100 dan "Set semula" tiap slider |
| Galeri bentuk pratetap sebagai kad bergambar | TIADA (chip teks) | Bentuk muka, mata, kening, hidung, bibir ialah chip teks. Galeri tudung dan Gaya (muka lukisan) ada gambar. | Rendah: ikon SVG lukisan kod (bukan lukisan baharu), dimuat malas |
| Jenis badan (pinggang, bahu, pinggul, otot, lembut) | ADA | 8 jenis tubuh wanita dan 6 lelaki (`RKShape`), ditambah Ketinggian/Saiz/Bentuk/Dada. Semua saiz hadir. | Rendah: kad siluet daripada pekali sedia ada (§800) |
| Galeri gaya rambut berkad bernama | SEBAHAGIAN | 20 gaya rambut sebagai chip teks; bagi Teman lukisan hanya gaya yang dilukis (§124). Galeri tudung bergambar. | Rendah: kad kepala lukisan kod (§800) |
| Pemilih warna grid / spektrum / slider (rambut, mata, bibir) | SEBAHAGIAN | Grid swatch + satu butang "+" (pemilih warna bawaan penyemak imbas). Tiada spektrum atau slider dalam permainan. | Sederhana (§802): panel warna sendiri; warna ditulis melalui medan sedia ada, topeng sedia ada mewarnakan lukisan |
| Solek: gaya pratetap bernama | ADA | "Gaya solekan" (§22, `HF.MUL`): 10 gaya dengan muka sebenar Teman pada setiap kad; dilukis pada titik muka lukisan. | Sedia ada |
| Solek: item satu demi satu + kekuatan Halus-Kuat | SEBAHAGIAN | Bibir (warna, kemasan, kepekatan, pensel), pipi (warna, kepekatan, kedudukan), pembayang, celak, bulu mata, penyerlah, kontur sudah ada sebagai slider. Tiada palet kemas bagi tiap item di bawah satu sub-tab dan tiada satu slider "Kekuatan" keseluruhan. | Rendah (§803): sub-tab per item, slider Kekuatan, label Halus-Kuat, gaya nama rekaan tambahan |
| Pakaian: galeri atasan/bawahan/gaun/kasut/sarung tangan | SEBAHAGIAN | Chip teks (125 atasan dengan carian dan kategori), bawahan, kasut, beg, aksesori rambut, kerja, tradisional, tidur, Raya sedondon. Sarung tangan: tiada (tidak sesuai dengan permainan). | Sederhana (§804): kad pakaian, tapisan sopan |
| Aksesori (cermin mata, parut, dsb.) | SEBAHAGIAN | Cermin mata (bulat, segi empat), topi (songkok, kopiah, tengkolok, kep, jaring), subang, jam, gelang, cincin, telinga bunian. Parut: TIADA. | Rendah (§804): tab Aksesori dengan kad |
| Tatu, tindik | TIADA (sengaja) | Tidak ada dan tidak akan ditambah (arahan pemilik). Subang sedia ada ialah barang kemas. | - |
| Atelier: reka pakaian sendiri pada patung | TIADA | Tiada. Pakaian = senarai tetap + warna + corak. Pelukisan bentuk baharu perlu pelukis siluet dan topeng. | Tinggi; fasa kemudian |

## 3. Apa yang tidak boleh (dengan jujur)

1. **Bentuk muka 3D sebenar**: tidak mungkin pada helaian lukisan tangan. Tiada slider bentuk muka untuk watak lukisan tangan; halaman berkata demikian dan menunjuk jalan lain (Gaya, warna, solek).
   Cadangan masa depan (tidak dibina): ubah suai ciri dengan melengkungkan kanvas helaian melalui titik muka (`fp.el, fp.er, fp.lo`) untuk skala mata/mulut sedikit; berisiko (tepi topeng, memori iPhone) dan perlu ujian tersendiri.
2. **Umur sebenar sim** tidak diubah oleh pemilih umur: ia mengawal sekolah, kerja dan jadual hidup. Bagi sim sedia ada ia pratonton umur sahaja (dinyatakan di skrin); bagi Teman baharu yang belum dimasukkan ke isi rumah, umur dipilih terus.
3. **Sarung tangan, parut, tatu, tindik, pakaian mendedahkan**: tidak dibuat. Galeri pakaian menapis keluar item yang tidak sopan atau tidak sesuai dengan Malaysia (lihat §804); tiada batik dalam kandungan baharu.

## 4. Rancangan kepingan (satu komit setiap kepingan)

| § | Bendera | Isi |
|---|---|---|
| 800 | `RKHF.studio233` | Studio satu halaman: tab ikon di bawah, sub-tab, kad bergambar, slider ada nombor/hujung/Set semula, Undur/Ulang, Zum. `localStorage rkhf_studio233="0"` = Ubah rupa lama |
| 801 | `RKHF.umur233` | Tab Umur: kad Kanak-kanak / Remaja / Dewasa / Warga emas, satu ketik, rupa kekal |
| 802 | `RKHF.warna233` | Pemilih warna: grid, spektrum, slider (rambut, mata, bibir, pipi, bayang mata, juga kulit dan pakaian) |
| 803 | `RKHF.solek233` | Solek: sub-tab per item, slider Kekuatan Halus-Kuat, gaya tambahan bernama rekaan |
| 804 | `RKHF.pakaian233` | Galeri pakaian dan aksesori berkad, tapisan sopan Malaysia |
| 805 | (jika masa ada) | Atelier ringkas |

Ujian: `tools/qa/scenes/studio233.mjs` (390 sentuh dan 1280x800). Regresi: ubahgaya223, halaman177, iphone225, gayadiraja, gayalagenda, solekui (dengan `rkhf_studio233=0`, kerana susun atur solek berpindah ke tab Solek), simpanlama13, mamak232, hias228.

## Status akhir (hf233-studio)

- Siap: §800 Studio satu halaman, §801 Umur, §802 Pemilih warna, §803 Solek + kekuatan, §804 Pakaian & aksesori (tapisan sopan).
- Bendera: `RKHF.studio233`, `umur233`, `warna233`, `solek233`, `pakaian233` (matikan: `localStorage rkhf_studio233="0"` untuk kembali ke Ubah rupa lama).
- Belum: §805 Atelier (bentuk, fabrik, corak geometri). Ubah bentuk muka 3D sebenar tetap mustahil pada lembaran bercat.
- Umur hanya pratonton untuk sim sedia ada (umur sebenar menentukan sekolah/kerja); Teman baharu ambil umur pilihan semasa simpan.

## Tambahan (Atelier, §805) dan label (§806)

- Pakaian > Reka: bahagian (atasan, gaun, seluar/skirt, tudung), bentuk, fabrik (kapas, satin, linen, denim), warna (pemilih §802), corak (jalur, garis, petak, bintik, bunga kecil) dengan slider saiz/ketumpatan, Set semula, Undur/Ulang, simpan sehingga 12 reka bentuk (S.atelier233) dan guna semula pada Teman lain. Matikan: localStorage rkhf_atelier233="0".
- Had jujur: corak dan fabrik dilukis hanya pada watak lukisan tangan yang ada topeng pakaian; avatar lukisan kod kekal warna biasa. Hanya pakaian Harian menerima corak atasan/bawahan; Kerja, Tradisional, Raya dan Tidur kekal seperti sedia ada. Tudung hanya menerima corak apabila dipakai.
- Butang hijau "Done" pada Cipta Teman baharu kini "Siap" (RKHF.label806).
