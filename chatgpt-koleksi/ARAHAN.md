# Koleksi Ubah Gaya: lukis semua pakaian untuk Nadia guna ChatGPT

Ada **36 pakaian × 44 pose = 1584 gambar**. Tiga kebaya (laut, pink, kuning) sudah siap dan tidak perlu dilukis lagi.
Siapkan satu pakaian dulu (44 gambar), hantar kepada saya untuk semakan, baru buat yang lain.

## Isi folder
- `baju/<id>.jpg`: gambar rujukan pakaian (seperti dalam Ubah gaya > Pakaian > Koleksi).
- `pose-hijau/n-<arah>-<aksi>.png`: 44 pose Nadia di atas latar **hijau rata** (#00FF00).
- `pose-magenta/n-<arah>-<aksi>.png`: 44 pose yang sama di atas latar **magenta rata** (#FF00FF). Guna yang ini untuk pakaian berwarna hijau.
- Arah: 0 = depan, 1 = depan sisi, 2 = sisi, 3 = belakang. Aksi: idle0-1, walk0-3, talk0-1, sit0, sittalk0-1.

## Cara (setiap gambar)
1. Buka ChatGPT, lampirkan **2 gambar**: (1) `baju/<id>.jpg`, (2) pose dari folder latar yang betul (jadual di bawah).
2. Tampal **Prompt A** (arah 0, 1, 2) atau **Prompt B** (arah 3, belakang). Ganti `{BAJU}` dengan ayat Inggeris dalam jadual dan `{WARNA}` dengan `bright green #00FF00` atau `magenta #FF00FF`.
3. Minta saiz **segi empat sama** (1024×1024 atau lebih besar).
4. Muat turun saiz penuh dan namakan `<id>-<arah>-<aksi>.png`, contoh `h_sage-0-idle0.png`.
5. Upload ke folder `hasil/<id>/` dalam branch ini (atau hantar kepada saya). Saya potong, pek dan masukkan ke game.

## Syarat sticker (supaya mudah dipotong)
- Latar **satu warna rata sahaja** dari tepi ke tepi: tiada bayang di lantai, tiada gradien, tiada tekstur, tiada lantai atau bilik.
- Seluruh badan dalam gambar, ada ruang kosong di sekeliling (kepala dan kaki tidak terpotong).
- Garis luar gelap yang kemas. **Tiada** garis putih atau halo di keliling badan.
- Satu orang sahaja, tiada tulisan, bingkai atau objek lain (kecuali bangku kecil semasa duduk).
- Saiz, kedudukan dan besar badan sama seperti gambar pose.

## Prompt A (arah 0, 1, 2)
```
Picture 1 is an outfit. Picture 2 is a girl. Redraw picture 2 with the girl wearing the outfit from picture 1: {BAJU}.
Modest: high neckline, long sleeves lined with opaque fabric so no arm skin shows, no bare legs, brown flat shoes visible. Nothing on her head and no hood on her head.
Keep her face, hair, skin colour, pose, body size and position exactly the same as picture 2. If she sits, keep the same small stool. Same cartoon painting style with clean dark outlines.
Sticker style: the background must be ONE flat solid colour, {WARNA}, edge to edge, with no floor shadow, no gradient and no texture. No white outline around her. Whole body inside the picture with empty space around it. Square picture, same size as picture 2. Output only the girl.
```

## Prompt B (arah 3, pandangan belakang)
```
Picture 1 is an outfit. Picture 2 is a girl seen from behind. Redraw picture 2 with the girl wearing the outfit from picture 1, seen from behind: {BAJU}.
Modest: long sleeves lined with opaque fabric so no arm skin shows, no bare legs, brown flat shoes visible. Nothing on her head and no hood on her head; her long brown hair stays loose down her back.
Keep her hair, pose, body size and position exactly the same as picture 2. If she sits, keep the same small stool. Same cartoon painting style with clean dark outlines.
Sticker style: the background must be ONE flat solid colour, {WARNA}, edge to edge, with no floor shadow, no gradient and no texture. No white outline around her. Whole body inside the picture with empty space around it. Square picture, same size as picture 2. Output only the girl.
```

## Senarai pakaian (36)
| # | id | Nama | Latar | {BAJU} |
|---|----|------|-------|--------|
| 1 | `h_sage` | Blaus sage & seluar krim | magenta | a sage-green blouse with three cream buttons and long sleeves, and wide cream trousers to the ankles |
| 2 | `h_denim` | Kemeja denim & skirt labuh | hijau | a light-blue denim shirt with buttons and long sleeves, and a long grey skirt to the ankles |
| 3 | `h_kardigan` | Cardigan lembut & palazzo | hijau | a soft beige cardigan with brown buttons over a matching top, long sleeves, and dusty-blue palazzo trousers to the ankles |
| 4 | `h_flanel` | Kemeja flanel kotak & chino | hijau | a red checked flannel shirt with long sleeves, and dark-blue chino trousers to the ankles |
| 5 | `ke_sweater` | Sweater leher tinggi & seluar longgar | hijau | a taupe turtleneck sweater with long sleeves, and loose charcoal trousers to the ankles |
| 6 | `k_blazer` | Blazer pastel pejabat | hijau | a pastel-pink office blazer with two cream buttons and long sleeves over a cream top, and matching pastel-pink long trousers |
| 7 | `k_mandarin` | Atasan satin mandarin | hijau | a navy satin top with a gold mandarin collar and four gold buttons, long sleeves, and navy long trousers |
| 8 | `k_kemeja` | Kemeja biru halus | hijau | a light-blue shirt with thin white stripes, four buttons and long sleeves, and navy long trousers |
| 9 | `k_teknikal` | Seragam teknikal | hijau | a steel-blue technical coverall (one piece) with four light buttons, long sleeves and long legs |
| 10 | `k_kedai` | Seragam kedai | hijau | a rust-red shop uniform top with a cream collar and long sleeves, and dark long trousers |
| 11 | `r_kemejagaun` | Kemeja putih & gaun lurus hitam | hijau | a white collared shirt with grey buttons and long sleeves, and a straight black skirt to the ankles with a thin black belt |
| 12 | `r_blazerkrim` | Blazer krim & palazzo | hijau | a cream blazer with two tan buttons and long sleeves, and matching cream palazzo trousers to the ankles |
| 13 | `r_jaketformal` | Jaket formal & seluar slack | hijau | a charcoal formal jacket with three grey buttons and long sleeves, and matching charcoal wide slack trousers |
| 14 | `r_blazermarin` | Blazer biru laut & slack | hijau | a navy blazer with two gold buttons and long sleeves, and matching navy wide slack trousers |
| 15 | `t_mawar` | Kebaya renda mawar debu | hijau | a dusty-rose satin kebaya top with lace and a pink ribbon tie, long sleeves, and a long rose skirt with a small diamond pattern and a lace hem |
| 16 | `t_gading` | Kebaya gading kancing simpul | hijau | an ivory lace kebaya with a collar and three knot buttons, long sleeves, and a long ivory skirt with small pink flowers |
| 17 | `t_denim` | Kebaya denim bermanik | hijau | a denim-blue kebaya with small light beads, long sleeves, and a long blue skirt to the ankles |
| 18 | `t_lavender` | Kebaya merah jambu tiga butang bunga | hijau | a pink kebaya with three flower buttons and long sleeves, and a long lilac skirt with small flowers |
| 19 | `t_melayu_biru` | Baju kurung biru laut | hijau | a women's baju kurung in sea blue: a loose long top to the knees with long sleeves, a matching long skirt to the ankles, white lace at the hem |
| 20 | `t_melayu_hijau` | Baju kurung hijau zamrud | magenta | a women's baju kurung in emerald green with gold trim: a loose long top to the knees with long sleeves, and a matching long skirt to the ankles (NOT trousers) |
| 21 | `t_melayu_gading` | Baju kurung putih gading | hijau | a women's baju kurung in ivory white with maroon trim: a loose long top to the knees with long sleeves, a matching long skirt, white lace at the hem |
| 22 | `t_kurung` | Kurung moden lavender | hijau | a modern lavender baju kurung with long sleeves and a lace hem, and a matching long skirt to the ankles |
| 23 | `ke_kurunglonggar` | Baju kurung longgar | magenta | a loose plain grey-teal baju kurung with long sleeves and a matching long skirt to the ankles |
| 24 | `t_kurta` | Kurta linen krim | hijau | a cream linen kurta to the knees with long sleeves, and matching loose cream trousers to the ankles |
| 25 | `t_jubah` | Jubah ringkas putih | hijau | a simple off-white jubah (long loose robe) with long sleeves, to the ankles |
| 26 | `m_baldu` | Gaun baldu hitam | hijau | a black velvet evening gown with long sleeves, to the ankles |
| 27 | `m_kuning` | Gaun satin kuning limau | hijau | a lime-yellow satin evening gown with long sleeves, to the ankles |
| 28 | `m_zamrud` | Gaun hijau zamrud berkilau | magenta | a shimmering emerald-green evening gown with long sleeves, to the ankles |
| 29 | `m_emas` | Gaun emas belah-ketupat | hijau | a gold evening gown with a diamond (lozenge) pattern, a high waist band and long sleeves, to the ankles |
| 30 | `m_sekuin` | Gaun malam bersekuin hijau | magenta | a dark-green sequined lace evening gown with long sleeves, to the ankles |
| 31 | `s_hoodie` | Hoodie lilac & jogger | hijau | a lilac hoodie with the hood DOWN on her back (not on her head), long sleeves, and grey jogger trousers |
| 32 | `s_polo` | Polo putih & seluar sukan | hijau | a white long-sleeved polo shirt with a navy collar, and navy sports trousers |
| 33 | `s_jersi` | Jersi sukan & seluar trek | hijau | a blue long-sleeved sports jersey with white stripes, and black track trousers |
| 34 | `u_hujan` | Pakaian hujan kuning | hijau | a long yellow raincoat with four buttons and the hood DOWN (not on her head), and dark-blue trousers |
| 35 | `z_pijama` | Pijama biru langit | hijau | sky-blue pyjamas with long sleeves and long trousers |
| 36 | `z_jalur` | Pijama jalur sage | magenta | sage-green striped pyjamas with long sleeves and long trousers |

## Senarai pose (44 untuk setiap pakaian)
- Arah 0 (Prompt A): `0-idle0`, `0-idle1`, `0-walk0`, `0-walk1`, `0-walk2`, `0-walk3`, `0-talk0`, `0-talk1`, `0-sit0`, `0-sittalk0`, `0-sittalk1`
- Arah 1 (Prompt A): `1-idle0`, `1-idle1`, `1-walk0`, `1-walk1`, `1-walk2`, `1-walk3`, `1-talk0`, `1-talk1`, `1-sit0`, `1-sittalk0`, `1-sittalk1`
- Arah 2 (Prompt A): `2-idle0`, `2-idle1`, `2-walk0`, `2-walk1`, `2-walk2`, `2-walk3`, `2-talk0`, `2-talk1`, `2-sit0`, `2-sittalk0`, `2-sittalk1`
- Arah 3 (Prompt B): `3-idle0`, `3-idle1`, `3-walk0`, `3-walk1`, `3-walk2`, `3-walk3`, `3-talk0`, `3-talk1`, `3-sit0`, `3-sittalk0`, `3-sittalk1`

Nama fail akhir: `<id>-<arah>-<aksi>.png`, contoh `t_mawar-3-sittalk1.png`.

## Petua
- ChatGPT selalu lupa warna latar: kalau latar jadi putih, kelabu atau ada bayang, minta "Make the background one flat solid {WARNA}, nothing else" dan buat semula.
- Kalau muka atau rambut berubah banyak, buat semula. Muka mesti sama dengan gambar pose.
- Buat 11 pose satu arah dalam satu sembang yang sama: pakaian akan lebih konsisten.
