# Lepak mamak tengok bola dan Menu mamak (hf231, §780)

Dua ciri di tempat sedia ada: **Restoran Mamak 24 Jam** (Peta > Pekan / Bandar Harmoni). Tiada tempat, perabot atau kegiatan baharu; kegiatan lama "Teh tarik dan roti canai di mamak" dan "Tonton bola sepak di mamak" kini membuka panel pilihan dahulu. Makanan halal sahaja; pasukan, kedai dan jenama semuanya rekaan.

## Lepak mamak tengok bola (malam 20:00-01:00)

1. **Peta** > Mamak 24 Jam > **Lepak mamak tengok bola (bersama jiran)**.
2. Panel: TV besar menayang perlawanan malam itu (dua daripada enam pasukan rekaan: Rimba Hijau, Laut Biru, Awan Ungu, Tasik Kaca, Bukit Kelabu, Embun Putih), kerusi plastik dan lapan jiran. Pasangan dan keputusan ditetapkan oleh nombor malam (sama bila dibuka semula).
3. Pilih **pasukan sokongan**, kemudian sehingga **tiga jiran** untuk ditemani, dan tekan **Pergi tengok**. Skor bergerak mengikut minit di TV; jiran pasukan yang menjaringkan gol bersorak, yang lain kecewa.
4. **Kos**: RM 10 + RM 4 setiap jiran (teh tarik mereka), ditolak di mamak. **Tempoh**: 1 jam 30 min di mamak (+ perjalanan seperti kegiatan lain). Sekali setiap malam perlawanan.
5. Bila Teman pulang: Sosial +22 (+6 setiap jiran, had +40) dan Tenaga -8. Pasukan **menang**: Seronok +20 dan mood naik 4 jam (Puas hati +10). **Seri**: Seronok +6. **Kalah**: Seronok -6 (turun sedikit). Hubungan setiap jiran yang ditemani naik (+6 menang, +4 seri, +3 kalah). Kad **Hasil sebenar** memaparkan angka sebelum dan selepas.

## Menu mamak dengan kesan

Sepuluh item, setiap satu dengan harga (RM) dan kesan Lapar / Tenaga / Mood (bar Seronok):

| Item | RM | Lapar | Tenaga | Mood |
|---|---|---|---|---|
| Teh tarik | 3 | +8 | +7 | +6 |
| Teh O ais limau | 3 | +4 | +9 | +7 |
| Malt coklat ais | 4 | +10 | +10 | +8 |
| Roti canai | 3 | +16 | +5 | +4 |
| Roti telur | 4 | +22 | +6 | +4 |
| Roti tisu | 6 | +14 | +8 | +14 |
| Nasi lemak bungkus | 5 | +30 | +8 | +6 |
| Mee goreng mamak | 7 | +34 | +6 | +6 |
| Roti bakar kaya | 4 | +14 | +6 | +6 |
| Mi goreng segera | 6 | +26 | +5 | +5 |

Pilih sehingga lima item (ketik + dan -); dulang menunjukkan jumlah, kesan dan mood keseluruhan sebelum dan selepas. Tempoh 30 min + 6 min setiap item. Lepak di mamak menambah Sosial +8. Harga ditolak oleh permainan di mamak (bersama tambang jika ada), kesan dikenakan bila pulang. Pantri dan stok rumah tidak disentuh.

## Teknikal

- Lapisan: `tools/rk-hf-layer.js` §780 (hujung fail). Bendera `RKHF.lepakBola` dan `RKHF.menuMamak` (`false`, atau `localStorage rkhf_lepakbola` / `rkhf_menumamak` = `0`, kembalikan perangai hf230).
- Simpanan: `S.hf231 = { nite, last }` (pilihan). Muatan tugasan `s2.hf231` hanya wujud semasa Teman keluar.
- Ujian: `tools/qa/scenes/mamak231.mjs` (390x844 sentuh dan 1280x800).

## Diorama lukisan tangan (hf232, §790)

Panel Lepak mamak tengok bola kini memaparkan **diorama kedai mamak malam** yang dilukis di Hugging Face (FLUX.2-klein-4B, prompt teks sahaja; lihat `img/diorama/SOURCES.md`) sebagai latar, bukan TV dan lapan potret lukisan kod. Tiga gambar bertukar mengikut perlawanan: **biasa** (menonton) sebelum dan semasa perlawanan, **gol** (bersorak) bila pasukan sokongan anda menjaring dan bila anda menang, **kalah** (kecewa) bila pasukan lawan menjaring dan bila anda kalah; seri = biasa. Papan skor, "GOL!", minit dan "LANGSUNG" kekal teks HTML di atas gambar; jiran yang diajak dipaparkan sebagai baris potret kecil "Bersama". Panel Menu mamak menggunakan gambar biasa sebagai ilustrasi atas.

- Gambar dimuat hanya bila panel dibuka (biasa dahulu; gol dan kalah bila perlawanan bermula), ≈ 56 KB satu gambar. Mod Penjimat Data (`saveData`), gambar tiada / gagal dimuat, atau bendera `RKHF.mamakDiorama232 = false` (atau `localStorage rkhf_mamakdio = 0`) = lukisan kod hf231 seperti sedia ada.
- Ujian: `tools/qa/scenes/mamak232.mjs` (390x844 sentuh).
