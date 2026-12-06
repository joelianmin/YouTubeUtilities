#!/usr/bin/env python3
"""
Ambil caption/subtitle dari link YouTube.

Contoh:
  python3 yt_caption.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
  python3 yt_caption.py "https://youtu.be/dQw4w9WgXcQ" -l id en -f srt -o hasil.srt
  python3 yt_caption.py dQw4w9WgXcQ --list

Butuh: pip install youtube-transcript-api
"""
import argparse
import json
import re
import sys

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api.formatters import (
    JSONFormatter,
    SRTFormatter,
    TextFormatter,
    WebVTTFormatter,
)

ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def extract_video_id(url_or_id: str) -> str:
    s = url_or_id.strip()
    if ID_RE.match(s):
        return s
    patterns = [
        r"(?:v=|/v/|vi=)([A-Za-z0-9_-]{11})",
        r"youtu\.be/([A-Za-z0-9_-]{11})",
        r"/(?:embed|shorts|live)/([A-Za-z0-9_-]{11})",
    ]
    for p in patterns:
        m = re.search(p, s)
        if m:
            return m.group(1)
    raise ValueError(f"Tidak bisa menemukan video ID dari: {url_or_id}")


def fmt_ts(seconds: float) -> str:
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def main() -> int:
    ap = argparse.ArgumentParser(description="Ambil caption dari video YouTube")
    ap.add_argument("url", help="Link YouTube atau video ID")
    ap.add_argument("-l", "--lang", nargs="+", default=["id", "en"],
                    help="Urutan prioritas bahasa (default: id en)")
    ap.add_argument("-f", "--format", default="txt",
                    choices=["txt", "ts", "srt", "vtt", "json"],
                    help="txt=teks saja, ts=teks + timestamp, srt, vtt, json")
    ap.add_argument("-o", "--output", help="Simpan ke file (default: cetak ke layar)")
    ap.add_argument("-t", "--translate", metavar="LANG",
                    help="Terjemahkan caption ke bahasa ini (mis. id)")
    ap.add_argument("--list", action="store_true",
                    help="Tampilkan daftar caption yang tersedia saja")
    args = ap.parse_args()

    try:
        video_id = extract_video_id(args.url)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 1

    api = YouTubeTranscriptApi()

    try:
        transcript_list = api.list(video_id)

        if args.list:
            print(f"Caption tersedia untuk {video_id}:")
            for t in transcript_list:
                kind = "auto" if t.is_generated else "manual"
                tr = " (bisa diterjemahkan)" if t.is_translatable else ""
                print(f"  - {t.language_code:8} {t.language} [{kind}]{tr}")
            return 0

        try:
            transcript = transcript_list.find_transcript(args.lang)
        except Exception:
            # fallback: ambil caption pertama yang ada
            transcript = next(iter(transcript_list))
            print(f"[info] Bahasa {args.lang} tidak ada, pakai "
                  f"'{transcript.language_code}'", file=sys.stderr)

        if args.translate:
            transcript = transcript.translate(args.translate)

        fetched = transcript.fetch()
    except Exception as e:
        print(f"Gagal mengambil caption: {type(e).__name__}: {e}", file=sys.stderr)
        return 1

    if args.format == "txt":
        out = TextFormatter().format_transcript(fetched)
    elif args.format == "ts":
        out = "\n".join(f"[{fmt_ts(s.start)}] {s.text.replace(chr(10), ' ')}" for s in fetched)
    elif args.format == "srt":
        out = SRTFormatter().format_transcript(fetched)
    elif args.format == "vtt":
        out = WebVTTFormatter().format_transcript(fetched)
    else:
        out = JSONFormatter().format_transcript(fetched, ensure_ascii=False, indent=2)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(out)
        print(f"Tersimpan: {args.output} ({len(fetched)} baris, "
              f"bahasa: {fetched.language_code})", file=sys.stderr)
    else:
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
