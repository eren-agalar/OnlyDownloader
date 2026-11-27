"""OnlyDownloader - YouTube video/ses indirici masaüstü uygulaması (yt-dlp + ffmpeg + pywebview)."""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
import hashlib
import tempfile
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import yt_dlp
from yt_dlp.utils import DownloadCancelled

APP_NAME, APP_VERSION = "OnlyDownloader", "2.1.0"
UPDATE_REPO = "eren-agalar/OnlyDownloader"
# test için: OD_FAKE_VERSION eski bir sürümü taklit eder, OD_UPDATE_DRYRUN kurulumu çalıştırmaz
CURRENT_VERSION = os.environ.get("OD_FAKE_VERSION") or APP_VERSION
HOST, PORT = "127.0.0.1", 8790
if getattr(sys, "frozen", False):  # PyInstaller exe
    BASE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("APPDATA") or Path.home()) / "OnlyDownloader"
DATA_FILE = DATA_DIR / "data.json"
JS_RUNTIMES = {"node": {}} if shutil.which("node") else {}

CODEC_NAMES = {"av01": "AV1", "vp09": "VP9", "vp9": "VP9", "avc1": "H.264",
               "mp4a": "AAC", "opus": "Opus", "ac-3": "AC-3", "ec-3": "E-AC-3"}
# Video kapsayıcıları: birleştirme biçimi ve gerekiyorsa yeniden kodlama hedefi
VIDEO_FMTS = {"mp4": {"merge": "mp4"}, "mkv": {"merge": "mkv"}, "webm": {"merge": "webm"},
              "mov": {"merge": "mov"}, "avi": {"merge": "mkv", "convert": "avi"}}
AUDIO_TARGETS = {"mp3", "m4a", "opus", "vorbis", "flac", "alac", "wav"}
LOSSLESS = {"flac", "alac", "wav"}
THUMB_FMTS = {"jpg", "png", "webp"}
EMBED_THUMB_OK = {"mp3", "m4a", "opus", "vorbis", "flac", "alac", "mp4", "mkv", "mov"}
FNAME_TEMPLATES = {"title": "%(title)s", "title_quality": "%(title)s [%(height)sp]",
                   "channel_title": "%(uploader)s - %(title)s",
                   "date_title": "%(upload_date>%Y-%m-%d)s %(title)s"}
ACTIVE = {"queued", "downloading", "processing"}

DEFAULT_SETTINGS = {
    "lang": "tr", "theme": "system", "accent": "green", "smart": False,
    "kind": "video", "quality": "best", "vformat": "mp4", "aformat": "mp3",
    "folder": str(Path.home() / "Downloads"), "fname": "title_quality",
    "subfolder": True, "embed": False,
    # tarayıcıdaki indir düğmesinin metni; arayüz seçili dile göre gönderir
    "blabel": "OnlyDownloader ile indir", "bsent": "Gönderildi",
}

lock = threading.RLock()
state = {"settings": dict(DEFAULT_SETTINGS), "items": []}
cancel_set = set()
pending = {"seq": 0, "url": None}  # tarayıcıdan gelen, diyalogda açılacak bağlantı
gui = {"main": None, "browser": None}


class AppError(Exception):
    """Arayüzün kendi dilinde göstereceği hata: mesaj 'err:<anahtar>[:<değer>]' biçimindedir."""
    def __init__(self, key, value=None):
        super().__init__(f"err:{key}" + (f":{value}" if value is not None else ""))


# ---------------------------------------------------------------- kalıcı veri

def load_state():
    old_dir = DATA_DIR.parent / "OnlyDownload"  # eski ad: ayarları ve kütüphaneyi taşı
    if not DATA_DIR.exists() and old_dir.is_dir():
        try:
            old_dir.rename(DATA_DIR)
        except OSError:
            pass
    try:
        data = json.loads(DATA_FILE.read_text("utf-8"))
        state["settings"].update(data.get("settings", {}))
        state["items"] = data.get("items", [])
        for it in state["items"]:  # kapanışta yarım kalanlar
            if it.get("status") in ACTIVE:
                it.update(status="error", error="err:interrupted")
    except (OSError, ValueError):
        pass


def save_state():
    with lock:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        tmp = DATA_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, ensure_ascii=False), "utf-8")
        tmp.replace(DATA_FILE)


