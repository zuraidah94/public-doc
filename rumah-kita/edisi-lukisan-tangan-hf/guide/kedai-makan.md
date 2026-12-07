# Buka Kedai (hf204, §380-§386)

Sim boleh membuka dan menjalankan kedai makanan: layan pelanggan di kaunter, masak di stesen, bungkus, serah, ambil bayaran dan tip.
Idea sahaja daripada permainan kedai makanan 2D; semua lukisan baharu (cat air, Hugging Face), nama kedai rekaan, mata wang RM, Bahasa Melayu. Makanan halal sahaja.

## Cara main

1. **Peta** > Pekan Niaga Harmoni (lapan lot kedai di bahagian bawah Pekan, antara pantai dan jeti). Ketik lot > **Buka kedai** (bayar modal sekali) atau **Masuk kedai**. Kerjaya > kad **Buka Kedai** membuka Peta di lot.
2. Lapan jenis: Kedai Kek, Martabak, Pizza, Roti Canai, Burger, Kuih Muih, Aiskrim & Cendol, Nasi Lemak. Setiap satu ada enam hidangan; menu dibuka mengikut tahap kedai.
3. **Mula hari**: pelanggan datang berturutan dengan belon pesanan dan bar sabar. Ketik pelanggan atau tiket, kemudian:
   - pilih **adunan** yang sepadan dengan tiket (kompor mula memasak; adunan salah menurunkan mutu);
   - **Angkat** bila bar berada dalam **zon hijau** (awal = mentah, lewat = hangus dan perlu mula semula);
   - **topping** daripada rak (salah = mutu turun), **potong** (ketik papan), **masuk kotak**;
   - **Serah pesanan**, ketik 💵 untuk ambil bayaran dan 🪙 untuk tip (tip bagi pesanan bermutu dan cepat).
   - 🛎️ memanggil pelanggan seterusnya; mesin tunai mengambil bayaran paling lama menunggu.
4. **Hasil** hari itu: jualan, kos bahan (35% harga asas), tip, kepuasan %, XP. XP menaikkan **tahap kedai** (1-6): lebih ramai pelanggan, pesanan lebih besar, menu baharu, +2 permata.
5. **Naik taraf** (skrin kedai): kompor tambahan (2), peralatan (zon emas lebih luas, 3), perabot kedai (pelanggan lebih sabar, 3) dan papan nama (tip dan harga naik, guna 💎 permata; permata dapat bila naik tahap atau tiga pesanan sempurna berturut-turut).
6. **Langkau / Auto-layan**: butang ⚡ pada skrin kedai (satu hari penuh tanpa bermain) atau di tengah hari ("Langkau: Auto-layan baki hari"). Pendapatan purata, lebih rendah daripada bermain baik, tiada permata.

## Ekonomi (selamat)

- Had bersih sehari untuk semua kedai: **RM 120 + RM 60 x tahap tertinggi** (RM 180 - RM 480).
- Tiga sesi kedai sehari (hari permainan); satu sesi memakan tenaga Sim (-16) dan lapar (-6), menambah keseronokan (+10).
- Kemahiran **Memasak** naik (skillGain) dan membantu: zon emas lebih luas, harga +2% setiap tahap Memasak.
- Modal membuka kedai: Kek 120, Martabak 150, Pizza 200, Roti Canai 100, Burger 160, Kuih 110, Aiskrim & Cendol 130, Nasi Lemak 90.

## Teknikal

- Lapisan: `tools/rk-hf-layer.js` §380-§386 (blok di hujung fail). Bendera `RKHF.kedaiMakan` (`false` = tiada lot, tiada kad Kerjaya, tingkah laku lama).
- Simpanan: `S.hfKM = { gem, sat, cap:{d, earn, runs}, sh:{ <jenis>:{ on, lvl, xp, hari, rep, up:{kompor, alat, kerusi, papan}, tot:{pel, rm, tip} } } }`. Pilihan; simpanan lama tiada medan ini; nilai rosak dibetulkan semasa dibaca.
- Lukisan (`img/kedaimakan/`): `latar-kek|warung|ais.webp` (tiga tema kaunter), `ikon-a|b.webp` (64 ikon bahan, hidangan, kotak, alat), `pelanggan-a|b.webp` (12 watak sedia ada, bingkai idle `img/orang-hf`). Semua <80 KB dan dimuat hanya bila kedai dibuka.
- Alat: `tools/hf/kedaimakan-lukis.py` (FLUX.2-klein-4B, kunci `/tmp/rk-paint-lock`), `tools/hf/kedaimakan_pek.py` (memek dan menulis jadual `/*KM:atlas*/`).
- Ujian: `tools/qa/scenes/kedai204.mjs` (390x844 dan 844x390).
