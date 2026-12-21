# Rujukan: tudung untuk watak yang sudah dilukis tanpa tudung, dan Aisyah tanpa tudung

Cawangan khas `rujukan-tudung` (repo public-doc). Semua rujukan ada di sini, dan semua hasil dimuat naik ke cawangan ini juga.
Kerja ini guna **Python + OpenCV** (tukar dan cantum bahagian gambar, tanpa melukis semula dengan AI), supaya badan, baju dan pose kekal sama seperti lukisan yang sudah ada.

`contoh.jpg` menunjukkan idea kerja ini untuk satu pose.

## Isi cawangan

- **Badan (baju sudah dilukis)**: `badan/<watak>/<baju>/<watak>-<baju>-<arah>-<aksi><n>.webp`, 1024 x 1024, latar krim RGB(235,227,214).
  - `melur` (Ratu Cantik), `kavitha`, `sasha`, `serianggerik`: 12 pakaian tanpa tudung (harian, kurung-moden, kerja-kilang, kerja-pejabat, kerja-sukan, baju-kurung, kebaya, raya, baju-tidur, kebaya-biru-laut, kebaya-mawar, kebaya-seri-kuning).
  - `nadia`: 39 pakaian Koleksi tanpa tudung (nama folder ialah id Koleksi, contoh `t_mawar`, `k_blazer`, `laut`, `pink`, `kuning`).
  - `aisyah`: 12 pakaian yang sama, BERTUDUNG.
  - `badan/<watak>/titik-muka.json`: titik muka setiap pose pada kanvas 1024 (`el`/`er` mata kiri/kanan, `bl`/`br` kening, `lo`/`li` bibir, `ck` pipi, `ov` bujur muka), kunci `"<arah>-<aksi><n>"`. Titik ini dari lukisan asal pose yang sama; lukisan baju dibuat pada pose itu, jadi titiknya hampir tepat (semak dan betulkan sedikit jika perlu).
- **Kepala (sumber tudung atau rambut)**: `kepala/<sumber>/<sumber>-<arah>-<aksi><n>.webp` (RGBA, latar lutsinar) + `-mask.png` + `titik-muka.json`, pada kedudukan kanvas yang sama.
  - `kepala/nadia`, `kepala/kavitha`, `kepala/sasha`: watak itu sendiri BERTUDUNG (lukisan dalam game).
  - `kepala/tudung-contoh`: Aisyah bertudung, sebagai bentuk tudung untuk `melur` dan `serianggerik` (tiada lukisan bertudung sendiri).
  - `kepala/aisyah`: Aisyah TANPA tudung (rambut sanggul), untuk kerja B.
  - Topeng (`-mask.png`): merah = kulit, hijau = rambut ATAU tudung (pada sumber bertudung, hijau ialah tudung), biru = baju (255 atas, 128 bawah).
- Arah: 0 depan, 1 sisi kiri, 2 tiga suku, 3 belakang. Aksi: idle0-1, walk0-3, talk0-1, sit0, sittalk0-1 (44 pose setiap pakaian).

## Prompt untuk ChatGPT Codex

```
Repository: zuraidah94/public-doc, branch rujukan-tudung. Read README.md first and look at contoh.jpg. Upload every result to this same branch.

Use Python with OpenCV, NumPy and Pillow only. Do NOT generate or repaint images with an AI image model: cut, warp, recolour and blend the existing pixels, so every body, outfit and pose stays exactly as already painted.

JOB A - add a tudung (head covering) to characters already painted without one:
- melur (12 outfits), kavitha (12), sasha (12), serianggerik (12), nadia (39 Koleksi outfits).
- Body: badan/<C>/<O>/<C>-<O>-<D>-<A><N>.webp. Tudung source for the same frame key "<D>-<A><N>":
  nadia -> kepala/nadia, kavitha -> kepala/kavitha, sasha -> kepala/sasha, melur and serianggerik -> kepala/tudung-contoh.
- For each frame: align the tudung source to the body's head with a similarity transform from the face points (eye centres from el/er, mouth centre from lo) in the two titik-muka.json files. Take ONLY the tudung layer from the source (not its face): the GREEN pixels of its -mask.png (green = tudung on these sources; red = skin, blue = clothes). Paste it onto the body so the body keeps its own face, eyes, mouth and skin.
- Remove all hair that is still visible outside the tudung (dark hair on the shoulders, back or chest, a bun behind the head, the fringe): fill those pixels from the surrounding outfit with cv2.inpaint or by extending the outfit's colour and texture. No hair may show under or beside the tudung.
- The tudung covers the hair, ears and neck completely, sits snugly round the face (forehead to chin), and drapes over the shoulders and upper chest like the source.
- Tudung colour: kavitha, sasha and nadia keep their own tudung colour from the source. melur and serianggerik: recolour the source tudung (keep its shading) to a soft solid colour that suits each outfit, the same colour in all 44 poses of one outfit (for example a light tint of the outfit's main colour, or cream for dark outfits). melur keeps her tiara: copy the tiara pixels from her body frame and place them on top of the tudung, above the forehead.
- Edges: feather 1-2 px, match the painting's dark outline, no halo, no gaps between tudung and face.
- Output: hasil/<C>-tudung/<O>/<C>-tudung-<O>-<D>-<A><N>.png

JOB B - Aisyah without a tudung:
- Body: badan/aisyah/<O>/aisyah-<O>-<D>-<A><N>.webp (she wears a tudung there).
- Head and hair: kepala/aisyah (Aisyah's own face with her hair in a bun, no tudung), aligned by face points as in job A.
- Replace the whole tudung (head part and the drape over the shoulders, chest and back) with: Aisyah's head and hair from kepala/aisyah, her neck in her own skin colour, and the outfit's neckline and shoulders. For the neckline/shoulder/chest area under the old drape, take that area from badan/serianggerik/<O>/serianggerik-<O>-<D>-<A><N>.webp (the same outfit in the same pose), warp it to Aisyah's shoulders and blend it in; recolour any skin from it to Aisyah's skin tone.
- Output: hasil/aisyah-rambut/<O>/aisyah-rambut-<O>-<D>-<A><N>.png

Rules for every image:
1. 1024 x 1024 PNG, flat cream background RGB(235,227,214), the figure in the same size and position as its body file. Nothing cropped; feet and shoes unchanged.
2. Same hand-painted style; no new objects; no text; no logos.
3. Modest: with a tudung no hair or neck shows; outfits stay as painted.
4. Back view (direction 3) and side views must look right too: the tudung drape follows the back and shoulders.
5. Check every image against its body file and the source; redo any frame where the face moved, hair still shows, the tudung floats away from the head, or there is a seam.

Also write tools/tudung.py (the script you used) and hasil/semak/<C>-tudung.jpg and hasil/semak/aisyah-rambut.jpg contact sheets (one idle0 frame per outfit and direction).

Work one character at a time (aisyah-rambut, melur, kavitha, sasha, serianggerik, nadia). After each, commit and push to rujukan-tudung with a message such as "Tambah tudung Melur dalam 12 pakaian".
```