def find_item(item_id):
    return next((it for it in state["items"] if it["id"] == item_id), None)


def new_item(**fields):
    item = {"id": uuid.uuid4().hex[:10], "created": time.time(), "status": "queued",
            "percent": 0, "title": None, "kind": "video", "parent": None}
    item.update(fields)
    with lock:
        state["items"].append(item)
    save_state()
    return item


def update_item(item_id, persist=False, **fields):
    with lock:
        item = find_item(item_id)
        if item:
            item.update(fields)
    if persist:
        save_state()


# ---------------------------------------------------------------- yardımcılar

def base_opts():
    return {"quiet": True, "no_warnings": True, "noprogress": True, "noplaylist": True,
            "js_runtimes": JS_RUNTIMES}


def codec_name(codec):
    if not codec or codec == "none":
        return "?"
    return CODEC_NAMES.get(codec.split(".")[0].lower(), codec)


def safe_name(name):
    return re.sub(r'[\\/:*?"<>|]+', " ", name or "").strip(" .")[:150] or "video"


def thumb_for(video_id):
    return f"https://i.ytimg.com/vi/{video_id}/mqdefault.jpg" if video_id else None


def clean_error(text):
    return re.sub(r"\x1b\[[0-9;]*m", "", str(text)).replace("ERROR: ", "").strip()


def playlist_url_of(url):
    q = parse_qs(urlparse(url).query)
    if "list" in q and "v" in q:
        return f"https://www.youtube.com/playlist?list={q['list'][0]}"
    return None


def read_clipboard():
    import ctypes
    from ctypes import wintypes
    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    user32.GetClipboardData.restype = wintypes.HANDLE
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    if not user32.OpenClipboard(None):
        return ""
    try:
        handle = user32.GetClipboardData(13)  # CF_UNICODETEXT
        if not handle:
            return ""
        ptr = kernel32.GlobalLock(handle)
        try:
            return ctypes.wstring_at(ptr).strip()
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()


# ---------------------------------------------------------------- bilgi alma

def get_info(url):
    opts = base_opts()
    opts["extract_flat"] = "in_playlist"
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    if info.get("_type") == "playlist":
        entries = [{"url": e.get("url") or f"https://www.youtube.com/watch?v={e['id']}",
                    "title": e.get("title"), "duration": e.get("duration"),
                    "thumbnail": thumb_for(e.get("id"))}
                   for e in info.get("entries") or [] if e]
        return {"type": "playlist", "title": info.get("title"), "channel": info.get("uploader"),
                "url": url, "entries": entries}

    videos, audios = [], []
    for f in info.get("formats", []):
        if f.get("protocol") not in ("https", "http"):
            continue
        vcodec, acodec = f.get("vcodec"), f.get("acodec")
        size = f.get("filesize") or f.get("filesize_approx")
        if vcodec not in (None, "none") and acodec in (None, "none") and f.get("height"):
            videos.append({"id": f["format_id"], "height": f["height"], "fps": round(f.get("fps") or 0),
                           "codec": codec_name(vcodec), "ext": f.get("ext"),
                           "tbr": round(f.get("tbr") or 0), "size": size,
                           "hdr": (f.get("dynamic_range") or "SDR") != "SDR"})
        elif vcodec in (None, "none") and acodec not in (None, "none"):
            audios.append({"id": f["format_id"], "codec": codec_name(acodec), "ext": f.get("ext"),
                           "abr": round(f.get("abr") or 0), "asr": f.get("asr"),
                           "channels": f.get("audio_channels"), "size": size,
                           "drc": "drc" in f["format_id"], "lang": f.get("language")})
    videos.sort(key=lambda v: (v["height"], v["fps"], v["tbr"]), reverse=True)
    audios.sort(key=lambda a: (not a["drc"], a["abr"]), reverse=True)
    return {"type": "video", "url": url, "title": info.get("title"), "channel": info.get("uploader"),
            "duration": info.get("duration"), "thumbnail": info.get("thumbnail"),
            "upload_date": info.get("upload_date"), "playlist_url": playlist_url_of(url),
            "videos": videos, "audios": audios}


# ---------------------------------------------------------------- indirme

def default_outtmpl(kind):
    key = state["settings"].get("fname", "title_quality")
    if kind != "video" and key == "title_quality":
        key = "title"
    return FNAME_TEMPLATES.get(key, "%(title)s") + ".%(ext)s"


