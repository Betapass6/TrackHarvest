## TrackHarvest — Spotify Playlist to YouTube Audio Downloader

Download semua lagu dari playlist Spotify dengan mencari lagu di YouTube dan menyimpannya sebagai audio. Sudah dilengkapi sanitasi nama file untuk Windows, resume yang aman (skip jika sudah ada), dukungan cookies YouTube, dan mode paralel agar cepat.

### Fitur
- **Cari & unduh otomatis**: Ambil daftar track dari playlist Spotify, cari kandidat terbaik di YouTube, unduh audio terbaik.
- **Aman di Windows**: Nama file otomatis disanitasi, direktori `downloads/` dibuat otomatis.
- **Resume**: Skip kalau file sudah ada di `downloads/`.
- **Dukungan cookies YouTube**: Pakai `cookies.txt` (disarankan) atau cookies dari browser.
- **Kinerja**: Unduh paralel dengan `ThreadPool`, bisa non-konversi (FAST_MODE) agar makin cepat.

## Prasyarat
- Python 3.9+ (disarankan 3.10+)
- FFmpeg terpasang dan ada di PATH
  - Windows (winget): `winget install Gyan.FFmpeg`
  - Windows (Chocolatey): `choco install ffmpeg`
  - Manual: unduh dari `https://ffmpeg.org/download.html` dan tambahkan folder `bin` ke PATH
- Akun Spotify Developer (untuk `CLIENT_ID` dan `CLIENT_SECRET`)

## Instalasi
1) Kloning repo ini, lalu masuk ke foldernya.
2) (Opsional) Buat virtualenv dan aktifkan.
3) Install dependensi:
   ```bash
   pip install -r requirements.txt
   ```

## Konfigurasi
1) Duplikasi `env.example` menjadi `.env` lalu isi nilainya.
   - Wajib:
     - `CLIENT_ID` dan `CLIENT_SECRET` (Spotify).
   - Opsional (disarankan diisi):
     - `PLAYLIST_LINK` untuk playlist yang ingin diunduh.
     - `DOWNLOAD_DIR` (default: `downloads`).
     - `COOKIES_FILE` gunakan `cookies.txt` (format Netscape) agar terhindar dari blok/403.
     - `YTDLP_PLAYER_CLIENT` default `android` (bisa `web`/`ios`/`tv`).
     - `MAX_CONCURRENCY` jumlah unduhan paralel (mis. 3–6).
     - `FAST_MODE` `true` untuk simpan m4a/opus (tanpa konversi mp3) — jauh lebih cepat.
     - `SUPPRESS_WARNINGS` `true` untuk menyembunyikan peringatan yt-dlp yang tidak kritikal.
     - `SEARCH_CANDIDATES` jumlah kandidat hasil pencarian YouTube yang dipertimbangkan (default 3).

2) Menyiapkan cookies YouTube (disarankan)
   - Login ke YouTube di browser (bukan incognito).
   - Pasang ekstensi “Get cookies.txt (locally)” atau setara.
   - Buka `https://www.youtube.com`, ekspor cookies menjadi `cookies.txt` dan simpan di root proyek.
   - Pastikan `.env` memuat:
     ```ini
     COOKIES_FILE=cookies.txt
     ```
   - Alternatif (kurang stabil): cookies langsung dari browser.
     ```ini
     COOKIES_FROM_BROWSER=chrome   # atau edge/firefox/brave
     COOKIES_BROWSER_PROFILE="Default"  # contoh profil
     ```

Catatan: Jika pakai cookies dari browser dan muncul error lock database, tutup semua instance browser sebelum menjalankan script. `cookies.txt` menghindari masalah ini.

## Menjalankan
```bash
python app.py
```
- File akan tersimpan di folder `downloads/`. Script akan skip file yang sudah ada.

## Variabel Lingkungan yang Didukung
- `CLIENT_ID`, `CLIENT_SECRET`: kredensial Spotify (wajib).
- `PLAYLIST_LINK`: URL playlist Spotify (default terisi contoh).
- `DOWNLOAD_DIR`: folder tujuan (default `downloads`).
- `COOKIES_FILE`: path ke `cookies.txt` (format Netscape). Disarankan.
- `COOKIES_FROM_BROWSER`: `chrome`/`edge`/`firefox`/`brave` (opsional, alternatif dari cookies file).
- `COOKIES_BROWSER_PROFILE`: nama profil (mis. `Default`, `Profile 1`).
- `YTDLP_PLAYER_CLIENT`: `android` (default) | `web` | `ios` | `tv`.
- `HTTP_USER_AGENT`: override User-Agent (opsional).
- `MAX_CONCURRENCY`: jumlah unduhan paralel (default `3`).
- `SEARCH_CANDIDATES`: jumlah kandidat hasil pencarian YouTube (default `3`).
- `FAST_MODE`: `true` untuk simpan tanpa konversi mp3 (lebih cepat).
- `SUPPRESS_WARNINGS`: `true` menyembunyikan peringatan yt-dlp.

## Optimasi Kecepatan
- Naikkan `MAX_CONCURRENCY` (mis. 4–6), sesuaikan dengan CPU/jaringan.
- Aktifkan `FAST_MODE=true` agar tidak konversi ke mp3 (hemat waktu FFmpeg).
- Biarkan `SUPPRESS_WARNINGS=true` untuk output yang ringkas.
- Kurangi `SEARCH_CANDIDATES` jika ingin lebih cepat (mengurangi scoring kandidat).

## Troubleshooting
- “Sign in to confirm you’re not a bot” / 403
  - Pakai `COOKIES_FILE=cookies.txt` hasil ekspor dari browser yang sudah login YouTube.
  - Coba ganti `YTDLP_PLAYER_CLIENT` ke `web` atau `ios` jika `android` gagal di jaringan Anda.
- Chrome cookies error (lock DB)
  - Tutup semua Chrome, matikan background apps, atau gunakan `cookies.txt`.
- Tidak ada file walau terlihat “berhasil”
  - Script memverifikasi hasil dan memindahkan file yang terunduh dengan nama berbeda; jika masih kosong, cek koneksi atau coba player client lain.
- Playlist privat Spotify
  - Mode saat ini pakai Client Credentials (hanya playlist publik). Untuk playlist privat dibutuhkan OAuth user login (belum diimplementasikan di proyek ini).

## Struktur Proyek (ringkas)
- `app.py`: script utama.
- `requirements.txt`: dependensi Python.
- `env.example`: contoh konfigurasi `.env`.
- `downloads/`: output file audio.
- `cookies.txt`: cookies YouTube (jangan di-commit; tambahkan ke `.gitignore`).

## Lisensi & Penggunaan
Proyek ini untuk pembelajaran dan penggunaan pribadi. Pastikan mematuhi ketentuan layanan YouTube/Spotify dan hukum setempat terkait pengunduhan konten.


