<p align="center">
  <img src="icon.png" width="112" alt="OnlyDownloader logo">
</p>

<h1 align="center">OnlyDownloader</h1>

<p align="center">
  A clean desktop app for Windows that downloads YouTube videos, audio, playlists and thumbnails in the exact quality you choose.<br>
  <a href="#türkçe">Türkçe açıklama aşağıda</a>
</p>

<p align="center">
  <a href="../../releases/latest"><img alt="Download" src="https://img.shields.io/badge/download-Setup.exe-22C55E?style=for-the-badge&logo=windows&logoColor=white"></a>
  <img alt="Platform" src="https://img.shields.io/badge/platform-Windows%2010%20%2F%2011-0F172A?style=for-the-badge">
  <img alt="Languages" src="https://img.shields.io/badge/languages-53-3B82F6?style=for-the-badge">
  <a href="LICENSE"><img alt="License" src="https://img.shields.io/badge/license-MIT-A855F7?style=for-the-badge"></a>
</p>

<p align="center">
  <img src="docs/screenshots/main-dark.png" width="860" alt="OnlyDownloader library, dark theme">
</p>

---

## Contents

- [Features](#features)
- [Screenshots](#screenshots)
- [Download and install](#download-and-install)
- [How to use](#how-to-use)
- [Supported formats](#supported-formats)
- [Settings](#settings)
- [Languages](#languages)
- [Build from source](#build-from-source)
- [Project structure](#project-structure)
- [License](#license)
- [Türkçe](#türkçe)

## Features

- **Paste and go** – press *Paste link* (or `Ctrl+V` anywhere in the window) and a download window opens with every available quality.
- **Video, audio or both** – download video with sound, video only, audio only, or just the thumbnail.
- **Every quality YouTube offers** – from 144p up to 4K / 8K and HDR, filterable by codec (AV1, VP9, H.264) and frame rate, with an estimated file size for each option.
- **Many output formats** – MP4, MKV, WebM, MOV, AVI for video; MP3, M4A, Opus, OGG, FLAC, ALAC, WAV or the untouched original stream for audio; JPG, PNG, WebP for thumbnails.
- **Full audio control** – bitrate (64–320 kbps or best VBR), sample rate and stereo / mono.
- **Playlists** – paste a playlist link, pick the videos you want and download them in one go, each playlist in its own folder.
- **Smart mode** – one click: pasted links download immediately with the quality and format from the toolbar, no window.
- **Built-in YouTube browser** – browse YouTube inside the app; a *Download with OnlyDownloader* button appears on every video page.
- **Library** – all downloads in one searchable, sortable list with tabs for video, audio and playlists; live progress, speed, time left and cancel. Cancelled downloads leave no partial files behind.
- **Metadata and covers** – optionally embed title, channel and cover art into MP3, M4A, Opus, OGG, FLAC, ALAC, MP4, MKV and MOV files.
- **File name templates** – *Title*, *Title [quality]*, *Channel - Title* or *Date Title*.
- **Looks the way you like** – dark and light themes (or follow Windows), five accent colours.
- **53 languages**, including full right-to-left layouts for Arabic and Hebrew.
- **Always up to date** – on start the app checks GitHub for a new release; when one exists it must be installed before the app can be used. The installer is downloaded, verified against GitHub's SHA-256 checksum, installed and the app restarts by itself.
- **Private by design** – everything runs locally on your PC. No account, no telemetry, no ads. The only network calls are to YouTube for your downloads and to GitHub for the update check.

## Screenshots

| Video download | Audio download |
|---|---|
| ![Video download window](docs/screenshots/download-video.png) | ![Audio download window](docs/screenshots/download-audio.png) |

| Playlist download | Settings |
|---|---|
| ![Playlist download window](docs/screenshots/download-playlist.png) | ![Settings, general](docs/screenshots/settings-general.png) |

| Light theme | Download settings |
|---|---|
| ![Light theme](docs/screenshots/main-light.png) | ![Settings, downloads](docs/screenshots/settings-downloads.png) |

| Arabic (right-to-left) | English, expanded playlist |
|---|---|
| ![Arabic right-to-left layout](docs/screenshots/main-arabic-rtl.png) | ![English UI with an expanded playlist](docs/screenshots/main-english.png) |

> The screenshots use *Big Buck Bunny* and Blender Conference talks by the Blender Foundation (Creative Commons).

## Download and install

1. Download **`OnlyDownloader-Setup-<version>.exe`** from the [latest release](../../releases/latest) and run it.
   No administrator rights are needed; you can still choose "install for all users" in the wizard.
2. Install the two free tools OnlyDownloader relies on (once):

   ```powershell
   winget install Gyan.FFmpeg
   winget install OpenJS.NodeJS
   ```

   - **FFmpeg** merges video and audio and converts formats.
   - **Node.js** is used by yt-dlp to read YouTube's player.
   - **Microsoft Edge WebView2** draws the window; it is already part of Windows 10 / 11.
3. Start OnlyDownloader from the Start menu.

Settings and the library are stored in `%APPDATA%\OnlyDownloader`. Uninstalling from *Settings → Apps* removes the program but keeps that folder.

**Updates:** from version 2.1.0 the app installs new releases itself. When a newer version is published, a full-screen update window appears at start; press *Update now* and OnlyDownloader restarts on the new version a few seconds later. Without an internet connection the app opens normally. Version 2.0.0 has no updater, so install 2.1.0 once by hand.

## How to use

1. Copy a YouTube link (a video, a Short or a playlist).
2. Click **Paste link** or press `Ctrl+V` in the window.
3. Choose what to download, the format and the quality, optionally change the file name or folder, and press **Download**.
4. Follow the progress in the library. Double-click a finished item to open it, or use the folder button to show it in Explorer.

**Tips**

- Turn on **Smart mode** in the toolbar to skip the window: links download straight away with the toolbar settings.
- Click the **globe** icon to browse YouTube inside the app and download from any video page.
- If a video belongs to a playlist, the download window offers *Download whole playlist*.
- When downloads start failing after a YouTube change, update yt-dlp (see [Build from source](#build-from-source)) or install the newest release.

## Supported formats

| Type | Formats | Notes |
|---|---|---|
| Video (with audio) | MP4, MKV, WebM, MOV, AVI | WebM uses VP9/AV1 + Opus; MOV uses H.264 + AAC; AVI is re-encoded |
| Video only | MP4, MKV, WebM, MOV, AVI, original | No audio track |
| Audio | MP3, M4A (AAC), Opus, OGG (Vorbis), FLAC, ALAC, WAV, original | Bitrate, sample rate and channels are adjustable |
| Thumbnail | JPG, PNG, WebP | Highest resolution available |

Codecs that do not fit the chosen container are hidden automatically, so every option in the list actually works.
Note that FLAC, ALAC and WAV cannot improve quality: YouTube audio is already lossy.

## Settings

| Section | Options |
|---|---|
| General | Language, theme (system / dark / light), accent colour |
| Downloads | Default folder, file name template, smart mode, separate folder per playlist, embed thumbnail and info |
| Library | Clear finished items, open the data folder |
| About | App and yt-dlp version |

## Languages

Afrikaans · Asturianu · Bahasa Indonesia · Bahasa Melayu · Bosanski · Brezhoneg · Català · Čeština · Corsu · Cymraeg · Dansk · Deutsch · Eesti keel · English · Español · Euskara · Français · Gàidhlig · Galego · Hrvatski · Íslenska · Italiano · Latviešu · Lietuvių · Magyar · Nederlands · Norsk · Norsk (nynorsk) · O'zbek · Polski · Português · Português (Portugal) · Română · Shqip · Slovenčina · Slovenski · Suomi · Svenska · Tiếng Việt · Türkçe · Ελληνικά · Български · Русский · Српски · Українська · עברית · العربية · हिन्दी · ไทย · 한국어 · 中文 · 中文(繁體) · 日本語

Spotted a clumsy translation? Translations live in [`i18n.js`](i18n.js) (7 base languages) and [`lang/`](lang) (46 more). Pull requests are welcome; run `node lang/check.js` before sending one.

## Build from source

Requirements: Windows 10/11, Python 3.12+, FFmpeg and Node.js on `PATH`, and [Inno Setup 6](https://jrsoftware.org/isinfo.php) for the installer.

```powershell
git clone https://github.com/eren-agalar/OnlyDownloader.git
cd OnlyDownloader
python -m venv .venv
.venv\Scripts\python.exe -m pip install "yt-dlp[default]" pywebview pyinstaller pillow
```

| Script | What it does |
|---|---|
| `Baslat.bat` | Runs the app from source |
| `ExeOlustur.bat` | Updates yt-dlp and builds `dist\OnlyDownloader.exe` (PyInstaller, single file) |
| `Kurulum.bat` | Builds `dist\OnlyDownloader-Setup-<version>.exe` with Inno Setup |
| `Guncelle.bat` | Updates yt-dlp only |

For UI work without a window: `.venv\Scripts\python.exe server.py --no-window` and open `http://127.0.0.1:8790`.

## Project structure

```
server.py            backend: local HTTP API, yt-dlp downloads, library, settings, pywebview window
index.html           the whole user interface (HTML, CSS, JS)
i18n.js              translations for 7 base languages
lang/                46 more languages + key list, loader and checker
fonts/               IBM Plex Sans and JetBrains Mono (SIL OFL 1.1)
make_icon.py         draws icon.ico / icon.png
installer.iss        Inno Setup script
docs/screenshots/    images used in this README
```

The window is a [pywebview](https://pywebview.flowrl.com/) (Edge WebView2) view of a small HTTP server bound to `127.0.0.1` on a random port; downloads are handled by [yt-dlp](https://github.com/yt-dlp/yt-dlp) and [FFmpeg](https://ffmpeg.org).

## License

OnlyDownloader is released under the [MIT License](LICENSE). Bundled third-party components and their licenses are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

**Disclaimer:** only download content you have the right to download, such as your own videos or videos released under a free license, and respect YouTube's Terms of Service and copyright law in your country. OnlyDownloader is not affiliated with YouTube or Google.

---

## Türkçe

**OnlyDownloader**, YouTube videolarını, seslerini, oynatma listelerini ve kapak resimlerini istediğin kalitede indiren, Windows için sade bir masaüstü uygulamasıdır.

### Özellikler

- **Yapıştır ve indir:** *Bağlantıyı yapıştır* düğmesine bas (ya da pencerede `Ctrl+V`), tüm kalite seçenekleriyle indirme penceresi açılsın.
- **Video, ses ya da ikisi birden:** sesli video, sadece görüntü, sadece ses ya da sadece kapak resmi.
- **YouTube'daki her kalite:** 144p'den 4K / 8K ve HDR'ye kadar. Codec (AV1, VP9, H.264) ve kare hızına göre filtreleme, her seçenek için tahmini dosya boyutu.
- **Çok sayıda format:**
  - Video: MP4, MKV, WebM, MOV, AVI
  - Ses: MP3, M4A, Opus, OGG, FLAC, ALAC, WAV ya da dönüştürülmemiş orijinal akış
  - Kapak resmi: JPG, PNG, WebP
- **Ses ayarları:** bit hızı (64–320 kbps ya da en iyi VBR), örnekleme hızı, stereo / mono.
- **Oynatma listeleri:** listedeki videoları seçip tek seferde indir; her liste kendi klasörüne iner.
- **Akıllı mod:** yapıştırılan bağlantı, pencere açılmadan araç çubuğundaki ayarlarla hemen iner.
- **Uygulama içi YouTube tarayıcısı:** her video sayfasında *OnlyDownloader ile indir* düğmesi çıkar.
- **Kütüphane:**
  - Aranabilir, sıralanabilir liste; video, ses ve oynatma listesi sekmeleri.
  - Canlı ilerleme, hız, kalan süre ve iptal. İptal edilen indirme yarım dosya bırakmaz.
- **Kapak ve bilgi gömme:** başlık, kanal ve kapak resmi dosyanın içine yazılabilir.
- **Dosya adı biçimleri:** Başlık, Başlık [kalite], Kanal - Başlık, Tarih Başlık.
- **Görünüm:** koyu / açık tema (ya da Windows'a uy) ve beş vurgu rengi.
- **53 dil:** Arapça ve İbranice için sağdan sola düzen dahil.
- **Her zaman güncel:** uygulama açılışta GitHub'da yeni sürüm olup olmadığına bakar; varsa kullanmadan önce kurulması gerekir. Kurulum dosyası indirilir, GitHub'ın SHA-256 özetiyle doğrulanır, kurulur ve uygulama kendiliğinden yeniden açılır.
- **Gizlilik:** her şey bilgisayarında çalışır. Hesap, takip ya da reklam yok. İnternete yalnızca indirmeler için YouTube'a ve güncelleme kontrolü için GitHub'a bağlanır.

### Kurulum

1. [Son sürümden](../../releases/latest) **`OnlyDownloader-Setup-<sürüm>.exe`** dosyasını indirip çalıştır. Yönetici izni gerekmez.
2. Uygulamanın kullandığı iki ücretsiz aracı bir kez kur:

   ```powershell
   winget install Gyan.FFmpeg
   winget install OpenJS.NodeJS
   ```

3. OnlyDownloader'ı Başlat menüsünden aç.

Ayarlar ve kütüphane `%APPDATA%\OnlyDownloader` klasöründe tutulur. Programı kaldırmak bu klasörü silmez.

**Güncellemeler:** 2.1.0 sürümünden itibaren yeni sürümleri uygulama kendisi kurar. Yeni sürüm yayınlanınca açılışta tam ekran bir güncelleme penceresi çıkar; *Şimdi güncelle*'ye basınca birkaç saniye sonra uygulama yeni sürümle açılır. İnternet yoksa uygulama normal açılır. 2.0.0 sürümünde güncelleyici olmadığı için 2.1.0'ı bir kez elle kurman gerekir.

### Kullanım

1. Bir YouTube bağlantısı kopyala (video, Shorts ya da oynatma listesi).
2. **Bağlantıyı yapıştır** düğmesine bas ya da pencerede `Ctrl+V` yap.
3. Ne indireceğini, formatı ve kaliteyi seç; istersen dosya adını ve klasörü değiştir, sonra **İndir**'e bas.
4. İlerlemeyi kütüphanede izle. Biten dosyaya çift tıklayınca açılır.

YouTube'daki bir değişiklikten sonra indirmeler hata vermeye başlarsa en yeni sürümü kur ya da kaynaktan derliyorsan `ExeOlustur.bat` ile yt-dlp'yi güncelle.

### Lisans

[MIT lisansı](LICENSE). Yalnızca indirme hakkın olan içerikleri indir: kendi videoların ya da özgür lisanslı içerikler gibi. OnlyDownloader'ın YouTube veya Google ile bir bağlantısı yoktur.