def spec_from_prefs(url, kind, quality, fmt, folder):
    """Araç çubuğu ayarlarından (akıllı mod / oynatma listesi) indirme tarifi üretir."""
    if kind == "video":
        h = "" if quality == "best" else f"[height<={int(quality)}]"
        fmt = fmt if fmt in VIDEO_FMTS else "mp4"
        if fmt == "mp4":
            f = f"bv*{h}+ba[ext=m4a]/bv*{h}+ba/b{h}"
        elif fmt == "webm":
            f = f"bv*[vcodec~='^(vp0?9|av01)']{h}+ba[acodec=opus]/bv*{h}+ba/b{h}"
        elif fmt == "mov":
            f = f"bv*[vcodec^=avc1]{h}+ba[ext=m4a]/b[ext=mp4]{h}/bv*{h}+ba/b{h}"
        else:
            f = f"bv*{h}+ba/b{h}"
        return {"url": url, "mode": "av", "format": f, "container": fmt, "convert": None,
                "folder": folder, "outtmpl": default_outtmpl("video"), "parts": 2, "fallback": True}
    convert = None
    if fmt in AUDIO_TARGETS:
        convert = {"codec": fmt, "bitrate": None if quality == "best" else quality}
    return {"url": url, "mode": "a", "format": "bestaudio/best", "container": None,
            "convert": convert, "folder": folder, "outtmpl": default_outtmpl("audio"), "parts": 1}


def make_opts(item_id, parent_id, spec):
    folder = Path(spec["folder"])
    folder.mkdir(parents=True, exist_ok=True)
    parts, finished = spec.get("parts") or 1, [0]

    def on_progress(d):
        if item_id in cancel_set or (parent_id and parent_id in cancel_set):
            raise DownloadCancelled()
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            pct = (d.get("downloaded_bytes") or 0) * 100 / total if total else 0
            overall = min(99.0, (finished[0] * 100 + pct) / parts)
            update_item(item_id, status="downloading", percent=round(overall, 1),
                        speed=d.get("speed"), eta=d.get("eta"))
        elif d["status"] == "finished":
            finished[0] += 1

    def on_postprocess(d):
        if d["status"] == "started":
            update_item(item_id, status="processing", speed=None, eta=None)

    opts = base_opts()
    opts.update(format=spec["format"], paths={"home": str(folder)}, outtmpl=spec["outtmpl"],
                progress_hooks=[on_progress], postprocessor_hooks=[on_postprocess])
    pps, mode, cont = [], spec["mode"], spec.get("container")
    final_ext = None

    if mode == "t":  # kapak resmi
        if cont not in THUMB_FMTS:
            raise AppError("format")
        opts.update(skip_download=True, writethumbnail=True)
        pps.append({"key": "FFmpegThumbnailsConvertor", "format": cont, "when": "before_dl"})
    elif mode == "av":
        if cont not in VIDEO_FMTS:
            raise AppError("format")
        target = VIDEO_FMTS[cont]
        # akıllı modda uyumsuz codec gelirse MKV'ye düş
        opts["merge_output_format"] = target["merge"] + ("/mkv" if spec.get("fallback") and target["merge"] != "mkv" else "")
        if target.get("convert"):
            pps.append({"key": "FFmpegVideoConvertor", "preferedformat": target["convert"]})
        final_ext = target.get("convert") or cont
    elif mode == "v":
        if cont in VIDEO_FMTS:
            key = "FFmpegVideoConvertor" if VIDEO_FMTS[cont].get("convert") else "FFmpegVideoRemuxer"
            pps.append({"key": key, "preferedformat": cont})
            final_ext = cont
    elif mode == "a" and spec.get("convert"):
        conv = spec["convert"]
        if conv["codec"] not in AUDIO_TARGETS:
            raise AppError("format")
        pp = {"key": "FFmpegExtractAudio", "preferredcodec": conv["codec"]}
        if conv["codec"] not in LOSSLESS:
            pp["preferredquality"] = str(conv.get("bitrate") or "0")
        pps.append(pp)
        extra = ["-c:a", "alac"] if conv["codec"] == "alac" else []  # yt-dlp ALAC codec'ini kaybediyor
        if conv.get("samplerate"):
            extra += ["-ar", str(int(conv["samplerate"]))]
        if conv.get("channels"):
            extra += ["-ac", str(int(conv["channels"]))]
        if extra:
            opts["postprocessor_args"] = {"extractaudio": extra}
        final_ext = conv["codec"]

    if mode != "t" and state["settings"].get("embed"):
        pps.append({"key": "FFmpegMetadata", "add_metadata": True})
        if final_ext in EMBED_THUMB_OK:
            opts["writethumbnail"] = True
            pps.append({"key": "EmbedThumbnail"})
    if pps:
        opts["postprocessors"] = pps
    return opts


