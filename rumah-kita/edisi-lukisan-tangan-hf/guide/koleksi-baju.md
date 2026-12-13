# Koleksi baju (hf235, §830)

Cawangan `hf235-koleksi` (daripada `hf233-studio`). Bendera `RKHF.koleksi235`; `localStorage rkhf_koleksi235="0"` mematikannya (tiada sub-tab Koleksi, tiada hiasan dilukis). Kod di hujung `tools/rk-hf-layer.js` (§830), tiada suntingan tangan pada `game.js` (dijana).

## Audit: sistem pakaian sedia ada

- **Medan pakaian** pada `ap` setiap watak: `ap.wear` (casual, work, trad, raya, sleep, school) dengan `ap.casual {top, bottom, topC, botC, pat, shoe, bag...}`, `ap.work {style, c}`, `ap.trad {style, c, c2, pat}`, `ap.sleep {style, c}`. Raya ialah set sedondon yang diberi oleh permainan (warna `sedOf()`), bukan pilihan sendiri.
- **Jadual pilihan** `OPT.top` (kira-kira 150 kunci), `OPT.bottom` (12), `OPT.workS`, `OPT.tradS` (kadazan, iban, tang, kurung, kebaya, nyonya, jubah, melayu, teluk, kurta, sari, cheongsam), `SLEEPS`.
- **Jantina dan umur**: `FEMTOP`/`MALETOP` menukar atasan perempuan menjadi `shirt` bagi lelaki; `outfit0` memilih sendiri `kurung`/`melayu` bagi Raya. Kanak-kanak memakai kunci yang sama (dilukis lebih kecil). Bayi memakai pakaian bayi sendiri.
- **Watak lukisan tangan** (114 lembaran dalam indeks: dewasa lelaki/perempuan, kanak-kanak, warga emas, tiap satu dengan topeng baju `top0`): satu lembaran bagi setiap pakaian lukisan (casual, work, trad, raya, sleep untuk sebahagian watak). Permainan hanya boleh **mewarna semula** (topeng: biru 255 = atasan, 128 = bawahan, saluran rambut = tudung) kerana siluet lukisan tetap. §805 Atelier menambah fabrik dan corak pada topeng yang sama. **Watak kod** (avatar SVG) menukar potongan sebenar mengikut kunci gaya.
- **Sudah boleh dipakai semua watak**: semua kunci `casual/work/trad/sleep` boleh dipilih oleh mana-mana Teman dan penghuni melalui Studio > Pakaian (kad bergambar, tapisan sopan §804), dan warna/fabrik/corak (§805) pada lukisan tangan.
- **Belum**: (1) tiada galeri pakaian **bernama** yang lengkap (sepasang atasan, bawahan, warna, fabrik dan hiasan sekali ketik); (2) tiada hiasan lapisan (selendang, tali pinggang, kolar, renda, lipatan) pada lukisan tangan; (3) tiada versi ikut umur/jantina bagi satu pakaian: lelaki yang memilih kebaya hanya mendapat `shirt`; (4) potongan lembaran lukisan (panjang lengan/skirt/siluet) tidak boleh diubah.

## Koleksi baju (Studio > Pakaian > Koleksi)

28 pakaian dalam 7 kategori: Harian (3), Kerja (3), Rasmi (3), Raya & Tradisional (10), Majlis & Malam (5), Sukan & Santai (2), Tidur (2). Setiap kad ialah gambar lat-flay dilukis di Hugging Face (`img/studio/kol-*.webp`, `tools/hf/koleksi_lukis.py`, rujuk `img/studio/SOURCES.md`).

Satu ketik: menetapkan medan pakaian permainan (casual/work/trad/sleep) untuk **versi perempuan atau lelaki** watak itu (contoh kad kebaya: perempuan = kebaya, lelaki = baju Melayu; kanak-kanak = versi ringkas, mis. jaket formal menjadi kemeja/blaus; kanak-kanak tidak memakai set Kerja), fabrik dan corak §805 (`ap.atl233`, termasuk `berlian`, `baldu`, `sekuin` baharu), serta senarai hiasan `ap.kol235 = {id, w, d, prev}` (kunci baharu dalam `ap` sedia ada; simpanan lama dimuat seperti biasa; `prev` menyimpan pakaian sebelumnya untuk butang Kembalikan).

