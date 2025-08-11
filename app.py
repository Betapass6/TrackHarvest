import os
import re
import shutil
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
from yt_dlp import YoutubeDL
from fuzzywuzzy import fuzz

# ========== 1. SETUP SPOTIFY API ==========
SPOTIPY_CLIENT_ID = os.getenv('CLIENT_ID')
SPOTIPY_CLIENT_SECRET = os.getenv('CLIENT_SECRET')
PLAYLIST_LINK = os.getenv('PLAYLIST_LINK', 'https://open.spotify.com/playlist/63aOMpGXakIizfhsXu6p9E?si=vwsddk3OTNC6C_Ze4qfFIA')
DOWNLOAD_DIR = os.getenv('DOWNLOAD_DIR', 'downloads')
COOKIES_FILE = os.getenv('COOKIES_FILE')  # path ke cookies.txt (format Netscape)
if not COOKIES_FILE and Path('cookies.txt').exists():
    COOKIES_FILE = 'cookies.txt'
COOKIES_FROM_BROWSER = os.getenv('COOKIES_FROM_BROWSER')  # contoh: chrome, edge, firefox, brave
COOKIES_BROWSER_PROFILE = os.getenv('COOKIES_BROWSER_PROFILE')  # contoh: Default, Profile 1, dll
YTDLP_PLAYER_CLIENT = os.getenv('YTDLP_PLAYER_CLIENT', 'android')  # android (default) | ios | web | tv
MAX_CONCURRENCY = int(os.getenv('MAX_CONCURRENCY', '3'))
SEARCH_CANDIDATES = int(os.getenv('SEARCH_CANDIDATES', '3'))
FAST_MODE = os.getenv('FAST_MODE', 'false').strip().lower() == 'true'  # jika true, simpan m4a/opus tanpa konversi mp3
SUPPRESS_WARNINGS = os.getenv('SUPPRESS_WARNINGS', 'true').strip().lower() == 'true'
HTTP_USER_AGENT = os.getenv('HTTP_USER_AGENT')

# Pastikan direktori download ada
Path(DOWNLOAD_DIR).mkdir(parents=True, exist_ok=True)

if not SPOTIPY_CLIENT_ID or not SPOTIPY_CLIENT_SECRET:
    raise RuntimeError("Missing Spotify CLIENT_ID or CLIENT_SECRET in environment (.env)")

sp = spotipy.Spotify(auth_manager=SpotifyClientCredentials(
    client_id=SPOTIPY_CLIENT_ID,
    client_secret=SPOTIPY_CLIENT_SECRET
))

# Ambil ID Playlist dari URL
def extract_playlist_id(playlist_url):
    return playlist_url.split("/")[-1].split("?")[0]

# Ambil semua track dari playlist
def get_playlist_tracks(playlist_id):
    results = sp.playlist_items(playlist_id)
    tracks = results['items']
    while results['next']:
        results = sp.next(results)
        tracks.extend(results['items'])
    return tracks

def _sanitize_filename(name: str) -> str:
    """Sanitize string to be a safe Windows filename component."""
    # Replace invalid characters
    sanitized = ''.join('_' if c in '<>:"/\\|?*' else c for c in name)
    # Collapse whitespace
    sanitized = re.sub(r'\s+', ' ', sanitized).strip()
    # Remove trailing dots/spaces
    sanitized = sanitized.rstrip(' .')
    # Avoid reserved device names
    reserved = {
        'CON', 'PRN', 'AUX', 'NUL',
        'COM1', 'COM2', 'COM3', 'COM4', 'COM5', 'COM6', 'COM7', 'COM8', 'COM9',
        'LPT1', 'LPT2', 'LPT3', 'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9'
    }
    if sanitized.upper() in reserved:
        sanitized = f'_{sanitized}'
    # Limit length for safety
    return sanitized[:150] if len(sanitized) > 150 else sanitized