def describe(info, spec, path):
    ext = (Path(path).suffix[1:] if path else spec.get("container") or info.get("ext") or "").upper()
    if spec["mode"] == "t":
        return [ext]
    if spec["mode"] == "a":
        conv = spec.get("convert") or {}
        if conv.get("codec") in LOSSLESS:
            return [ext if conv["codec"] != "alac" else "ALAC"]
        kbps = conv.get("bitrate") or round(info.get("abr") or 0)
        return [ext, f"{kbps} kbps"] if kbps and kbps != "0" else [ext]
    out = [ext]
    if info.get("height"):
        out.append(f"{info['height']}p")
    if info.get("fps"):
        out.append(f"{round(info['fps'])}fps")
    return out


def glob_escape(text):
    return re.sub(r"([\[\]*?])", r"[\1]", text)


def remove_partials(expected):
    """İptal edilen indirmenin yarım dosyalarını (.part, .ytdl, .fNNN) siler."""
    if not expected:
        return
    path = Path(expected)
    for f in path.parent.glob(glob_escape(path.stem) + ".*"):
        if f.suffix in (".part", ".ytdl") or re.search(r"\.f[\w-]+\.\w+$", f.name):
            try:
                f.unlink()
            except OSError:
                pass


def run_single(item_id, spec, parent_id=None):
    expected = None
    try:
        with yt_dlp.YoutubeDL(make_opts(item_id, parent_id, spec)) as ydl:
            info = ydl.extract_info(spec["url"], download=False)
            if info.get("_type") == "playlist":
                raise AppError("is_playlist")
            expected = ydl.prepare_filename(info)
            update_item(item_id, title=info.get("title"), channel=info.get("uploader"),
                        duration=info.get("duration"), thumbnail=thumb_for(info.get("id")),
                        status="downloading")
            info = ydl.process_ie_result(info, download=True)
        if spec["mode"] == "t":
            path = str(Path(expected).with_suffix("." + spec["container"]))
        else:
            path = (info.get("requested_downloads") or [{}])[0].get("filepath")
        size = os.path.getsize(path) if path and os.path.exists(path) else None
        update_item(item_id, persist=True, status="done", percent=100, path=path, size=size,
                    meta=describe(info, spec, path), speed=None, eta=None)
    except DownloadCancelled:
        remove_partials(expected)
        update_item(item_id, persist=True, status="canceled", speed=None, eta=None)
    except Exception as e:
        update_item(item_id, persist=True, status="error", error=clean_error(e), speed=None, eta=None)


def run_playlist(pid, prefs):
    with lock:
        children = [c for c in state["items"] if c.get("parent") == pid]
    for child in children:
        if pid in cancel_set:
            update_item(child["id"], status="canceled")
            continue
        spec = spec_from_prefs(child["url"], prefs["kind"], prefs["quality"],
                               prefs["format"], prefs["folder"])
        run_single(child["id"], spec, parent_id=pid)
        refresh_playlist(pid)
    with lock:
        statuses = [c["status"] for c in state["items"] if c.get("parent") == pid]
    final = ("canceled" if pid in cancel_set else
             "done" if all(s == "done" for s in statuses) else "error")
    error = f"err:pl_failed:{statuses.count('error')}" if final == "error" else None
    update_item(pid, persist=True, status=final, error=error, percent=100 if final == "done" else None)
    refresh_playlist(pid)
    cancel_set.discard(pid)


def refresh_playlist(pid):
    with lock:
        kids = [c for c in state["items"] if c.get("parent") == pid]
        item = find_item(pid)
        if not item or not kids:
            return
        item["size"] = sum(c.get("size") or 0 for c in kids) or None
        item["done_count"] = sum(c["status"] == "done" for c in kids)
        if item["status"] in ACTIVE:
            item["status"] = "downloading"
            item["percent"] = round(sum((c.get("percent") or 0) if c["status"] != "canceled" else 100
                                        for c in kids) / len(kids), 1)
    save_state()


