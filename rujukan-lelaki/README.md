# Rujukan: enam watak lelaki baru (asli) dalam semua pose

Cawangan khas `rujukan-lelaki` (repo public-doc). Rujukan ada di sini, dan semua hasil dimuat naik ke cawangan ini juga.
Watak ini ASLI (rekaan), bukan meniru mana-mana orang sebenar.

- `konsep/<n>-<watak>.png`: rupa setiap watak (wajah, rambut, pakaian), dilukis dengan Hugging Face.
- `pose/<watak>/<watak>-<arah>-<aksi><n>.jpg`: pose dari lukisan lelaki yang sudah ada dalam game, 1024 x 1024, latar krim RGB(235,227,214). Pose, saiz dan kedudukan diambil dari sini.
- Arah: 0 depan, 1 sisi kiri, 2 tiga suku, 3 belakang. Aksi: idle0-1, walk0-3, talk0-1, sit0, sittalk0-1 (44 pose setiap watak).
- `contoh-lelaki.jpg`: atas rupa watak, bawah satu contoh pose.
- Hasil: `hasil/<watak>/<watak>-<arah>-<aksi><n>.png`

| Watak | Rupa |
|---|---|
| faris | Lelaki Melayu ~32, rambut hitam beralun pendek, janggut penuh pendek, sweater rajut krim berbutang di bahu, seluar kelabu gelap, kasut loafer coklat |
| junhao | Lelaki Cina Malaysia ~27, rambut coklat gelap berlapis dengan jambul ke tepi, TANPA cermin mata, sut hitam, kemeja putih, tali leher hitam, kasut hitam |
| ethan | Lelaki Cina Malaysia ~29, cermin mata bulat berbingkai logam nipis, rambut coklat gelap tebal disisir ke atas, sut biru gelap, kemeja putih, tali leher hitam, jam tangan perak, kasut hitam |
| aiman | Lelaki Melayu ~26, rambut hitam lurus berponi penuh, kot hitam panjang berkolar tegak dengan kolar kemeja putih, seluar hitam, kasut hitam |
| daniel | Lelaki Melayu ~33, rambut coklat pendek kemas, janggut nipis terjaga, sut hitam tiga helai, kemeja putih, tali leher merah tua, sapu tangan poket putih, kasut hitam |
| arjun | Lelaki India Malaysia ~31, rambut coklat gelap separuh panjang kusut, janggut tipis, jaket kulit hitam, baju-T gelap, gelang anyaman firus, jeans biru gelap, but hitam |

## Prompt untuk ChatGPT Codex

```
Repository: zuraidah94/public-doc, branch rujukan-lelaki. Read rujukan-lelaki/README.md first and look at rujukan-lelaki/contoh-lelaki.jpg. Upload every result to this same branch.

Task: paint, with image generation (generative AI image editing), six ORIGINAL fictional game characters in every pose: faris, junhao, ethan, aiman, daniel, arjun (44 poses each, 264 images).

For every character C and frame key "<D>-<A><N>" (direction D 0-3, action A, frame N):
- LOOK (face, hair, beard, glasses, outfit, colours): rujukan-lelaki/konsep/<n>-C.png and the table in README.md.
- POSE + BODY SIZE + POSITION: rujukan-lelaki/pose/C/C-D-AN.jpg (a man already in the game, in the same pose).
- OUTPUT: rujukan-lelaki/hasil/C/C-D-AN.png

Rules for every image:
1. Repaint the POSE image as character C: keep exactly the same pose, direction, arm and leg positions, hands, body size, head size and position on the canvas, so the frames animate together. Only the face, hair, beard, glasses and clothes change, to match the LOOK image.
2. Replace the sarong and sandals of the pose image with C's own trousers and shoes. junhao has NO glasses even if the pose image has them.
3. The face must look like C's LOOK image in every frame (same face shape, eyes, hair, beard). Back views (direction 3) show the back of the hair and outfit.
4. Same hand-painted game art style as the pose images: soft painterly shading, light watercolor texture, clean dark outlines, warm colours. Full body from head to shoes, nothing cropped.
5. Modest clothing, no tattoos, no piercings, no logos, no text. These are original characters: do not make them look like any real person.
6. Back view (direction 3) talking poses: only ONE raised hand, the same hand as in the pose image.
7. 1024 x 1024 PNG, flat cream background RGB(235,227,214), no shadow, no floor.

Keep each character identical in face, hair and outfit across all 44 poses so the animation does not flicker.

Check every image against its POSE and LOOK images before committing; redo any frame with a changed pose, a different face, an extra hand, a cropped foot or a changed outfit. Also make rujukan-lelaki/hasil/semak/C.jpg contact sheets (idle0 in each direction plus walk1 and sit0). Work one character at a time, and after each one commit and push to rujukan-lelaki with a message such as "Lukis Faris dalam 44 pose".
```
