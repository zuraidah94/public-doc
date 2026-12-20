# Rujukan: 12 pakaian Ratu Cantik untuk Aisyah, Kavitha, Sasha dan Seri Anggerik

Sama macam kerja Ratu Cantik (`rujukan-ratu/`), tapi untuk 4 watak lain.

- `rujukan-watak/<watak>/<watak>-asal.jpg`: watak dalam 4 arah, macam dalam game sekarang.
- `rujukan-watak/<watak>/pose/<watak>-<arah>-<aksi><n>.jpg`: 44 pose watak itu (arah 0 depan, 1 sisi kiri, 2 tiga suku, 3 belakang; aksi idle0-1, walk0-3, talk0-1, sit0, sittalk0-1). Saiz dan kedudukan sama macam dalam game.
- Rujukan pakaian untuk setiap pose: `rujukan-ratu/hasil/<baju>/ratu-<baju>-<arah>-<aksi><n>.png` (Ratu Cantik dalam pose yang sama, bingkai yang sama).
- 12 pakaian: harian, kurung-moden, kerja-kilang, kerja-pejabat, kerja-sukan, baju-kurung, kebaya, raya, baju-tidur, kebaya-biru-laut, kebaya-mawar, kebaya-seri-kuning.
- Watak: aisyah (bertudung: kekalkan tudungnya dalam semua pakaian), kavitha (rambut tocang panjang), sasha (rambut ikal panjang), serianggerik (rambut sanggul).
- Hasil: `rujukan-watak/<watak>/hasil/<baju>/<watak>-<baju>-<arah>-<aksi><n>.png`, satu fail satu pose, 1024 x 1024, latar krim rata (235,227,214). Jumlah: 4 watak x 12 pakaian x 44 = 2112 fail.

## Prompt untuk ChatGPT / Codex

```
Repository: zuraidah94/public-doc, branch hf222-rujukan. Read rujukan-watak/SENARAI.md first.

Task: repaint four game characters - aisyah, kavitha, sasha, serianggerik - in the same 12 outfits that Ratu Cantik (Melur) already wears in rujukan-ratu/hasil/, in all 44 poses each.

For every character C, outfit O, direction D (0-3), action A and frame N:
- POSE + FACE + BODY: rujukan-watak/C/pose/C-D-AN.jpg (this is the character as she is in the game now).
- CLOTHES: rujukan-ratu/hasil/O/ratu-O-D-AN.png (the same pose on Ratu Cantik, already wearing outfit O).
- OUTPUT: rujukan-watak/C/hasil/O/C-O-D-AN.png

Rules for every image:
1. Keep C exactly as in her pose file: same face, skin tone, body, hair or tudung, height, pose, hands, feet, direction and position on the canvas. Only the clothes change.
2. Copy outfit O from the Ratu Cantik file of the same frame: same cut, colours, pattern, lace, sash/selendang, shoes. Do NOT copy Ratu Cantik's tiara, face or hair.
3. aisyah keeps her own pastel-pink tudung (shawl) on in every outfit, covering hair and neck, as in her pose file. The others keep their own hair: kavitha long black braid, sasha long wavy brown hair, serianggerik black low bun.
4. Modest clothing only: shoulders, upper arms, chest and legs covered as in the outfit reference (serianggerik's pose file shows a strapless gown - replace it fully with outfit O, no bare shoulders). No tattoos, no piercings except small earrings, no logos or brand names.
5. Same hand-painted game art style as the references: soft cel shading, clean dark outline, warm colours. Full body from head to shoes, nothing cropped.
6. Back view (direction 3) talking poses: only ONE raised hand, the same hand as in the pose file - no extra hand.
7. 1024 x 1024 PNG, flat cream background RGB(235,227,214), no shadow, no floor, no text, figure at the same size and place as in the pose file.

Work one character at a time (aisyah, kavitha, sasha, serianggerik). After each character, commit and push to hf222-rujukan with a message such as "Tambah 528 bingkai Aisyah dalam 12 pakaian". Check every image against its pose file before committing; redo any frame with a wrong face, a missing tudung, an extra hand, a cropped foot or the wrong outfit.
```