def start_playlist(pid, title, entries, prefs):
    if state["settings"].get("subfolder", True):
        prefs = dict(prefs, folder=str(Path(prefs["folder"]) / safe_name(title or "Playlist")))
    update_item(pid, persist=True, kind="playlist", title=title, count=len(entries),
                folder=prefs["folder"], thumbnail=entries[0]["thumbnail"] if entries else None,
                status="downloading", media=prefs["kind"])
    for e in entries:
        new_item(kind=prefs["kind"], parent=pid, url=e["url"], title=e.get("title"),
                 duration=e.get("duration"), thumbnail=e.get("thumbnail"))
    run_playlist(pid, prefs)


def current_prefs():
    s = state["settings"]
    return {"kind": s["kind"], "quality": s["quality"],
            "format": s["vformat"] if s["kind"] == "video" else s["aformat"], "folder": s["folder"]}


def quick_download(url):
    """Akıllı mod: pencere açmadan, araç çubuğu ayarlarıyla indirir."""
    prefs = current_prefs()
    item = new_item(kind=prefs["kind"], url=url)

    def work():
        try:
            info = get_info(url)
        except Exception as e:
            update_item(item["id"], persist=True, status="error", error=clean_error(e))
            return
        if info["type"] == "playlist":
            start_playlist(item["id"], info["title"], info["entries"], prefs)
        else:
            run_single(item["id"], spec_from_prefs(url, prefs["kind"], prefs["quality"],
                                                    prefs["format"], prefs["folder"]))
    threading.Thread(target=work, daemon=True).start()
    return item["id"]


def handle_external_url(url):
    """Uygulama içi tarayıcıdaki 'indir' düğmesi."""
    if state["settings"].get("smart"):
        quick_download(url)
    else:
        with lock:
            pending["seq"] += 1
            pending["url"] = url
    main = gui["main"]
    if main:
        main.restore()
        main.on_top = True
        main.on_top = False


# ---------------------------------------------------------------- tarayıcı penceresi

BROWSER_SCRIPT = r"""
(function (label, sent) {
  var b = document.getElementById('od-dl');
  if (b) { b.dataset.label = label; b.textContent = '↓ ' + label; return; }
  b = document.createElement('button');
  b.id = 'od-dl'; b.dataset.label = label;
  b.textContent = '↓ ' + label;
  b.style.cssText = 'position:fixed;right:24px;bottom:24px;z-index:2147483647;padding:12px 18px;' +
    'border:0;border-radius:10px;background:#22C55E;color:#0F172A;font:600 15px sans-serif;' +
    'cursor:pointer;box-shadow:0 6px 20px rgba(0,0,0,.35);display:none';
  b.onclick = function () { window.pywebview.api.download(location.href); b.textContent = '✓ ' + sent;
    setTimeout(function () { b.textContent = '↓ ' + b.dataset.label; }, 1500); };
  document.documentElement.appendChild(b);
  setInterval(function () {
    b.style.display = /[?&]v=|\/shorts\/|[?&]list=/.test(location.href) ? 'block' : 'none';
  }, 700);
})(%s, %s);
"""


class BrowserApi:
    def download(self, url):
        handle_external_url(url)


def inject_button(win):
    s = state["settings"]
    win.evaluate_js(BROWSER_SCRIPT % (json.dumps(s.get("blabel") or DEFAULT_SETTINGS["blabel"]),
                                      json.dumps(s.get("bsent") or DEFAULT_SETTINGS["bsent"])))


def open_browser(url=None):
    if gui["main"] is None:
        raise AppError("browser")
    import webview
    target = url or "https://www.youtube.com"
    if not re.match(r"^https?://", target):
        target = "https://" + target
    win = gui["browser"]
    if win is None:
        win = webview.create_window(f"{APP_NAME} — YouTube", target, width=1180, height=820,
                                    js_api=BrowserApi(), background_color="#0F172A")
        win.events.loaded += lambda: inject_button(win)
        win.events.closed += lambda: gui.update(browser=None)
        gui["browser"] = win
    else:
        win.load_url(target)
        win.restore()