# ========== 2. CARI DAN DOWNLOAD DARI YOUTUBE ==========
def download_song(song_title, artist_name, duration_sec):
    query = f"{song_title} {artist_name} audio"

    safe_title = _sanitize_filename(song_title)
    safe_artist = _sanitize_filename(artist_name)
    mp3_filename = f"{safe_title} - {safe_artist}.mp3"
    output_path = os.path.join(DOWNLOAD_DIR, mp3_filename)

    # Skip jika sudah ada
    if os.path.exists(output_path):
        print(f"⏭️  Lewati (sudah ada): {mp3_filename}")
        return

    downloaded_paths = []

    def _hook(d):
        if d.get('status') == 'finished':
            path = d.get('info_dict', {}).get('filepath') or d.get('filename')
            if path:
                downloaded_paths.append(path)

    ydl_opts = {
        'format': 'bestaudio/best',
        'noplaylist': True,
        'quiet': True,
        'no_warnings': SUPPRESS_WARNINGS,
        'retries': 3,
        'extractor_retries': 3,
        'sleep_requests': 0.2,
        'windowsfilenames': True,
        'outtmpl': os.path.join(DOWNLOAD_DIR, f"{safe_title} - {safe_artist}.%(ext)s"),
        'postprocessors': ([] if FAST_MODE else [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }]),
        # Jangan gunakan match_filter agar tidak silent-skip semua kandidat
        # Pilih kandidat terbaik secara manual di bawah
        # Gunakan berbagai player_client untuk mengurangi 403
        'extractor_args': {
            'youtube': {
                'player_client': [YTDLP_PLAYER_CLIENT, 'web', 'ios', 'tv']
            }
        },
        'progress_hooks': [_hook],
        'postprocessor_hooks': [_hook],
    }

    # Set User-Agent jika ingin mensimulasikan iOS Safari (membantu menghindari 403 pada beberapa jaringan)
    if HTTP_USER_AGENT:
        ydl_opts['http_headers'] = {'User-Agent': HTTP_USER_AGENT}
    elif YTDLP_PLAYER_CLIENT == 'ios':
        ydl_opts['http_headers'] = {
            'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) '
                          'AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 '
                          'Mobile/15E148 Safari/604.1'
        }

    # Prefer cookies.txt jika disediakan, jika tidak pakai cookies dari browser (Chrome/Edge/Firefox/Brave)
    if COOKIES_FILE and os.path.exists(COOKIES_FILE):
        ydl_opts['cookies'] = COOKIES_FILE
    elif COOKIES_FROM_BROWSER:
        browser = COOKIES_FROM_BROWSER.strip().lower()
        if COOKIES_BROWSER_PROFILE:
            ydl_opts['cookiesfrombrowser'] = (browser, COOKIES_BROWSER_PROFILE)
        else:
            ydl_opts['cookiesfrombrowser'] = (browser,)

    try:
        # 1) Cari beberapa kandidat dulu tanpa download
        with YoutubeDL({**ydl_opts, 'postprocessors': [], 'progress_hooks': [], 'postprocessor_hooks': []}) as ydl_search:
            search_res = ydl_search.extract_info(f"ytsearch{SEARCH_CANDIDATES}:{query}", download=False)

        entries = search_res.get('entries') if isinstance(search_res, dict) else None
        if not entries:
            print("  ⚠️  Tidak menemukan kandidat di YouTube")
            return

        # 2) Skor tiap kandidat, pilih terbaik
        best = None
        best_score = -1
        for cand in entries:
            if not cand:
                continue
            vtitle = (cand.get('title') or '').lower()
            vdur = int(cand.get('duration') or 0)
            st = fuzz.token_set_ratio(song_title.lower(), vtitle)
            sa = fuzz.token_set_ratio(artist_name.lower(), vtitle)
            dd = abs(vdur - duration_sec)
            combined = st * 0.6 + sa * 0.3 + max(0, 100 - min(dd, 100)) * 0.1
            # Debug ringkas
            print(f"  🎯 {vtitle[:60]}... | title:{st} artist:{sa} durdiff:{dd}")
            if combined > best_score:
                best_score = combined
                best = cand

        # Ambil URL terbaik
        best_url = best.get('webpage_url') or best.get('url')
        if not best_url:
            print("  ⚠️  Tidak ada URL kandidat yang valid")
            return

        # 3) Download kandidat terbaik
        with YoutubeDL(ydl_opts) as ydl:
            ydl.extract_info(best_url, download=True)
        if os.path.exists(output_path):
            print(f"✅ Downloaded: {song_title} - {artist_name}")
        else:
            alt = next((p for p in downloaded_paths if os.path.exists(p)), None)
            if alt and alt != output_path:
                try:
                    Path(alt).replace(output_path)
                    print(f"✅ Downloaded: {song_title} - {artist_name}")
                    return
                except Exception:
                    pass
            print(f"⚠️  Selesai tanpa file: {song_title} - {artist_name} (mungkin diblok 403/cookies)")
    except Exception as e:
        print(f"❌ Gagal download: {song_title} - {artist_name}: {e}")

# Fungsi cocokkan judul, artis, dan durasi
def match_song(info, expected_title, expected_artist, expected_duration):
    video_title = info.get('title', '').lower()
    video_duration = info.get('duration', 0)

    score_title = fuzz.token_set_ratio(expected_title.lower(), video_title)
    score_artist = fuzz.token_set_ratio(expected_artist.lower(), video_title)
    duration_diff = abs(video_duration - expected_duration)

    # Debug (hapus jika tidak perlu)
    print(f"  🎯 Checking: {video_title}")
    print(f"     - Title Score: {score_title}")
    print(f"     - Artist Score: {score_artist}")
    print(f"     - Duration diff: {duration_diff}")

    if score_title > 80 and score_artist > 75 and duration_diff < 10:
        return None  # Cocok, tidak diblok
    return "Lagu tidak cocok"

# ========== 3. MAIN ==========
def main():
    # Pastikan FFmpeg tersedia untuk konversi audio oleh yt-dlp
    if not shutil.which("ffmpeg"):
        raise RuntimeError(
            "FFmpeg tidak ditemukan di PATH. Install FFmpeg dan pastikan ada di PATH. Contoh: \n"
            "- winget install Gyan.FFmpeg\n"
            "- choco install ffmpeg (jika pakai Chocolatey)\n"
            "- Atau unduh dari https://ffmpeg.org/download.html lalu tambahkan bin ke PATH"
        )

    playlist_id = extract_playlist_id(PLAYLIST_LINK)
    tracks = get_playlist_tracks(playlist_id)
    print(f"📃 Total lagu di playlist: {len(tracks)}")

    # Jalankan dengan concurrency agar lebih cepat
    from concurrent.futures import ThreadPoolExecutor, as_completed

    def _submit(item):
        track = item['track']
        if not track:
            return
        title = track['name']
        artists = ", ".join([artist['name'] for artist in track['artists']])
        duration = track['duration_ms'] // 1000
        print(f"\n🔍 Mencari: {title} - {artists}")
        download_song(title, artists, duration)

    with ThreadPoolExecutor(max_workers=max(1, MAX_CONCURRENCY)) as executor:
        futures = [executor.submit(_submit, item) for item in tracks]
        for _ in as_completed(futures):
            pass

if __name__ == "__main__":
    main()