Hiasan lapisan dilukis dalam kod di atas topeng pakaian (`HF.kolDeco`, dipanggil dari `pntLook`; kunci cache `cl.join` memuatkan hiasan): selendang chiffon di bahu, tali pinggang reben dengan reben, kolar (mandarin/tinggi renda), butang berlapik atau bunga, renda tepi bawah, lipatan skirt, sampin bercorak geometri. Hiasan hanya pada piksel pakaian (berat kelas topeng dan berat panduan warna), jadi tiada warna tumpah pada kulit, rambut atau tudung (ujian piksel).

## Had jujur

- Siluet, panjang lengan dan panjang skirt lembaran lukisan tangan **tidak boleh** berubah (topeng tiada kulit di bawah kain). Pada lukisan, sesuatu pakaian ialah warna, fabrik, corak dan hiasan di atas potongan lukisan itu (contoh: kebaya pada lembaran casual berseluar tetap berpotongan blaus berseluar, berwarna dan berhias kebaya). Potongan sebenar hanya berubah pada avatar kod.
- Hanya lembaran yang ada topeng baju (`top0`) dan bukan watak lagenda berpakaian sendiri (`legOwn`) menerima fabrik dan hiasan.
- Watak kod menerima potongan tetapi bukan hiasan lapisan.
- Bayi tidak menggunakan Koleksi.

## Cadangan seterusnya

Lembaran lukisan baharu bagi setiap potongan (kebaya berskirt, gaun panjang) melalui Hugging Face dengan topeng sendiri supaya potongan sebenar berubah; lebih banyak pakaian kanak-kanak dan warga emas yang dilukis; baju ikut musim dan kod pakaian acara.

## Kemas kini (52 pakaian, semua kumpulan, semua pose)

**Katalog.** 52 pakaian dalam 7 kategori. Setiap kad ada versi perempuan, lelaki dan kanak-kanak/remaja/warga emas. Galeri menunjukkan "Untuk: <kumpulan>" (perempuan/lelaki dewasa, remaja, kanak-kanak, warga emas) dengan kiraan, kategori kosong disembunyikan, dan butang "Tunjuk semua" memaparkan kad kumpulan lain (versi untuk watak itu dipakai). Setiap kumpulan ada sekurang-kurangnya 10 pakaian asal. Lima kebaya mempunyai pasangan baju Melayu sedondon (warna sama, sampin, songkok) dengan butang "Lihat pasangan".

**Akses ikut kumpulan watak (§831).**
| Kumpulan | Cara dilukis | Cara membuka Koleksi | Status |
|---|---|---|---|
| Nadia / Teman / keluarga | lembaran lukisan bertopeng (nadia, hafiz, ... ) | Keluarga > "Tukar baju" (atau Ubah gaya > Pakaian > Koleksi) | penuh |
| Jiran kampung dan bandar (S.npcs) | lembaran lukisan bertopeng (kokwai, meiling, priya ...) | Keluarga > kad jiran "Pakaian", atau tapak sapaan jiran "Pilih pakaian" | penuh; disimpan pada rekod jiran |
| Jiran asal (Aisyah, Wei Jie, Kavitha: senarai NB) | warna tetap, tiada rupa penuh | tiada butang | mustahil tanpa rekod rupa (had jujur) |
| Kanak-kanak, warga emas jiran | lembaran adikm/adikf, atuk/makcik/nenek bertopeng | sama seperti jiran | penuh (versi ringkas / longgar) |
| Lagenda (lg_*) | wajah sendiri, pakaian sendiri (legOwn) | sama seperti jiran | separa: warna, fabrik, corak dan hiasan pada lembaran tradisional lagenda; mahkota/penutup kepala dan perhiasan tidak disentuh; "Pakaian asal" memulihkan |
| Diraja (rj_*) | lembaran diraja bertopeng | sama; ahli di istana juga melalui Keluarga | separa: tengkolok/mahkota kekal, hanya pakaian berubah; "Pakaian asal" memulihkan |
| Bayi | lukisan bayi | tiada | tidak perlu |
Potongan lukisan (panjang lengan, bentuk skirt) tetap kerana siluet dilukis tetap.