def choose_folder(current):
    if gui["main"] is None:
        raise AppError("browser")
    import webview
    kind = getattr(getattr(webview, "FileDialog", None), "FOLDER", None) or webview.FOLDER_DIALOG
    result = gui["main"].create_file_dialog(kind, directory=current or "")
    return result[0] if result else None


# ---------------------------------------------------------------- HTTP

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_body(self, body, ctype, code=200):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, data, code=200):
        self.send_body(json.dumps(data, ensure_ascii=False).encode("utf-8"),
                       "application/json; charset=utf-8", code)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            self.send_body((BASE_DIR / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif path == "/i18n.js":
            self.send_body((BASE_DIR / "i18n.js").read_bytes(), "text/javascript; charset=utf-8")
        elif path.startswith("/lang/"):
            file = BASE_DIR / "lang" / os.path.basename(path)
            if file.suffix != ".js" or not file.is_file():
                return self.send_error(404)
            self.send_body(file.read_bytes(), "text/javascript; charset=utf-8")
        elif path.startswith("/fonts/"):
            name = os.path.basename(path)
            file = BASE_DIR / "fonts" / name
            if not file.is_file():
                return self.send_error(404)
            self.send_body(file.read_bytes(), "text/css" if name.endswith(".css") else "font/woff2")
        elif path == "/api/state":
            with lock:
                body = json.dumps({"settings": state["settings"], "items": state["items"],
                                   "pending": dict(pending), "gui": gui["main"] is not None,
                                   "version": {"app": CURRENT_VERSION, "ytdlp": yt_dlp.version.__version__},
                                   "update": dict(update)},
                                  ensure_ascii=False)
            self.send_body(body.encode("utf-8"), "application/json; charset=utf-8")
        else:
            self.send_error(404)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
            req = json.loads(self.rfile.read(length) or b"{}")
            self.send_json(self.route(urlparse(self.path).path, req))
        except Exception as e:
            self.send_json({"error": clean_error(e)}, 400)

    def route(self, path, req):
        if path == "/api/info":
            return get_info(req["url"].strip())
        if path == "/api/settings":
            with lock:
                state["settings"].update({k: v for k, v in req.items() if k in DEFAULT_SETTINGS})
            save_state()
            if gui["browser"] is not None and "lang" in req:
                inject_button(gui["browser"])
            return state["settings"]
        if path == "/api/download":
            spec = {k: req.get(k) for k in ("url", "mode", "format", "container", "convert", "parts")}
            spec["folder"] = req.get("folder") or state["settings"]["folder"]
            spec["outtmpl"] = safe_name(req.get("filename")) + ".%(ext)s"
            meta = req.get("meta") or {}
            kind = {"a": "audio", "t": "image"}.get(spec["mode"], "video")
            item = new_item(kind=kind, url=spec["url"], title=meta.get("title"),
                            thumbnail=meta.get("thumbnail"), duration=meta.get("duration"),
                            channel=meta.get("channel"))
            threading.Thread(target=run_single, args=(item["id"], spec), daemon=True).start()
            return {"id": item["id"]}
        if path == "/api/playlist":
            prefs = {"kind": req["kind"], "quality": req["quality"], "format": req["format"],
                     "folder": req.get("folder") or state["settings"]["folder"]}
            item = new_item(kind="playlist", url=req["url"], title=req.get("title"))
            threading.Thread(target=start_playlist, daemon=True,
                             args=(item["id"], req.get("title"), req["entries"], prefs)).start()
            return {"id": item["id"]}
        if path == "/api/quick":
            return {"id": quick_download(req["url"].strip())}
        if path == "/api/cancel":
            cancel_set.add(req["id"])
            return {"ok": True}
        if path == "/api/remove":
            with lock:
                state["items"] = [it for it in state["items"]
                                  if it["id"] != req["id"] and it.get("parent") != req["id"]]
            save_state()
            return {"ok": True}
        if path == "/api/clear":  # bitmiş, iptal edilmiş ve hatalı öğeleri listeden kaldır
            with lock:
                gone = {it["id"] for it in state["items"] if not it.get("parent") and it["status"] not in ACTIVE}
                state["items"] = [it for it in state["items"] if it["id"] not in gone and it.get("parent") not in gone]
            save_state()
            return {"removed": len(gone)}
        if path == "/api/open":
            item = find_item(req["id"]) or {}
            target = item.get("path") or item.get("folder")
            if not target or not os.path.exists(target):
                raise AppError("file_missing")
            if req.get("reveal") and os.path.isfile(target):
                subprocess.Popen(["explorer", "/select,", os.path.normpath(target)])
            else:
                os.startfile(target)
            return {"ok": True}
        if path == "/api/open-folder":
            folder = Path(state["settings"]["folder"])
            folder.mkdir(parents=True, exist_ok=True)
            os.startfile(folder)
            return {"ok": True}
        if path == "/api/open-data":
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            os.startfile(DATA_DIR)
            return {"ok": True}
        if path == "/api/choose-folder":
            return {"folder": choose_folder(req.get("current"))}
        if path == "/api/clipboard":
            return {"text": read_clipboard()}
        if path == "/api/browser":
            open_browser(req.get("url"))
            return {"ok": True}
        if path == "/api/update":
            if update["status"] in ("available", "error"):
                threading.Thread(target=install_update, daemon=True).start()
            return dict(update)
        raise AppError("bad_request")


# ---------------------------------------------------------------- zorunlu güncelleme

update = {"status": "idle", "current": CURRENT_VERSION}


def parse_version(text):
    return tuple(int(x) for x in re.findall(r"\d+", text or "")[:3]) or (0,)


def check_update():
    """GitHub'daki son sürüme bakar. Ulaşılamazsa uygulama kullanılabilir kalır (status=offline)."""
    update.update(status="checking")
    try:
        req = urllib.request.Request(f"https://api.github.com/repos/{UPDATE_REPO}/releases/latest",
                                     headers={"User-Agent": APP_NAME, "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            rel = json.load(resp)
        tag = rel.get("tag_name") or ""
        asset = next((a for a in rel.get("assets") or [] if re.search(r"Setup.*\.exe$", a.get("name", ""), re.I)), None)
        if asset and parse_version(tag) > parse_version(CURRENT_VERSION):
            update.update(status="available", latest=tag.lstrip("vV"), notes=(rel.get("body") or "")[:4000],
                          url=asset["browser_download_url"], size=asset.get("size"), digest=asset.get("digest"))
        else:
            update.update(status="none")
    except Exception as e:
        update.update(status="offline", error=clean_error(e))


def install_update():
    update.update(status="downloading", percent=0, error=None)
    try:
        folder = Path(tempfile.gettempdir()) / "OnlyDownloader-update"
        folder.mkdir(exist_ok=True)
        target = folder / os.path.basename(urlparse(update["url"]).path)
        digest = hashlib.sha256()
        req = urllib.request.Request(update["url"], headers={"User-Agent": APP_NAME})
        with urllib.request.urlopen(req, timeout=30) as resp, open(target, "wb") as out:
            total = int(resp.headers.get("Content-Length") or update.get("size") or 0)
            done = 0
            while chunk := resp.read(1 << 16):
                out.write(chunk)
                digest.update(chunk)
                done += len(chunk)
                if total:
                    update["percent"] = round(min(100, done * 100 / total), 1)
        expected = (update.get("digest") or "").lower()
        if expected.startswith("sha256:") and expected[7:] != digest.hexdigest():
            target.unlink(missing_ok=True)
            raise ValueError("SHA-256 doğrulaması başarısız")
        update.update(status="installing", percent=100)
        if os.environ.get("OD_UPDATE_DRYRUN"):
            update.update(dryrun_file=str(target), sha256=digest.hexdigest())
            return
        env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")  # yeniden açılan exe temiz başlasın
        subprocess.Popen([str(target), "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS"],
                         env=env, close_fds=True)
        time.sleep(1.5)  # arayüz "kuruluyor" mesajını göstersin
        os._exit(0)      # kurulum dosyaları değiştirebilsin diye uygulamayı kapat
    except Exception as e:
        update.update(status="error", error=clean_error(e))


def main():
    load_state()
    if getattr(sys, "frozen", False) or "--check-updates" in sys.argv:
        threading.Thread(target=check_update, daemon=True).start()
    if "--no-window" in sys.argv:  # pencere olmadan, sabit portta (test için)
        ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
        return

    import webview
    server = ThreadingHTTPServer((HOST, 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://{HOST}:{server.server_address[1]}/"
    gui["main"] = webview.create_window(APP_NAME, url, width=1100, height=760,
                                        min_size=(820, 560), background_color="#0F172A")
    webview.start(gui="edgechromium")


if __name__ == "__main__":
    main()
