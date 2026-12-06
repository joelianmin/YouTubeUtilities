# YouTubeUtilities

Kumpulan script Python kecil untuk bekerja dengan video YouTube:

- **`yt_caption.py`**: ambil caption/subtitle dari link YouTube.
- **`translate_file.py`**: terjemahkan file teks atau subtitle dari bahasa Inggris ke bahasa Indonesia memakai [Claude Code](https://claude.com/claude-code).

Kedua script bisa dipakai bersama: ambil caption bahasa Inggris, lalu terjemahkan ke bahasa Indonesia dengan format dan timestamp tetap utuh.

## Persyaratan

- Python 3.9 atau lebih baru
- Library `youtube-transcript-api` (untuk `yt_caption.py`)
- Claude Code CLI (`claude`) yang sudah login (untuk `translate_file.py`)

## Instalasi

```bash
git clone https://github.com/joelianmin/YouTubeUtilities.git
cd YouTubeUtilities
pip install -r requirements.txt
```

Untuk `translate_file.py`, install Claude Code lalu login sekali:

```bash
curl -fsSL https://claude.ai/install.sh | bash
claude   # ikuti langkah login, lalu keluar
```

## `yt_caption.py`: ambil caption YouTube

```bash
python3 yt_caption.py <link-atau-video-id> [opsi]
```

| Opsi | Keterangan |
|---|---|
| `-l, --lang` | Urutan prioritas bahasa. Default: `id en` |
| `-f, --format` | `txt` (teks saja), `ts` (teks + timestamp), `srt`, `vtt`, `json`. Default: `txt` |
| `-o, --output` | Simpan ke file. Tanpa opsi ini, hasil dicetak ke layar |
| `-t, --translate` | Pakai terjemahan otomatis YouTube ke bahasa tertentu, misalnya `id` |
| `--list` | Tampilkan daftar caption yang tersedia saja |

Link yang diterima: `watch?v=`, `youtu.be/`, `/shorts/`, `/embed/`, `/live/`, atau video ID 11 karakter.

Contoh:

```bash
# Lihat bahasa caption yang tersedia
python3 yt_caption.py "https://www.youtube.com/watch?v=VIDEO_ID" --list

# Teks dengan timestamp
python3 yt_caption.py "https://youtu.be/VIDEO_ID" -f ts

# Simpan subtitle SRT bahasa Inggris
python3 yt_caption.py "VIDEO_ID" -l en -f srt -o caption_en.srt
```

Contoh hasil format `ts`:

```
[00:11] I've been coaching and advising
[00:13] leaders for over 25 years, and I've
```

Kalau bahasa yang diminta tidak ada, script memakai caption pertama yang tersedia (termasuk caption otomatis) dan memberi tahu di layar.

## `translate_file.py`: terjemahkan Inggris ke Indonesia

```bash
python3 translate_file.py <file> [opsi]
```

| Opsi | Keterangan |
|---|---|
| `-o, --output` | File hasil. Default: `<nama>_id<ekstensi>` |
| `-m, --model` | Model Claude: `sonnet`, `opus`, atau `haiku`. Default: `sonnet` |
| `-c, --chunk` | Jumlah baris per permintaan. Default: `80` |
| `-w, --workers` | Jumlah permintaan yang dikirim bersamaan. Default: `3` |
| `--timeout` | Batas waktu per permintaan dalam detik. Default: `300` |

Format yang didukung: `.txt`, `.md`, `.srt`, `.vtt`, dan file caption `[mm:ss] teks` dari `yt_caption.py -f ts`.

Contoh:

```bash
# Hasil disimpan sebagai caption_en_id.srt
python3 translate_file.py caption_en.srt

# Pilih nama file hasil dan model
python3 translate_file.py artikel.md -o artikel_id.md -m opus
```

### Cara kerja

1. File dibaca per baris. Nomor subtitle, timestamp, baris kosong, header VTT, serta tanda heading, daftar, dan kutipan Markdown disalin apa adanya.
2. Hanya teks yang perlu diterjemahkan yang dikirim ke Claude Code (`claude -p`), dibagi per bagian dan diberi nomor baris.
3. Hasil terjemahan dipasang kembali ke baris yang sama, sehingga jumlah baris dan timestamp tidak berubah.
4. Kalau ada baris yang tidak kembali, script mencoba lagi sampai 2 kali. Kalau tetap gagal, baris itu dibiarkan dalam bahasa Inggris dan nomornya ditampilkan di layar.

### Catatan

- Setiap bagian file dihitung sebagai satu permintaan ke Claude Code, jadi file besar memakai kuota langganan Claude kamu.
- Pada subtitle, satu kalimat sering terpotong di dua baris. Terjemahan tetap dipotong di tempat yang sama supaya pas dengan timestamp, jadi kadang susunan kalimatnya terasa agak kaku.

## Contoh alur lengkap

```bash
# 1. Ambil caption bahasa Inggris sebagai SRT
python3 yt_caption.py "https://www.youtube.com/watch?v=VIDEO_ID" -l en -f srt -o video_en.srt

# 2. Terjemahkan ke bahasa Indonesia
python3 translate_file.py video_en.srt -o video_id.srt
```

## Batasan

- `yt_caption.py` hanya bisa mengambil caption kalau video tersebut punya caption (manual atau otomatis).
- YouTube bisa memblokir alamat IP yang mengirim terlalu banyak permintaan. Kalau itu terjadi, script menampilkan pesan error.
- Hormati hak cipta pemilik video saat memakai atau membagikan caption yang diambil.

## Lisensi

Dirilis di bawah [Lisensi MIT](LICENSE).