**Pose (semua melalui topeng pakaian yang sama).**
| Pose | Topeng | Status |
|---|---|---|
| berdiri (idle), jalan (walk), bercakap (talk) x 5 arah | top0 | penuh: warna, fabrik, corak, kolar, butang, tali pinggang, selendang, renda, lipatan, sampin |
| duduk (sit), duduk bercakap (sittalk) | top0 | separa: warna, fabrik, corak, kolar, butang, sampin; selendang, tali, renda dan lipatan dimatikan kerana badan tidak tegak |
| pandangan belakang | top0 | tiada butang atau tali leher |
| solat | set lukisan sendiri | tiada Koleksi (pakaian solat sendiri) |
| mandi | kepala dan bahu tanpa baju | tiada pakaian ditunjuk |
| tidur | helaian Tidur | hanya pakaian tidur Koleksi; pakaian lain tidak ditunjuk |
| aktiviti lain (masak, kerja, main ...) | guna bingkai berdiri/duduk di atas | ikut baris di atas |
Ujian piksel (koleksi235.mjs): 25 bingkai (5 pose x 5 arah) bagi kebaya perempuan dan baju Melayu lelaki; torso berubah, kepala dan kulit tidak (had kepala 1%).

**Ubah gaya.** Tab Keluarga: butang "Tukar baju" di sebelah "Ubah gaya" setiap ahli. Tab Gaya Studio: keterangan Gaya (rupa lengkap) lawan Pakaian (satu item) dan jalan pintas "Tukar baju (Koleksi)". Tab Gaya tidak disusun semula sepenuhnya: kad gaya bergambar sedia ada kekal (had jujur).

## Pembaikan (Baiki semua baju)
- Renda bertompok pada duduk belakang: tiada lagi; pada pose duduk, renda hanya di atasan (hujung bawah dimatikan). Selendang, tali pinggang dan renda atasan kini dihidupkan semula pada duduk (selendang berakhir di hujung atasan, tali di pinggang atasan); lipatan skirt dan garis hem tetap dimatikan.
- Baju Melayu/kebaya: sampin bergulung (jalur gelung gelap di pinggang, badan berlian songket, sempadan emas, hem condong, berakhir atas lutut; sampin pucat dipekatkan sedikit), kolar dengan garis tepi, garis butang (placket), dua poket bawah baju Melayu, garis hem. Siluet lukisan tidak berubah.
- Imbasan koleksi235b: 52 pakaian x 8 kumpulan x 4 pose (1664 bingkai): hiasan tidak menyentuh kepala (0%), siluet (alfa) tidak berubah, warna semula pada kepala paling tinggi 2%, nada warna sepadan.

## Baju Melayu lelaki dilukis semula (§830, RKHF.koleksi235.sheet)
Penemuan: semua lelaki yang memakai "Tradisional" jatuh kepada lembaran santai terdekat (kokwai-casual: sweater dan seluar; pakmat-casual: tee dan kain pelikat), kerana lembaran baju Melayu lukisan tangan (hafiz-trad: lengan panjang, cekak musang, seluar sepadan, sampin, songkok) hanya dipadankan mengikut nama Hafiz.
Penyelesaian: lelaki dewasa yang memakai kad baju Melayu (gaya melayu) dilukis di lembaran hafiz-trad (semua pose: berdiri, jalan, bercakap, duduk, duduk bercakap x 5 arah; topeng sedia ada). Warna baju dan seluar, fabrik dan corak ikut Koleksi; kulit ikut pilihan; rambut kekal warna lukisan (tersembunyi di bawah songkok yang dilukis dalam topeng rambut). Hiasan kod sampin/placket/poket/hem/kolar/butang dimatikan kerana sudah dilukis. Sampin yang dilukis berwarna sama dengan baju (sedondon), dengan sudut emas lukisan yang tetap.
Tiada lembaran baru dilukis dengan FLUX: pembinaan lembaran penuh (lukis 25 pose, topeng SegFormer/SAM, titik muka MediaPipe) memerlukan model dan pemasangan yang tiada, dan disk hanya ~200 MB. Kumpulan: lelaki dewasa sahaja. Remaja, kanak-kanak dan warga emas lelaki kekal lukisan kod di atas lembaran santai (tiada lembaran baju Melayu lukisan untuk umur mereka). Teluk belanga, kurta dan jubah kekal laluan lama.
Had: badan dan muka ialah lembaran Hafiz (diubah ikut kulit dan rupa muka Studio, bukan bentuk muka asal watak); "Pakaian asal" memulihkan badan lama. Bendera: RKHF.koleksi235.sheet = false mematikannya.

