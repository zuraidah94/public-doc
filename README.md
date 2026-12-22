# Rujukan: lukis semula versi bertudung dengan Codex generative AI

Cawangan khas `rujukan-tudung-ai` (repo public-doc). Rujukan ada di sini, dan semua hasil dimuat naik ke cawangan ini juga.
Cubaan Python/OpenCV dalam cawangan `rujukan-tudung` tidak diterima untuk versi bertudung, jadi setiap pose dilukis semula dengan penjanaan imej (generative AI), sama seperti lukisan pakaian sebelum ini.

`contoh.jpg`: atas ialah badan (pose dan baju kekal), bawah ialah rujukan tudung (bentuk dan warna tudung).

## Isi cawangan

- `badan/<watak>/<baju>/<watak>-<baju>-<arah>-<aksi><n>.webp`: lukisan yang sudah ada, TANPA tudung, 1024 x 1024, latar krim RGB(235,227,214).
  - `melur` (Ratu Cantik), `kavitha`, `sasha`, `serianggerik`: 12 pakaian (harian, kurung-moden, kerja-kilang, kerja-pejabat, kerja-sukan, baju-kurung, kebaya, raya, baju-tidur, kebaya-biru-laut, kebaya-mawar, kebaya-seri-kuning).
  - `nadia`: 39 pakaian Koleksi (nama folder ialah id Koleksi).
- `tudung-rujukan/<sumber>/<sumber>-<arah>-<aksi><n>.jpg`: pose yang sama dengan tudung, sebagai rujukan bentuk, lilitan dan warna tudung.
  - `nadia`, `kavitha`, `sasha`: tudung watak itu sendiri dalam game.
  - `tudung-contoh`: tudung Aisyah, untuk `melur` dan `serianggerik` (tiada lukisan bertudung sendiri).
- Arah: 0 depan, 1 sisi kiri, 2 tiga suku, 3 belakang. Aksi: idle0-1, walk0-3, talk0-1, sit0, sittalk0-1 (44 pose setiap pakaian).

## Prompt untuk ChatGPT Codex

```
Repository: zuraidah94/public-doc, branch rujukan-tudung-ai. Read README.md first and look at contoh.jpg. Upload every result to this same branch.

Task: repaint, with image generation (generative AI image editing), every pose of five game characters wearing a tudung (Malay head scarf). Characters and outfits:
- melur (Ratu Cantik): 12 outfits; kavitha: 12; sasha: 12; serianggerik (Seri Anggerik): 12; nadia: 39 Koleksi outfits.

For every character C, outfit O and frame key "<D>-<A><N>" (direction D 0-3, action A, frame N):
- BODY + POSE + OUTFIT + FACE: badan/C/O/C-O-D-AN.webp (the character as already painted, without a tudung).
- TUDUNG STYLE: tudung-rujukan/T/T-D-AN.jpg, the same pose wearing a tudung, where T = nadia, kavitha or sasha for those three, and T = tudung-contoh for melur and serianggerik.
- OUTPUT: hasil/C-tudung/O/C-tudung-O-D-AN.png

Rules for every image:
1. Edit the BODY image: add a tudung and change nothing else. Same face, eyes, expression, skin tone, body, pose, hands, feet, shoes, outfit (cut, colour, pattern, lace, selendang), size and position on the canvas.
2. The tudung is a smooth shawl-style hijab like the TUDUNG STYLE reference for the same frame: it fully covers the hair, ears and neck, frames the face snugly from forehead to chin, and drapes over the shoulders and upper chest (front views) or down the upper back (back views), following the pose. No hair, fringe, bun or braid is visible anywhere, including hair that was over the shoulders or down the back in the BODY image: the outfit is painted where that hair was.
3. Tudung colour, the same in all poses of one character and outfit:
   - nadia, kavitha, sasha: the colour of their own tudung in their TUDUNG STYLE reference.
   - melur: soft blush pink; she keeps her silver tiara, sitting neatly ON TOP of the tudung above the forehead (touching the fabric, not floating).
   - serianggerik: soft ivory cream.
4. Same hand-painted game art style as the references: soft cel shading, clean dark outline, warm colours. Full body from head to shoes, nothing cropped.
5. Modest clothing only. No tattoos, no piercings except small earrings (hidden under the tudung is fine), no logos, no text.
6. Back view (direction 3) talking poses: only ONE raised hand, the same hand as in the BODY image.
7. 1024 x 1024 PNG, flat cream background RGB(235,227,214), no shadow, no floor.

Keep the tudung identical in shape and colour across all 44 poses of one outfit, and across outfits of the same character, so the animation does not flicker.

Work one character at a time (melur, kavitha, sasha, serianggerik, nadia). Check every image against its BODY image before committing; redo any frame with a changed face, visible hair, a missing or floating tiara (melur), an extra hand, a cropped foot or a changed outfit. Also make hasil/semak/C-tudung.jpg contact sheets (one idle0 frame per outfit and direction). After each character, commit and push to rujukan-tudung-ai with a message such as "Lukis tudung Melur dalam 12 pakaian".
```
