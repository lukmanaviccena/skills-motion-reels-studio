# Motion Reels Studio untuk Muse

Buat video edukasi vertikal dari naskah dan rekaman. Contoh Kaizen memakai ilustrasi 2D, kartu kertas krem dan caption per kata. Renderer berjalan di CPU tanpa browser. Gunakan [SKILL.md](SKILL.md) untuk instruksi produksi, timing dan QA.

| Profil | Output |
|---|---|
| Still | PNG pada detik pilihan |
| Preview | 360×640 atau 540×960 |
| Default | 720×1280, 24 fps |
| Referensi | 1080×1920, 30 fps |

Ekspor menghasilkan MP4, SRT dan laporan QA JSON. Tambahkan `--sheet` untuk menyimpan 12 cuplikan frame sumber dalam `.sheet.jpg` tanpa proses render kedua. Tanpa VO, hasilnya video senyap. `--clean` menghilangkan caption tertanam saja. Renderer tidak mengubah tempo atau menambahkan musik.

## Pemasangan di Muse

Gunakan tahap 6b [panduan muse-love](https://github.com/lukmanaviccena/muse-love/blob/main/PANDUAN.md) dari rilis yang mencantumkan `motion_reels_studio`. Untuk instalasi lama, periksa rencana upgrade dan konflik dahulu. Jangan menimpa salinan lokal atau memasang ulang CORE. Cari ID tersebut lewat muse.skill_search dan cocokkan lokasinya dengan ~/workspace/custom-skills/motion_reels_studio/.

## Uji lokal

Pakai Python 3.10+ dengan Pillow, NumPy dan FFmpeg/FFprobe dari CORE. `check.py` membuat still sementara. `--render` menambahkan uji encode dan decode empat detik. `scripts/transcribe.py` memerlukan Faster Whisper Tiny lokal hanya bila membuat timestamp dari VO baru.

```bash
source "$HOME/workspace/production-video/config/production.env"
"$P/python-venv/bin/python" -B check.py --render
```

- [Contoh fokus](assets/starter.py) dan [timeline](assets/starter.json): ganti isi keduanya untuk topik lain.
- [Contoh Kaizen](assets/kaizen.py) dan [timing Bian](assets/bian.json): 29 cue, VO sekitar 33,49 detik, jam animasi 41 detik. Tanpa rekaman, gunakan sebagai demo visual saja.
- `REELS_FONT` memilih font lokal. `REELS_CJK` opsional untuk kanji. Default memakai label Latin jika font Jepang tidak ditentukan.
- Gunakan hanya materi berizin. Identitas visual contoh tidak otomatis berlaku untuk proyek lain. Rekaman, video, font dan model tidak disertakan. Tidak ada klaim afiliasi dengan merek dalam contoh.