## Tompok emas pada baju Melayu lelaki (lembaran hafiz-trad)

Pemilik menandakan tompok kuning/perang pada kolaj pose (idle sisi, sit belakang, sittalk belakang). Punca: lembaran `hafiz-trad` melukis simpulan sampin songket emas (di pinggul) dan sedikit trim emas di bahu. Piksel itu berada di luar topeng pakaian (hitam) atau tersalah masuk topeng kulit (bersebelahan tangan), jadi pewarnaan semula tidak menyentuhnya.

Pembaikan (`HF.kolGoldFlag` + `HF.kolGold`, bahagian 830): pada piksel asal (sebelum diwarnai semula) ditanda piksel hangat/emas yang (a) di luar semua topeng, atau (b) dalam topeng kulit tetapi berwarna emas (rona 32-80), bersentuhan dengan kain, dalam baris pakaian, lalu diisi sepenuhnya (flood fill). Selepas pewarnaan, ia diberi warna purata kain bawah pakaian dengan cahaya lukisan dikekalkan, jadi nampak seperti sampin kemas sewarna baju. Ujian koleksi235 mengira piksel rona emas pada semua 25 bingkai (5 pose x 5 arah). Had: tompok kecil di tepi sampin pada sit/sisi dan sedikit trim bahu mungkin tinggal beberapa piksel; sampin diwarnai semula, bukan dilukis semula.

### Kain baju Melayu lelaki dilembutkan (bahagian 830, `HF.kolSoft`)

Pada warna cerah (merah jambu, krim) cahaya lukisan lembaran hafiz-trad yang berbucu keras nampak seperti tompok. Luminans kain dikaburkan ringan (jejari sekitar 0.8% tinggi bingkai, kekuatan 0.8) DALAM topeng kain sahaja: tepi topeng, garis dakwat (piksel gelap) dan lipatan besar kekal; kepala, rambut, kulit tidak disentuh. Hanya lembaran hafiz-trad dengan hiasan Koleksi. `RKHF.koleksi235.lembut = false` mematikannya (tingkah laku lama).

## Baju Melayu untuk remaja, kanak-kanak dan warga emas (hf236)

Diperiksa semua lembaran lelaki dalam `img/orang-hf/index.json` (peringkat child/teen/elder dan wear trad/raya):

| Umur | Lembaran sedia ada | Keputusan |
|---|---|---|
| Dewasa | hafiz-trad | siap (hf235) |
| Remaja lelaki | tiada lembaran remaja lelaki (satu-satunya remaja ialah rj-kasih, perempuan diraja); remaja memang memakai lembaran dewasa sejantina | memakai hafiz-trad (`HF.kolSheet`, `stage==="teen"`); `RKHF.koleksi235.remaja = false` mematikan |
| Kanak-kanak lelaki | rj-cucu-adam, rj-cucu-ahmad: budak berbaju Melayu, songkok, sampin songket (rj-amir pun, tetapi itu Tengku Amir Haikal, watak bernama, tidak digunakan) | dipakai (dipilih ikut cincangan kulit+rambut+kad); `RKHF.koleksi235.kanak = false` mematikan. Mask kedua-dua lembaran tiada saluran pakaian (B=0), jadi `tools/hf/kanakmask.py` menambahnya (baju 255, sampin/seluar 128, ikut warna; highlight pucat dan kilau muka ditutup dengan penutupan morfologi). R dan G lama kekal. Pewarnaan ikut topeng sahaja (`HF.cgOff`), `HF.legOwn` dilangkau bagi pakaian Koleksi |
| Warga emas lelaki | atuk-casual (baju kemeja kelabu, bukan baju Melayu) dan rj-sultan (diraja, tengkolok emas, watak bernama) | TIDAK siap: kekal lukisan kod di atas lembaran atuk-casual |

`HF.kolPainted(e)` ialah senarai lembaran berbaju Melayu (hafiz-trad dan dua budak); pelembut (`kolSoft`), pembuang tompok emas (`kolGold`), pilihan rambut asal (`lookKeep`) dan penapis hiasan kod (`PAINTED_MELAYU`) berpandu padanya. Mengapa warga emas tiada: lembaran baharu perlukan model muka (mediapipe), segmentasi dan ruang cakera; persekitaran ini tiada mediapipe/torch/SAM dan cakera hampir penuh.
