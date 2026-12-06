#!/usr/bin/env python3
"""
Terjemahkan file teks dari Inggris ke Indonesia memakai Claude Code (`claude -p`).

Format yang dijaga strukturnya: .txt, .md, .srt, .vtt, dan file caption
dengan timestamp "[mm:ss] teks" (hasil yt_caption.py -f ts).
Nomor, timestamp, dan baris kosong tidak dikirim ke Claude; hanya teksnya
yang diterjemahkan, lalu disusun lagi baris per baris.

Contoh:
  python3 translate_file.py caption_en.txt
  python3 translate_file.py subtitle.srt -o subtitle_id.srt
  python3 translate_file.py artikel.md --model opus --chunk 60 --workers 4

Butuh: Claude Code CLI (`claude`) sudah login.
"""
import argparse
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SYSTEM_PROMPT = (
    "You are a professional English-to-Indonesian translator. "
    "Translate into natural, fluent Bahasa Indonesia (not word-for-word). "
    "Keep proper nouns, brand names, code, URLs, and technical terms that are "
    "commonly left in English. Keep markdown symbols, music notes, and "
    "bracketed tags like [Music] translated sensibly (e.g. [Musik]). "
    "Output ONLY the translated lines, nothing else."
)

USER_PROMPT = """Translate each numbered line below from English to Indonesian.

Rules:
- Return EXACTLY {n} lines, in the same order, each formatted as `<number>|<translation>`.
- Never merge or split lines, even if a sentence continues onto the next line
  (this is often subtitle text broken across lines). Translate so the text still
  reads naturally when the lines are joined.
- Do not add explanations, headers, or code fences.

{body}"""

# Bagian awal baris yang disalin apa adanya (tidak diterjemahkan)
KEEP_WHOLE = [
    re.compile(r"^\s*$"),                                   # baris kosong
    re.compile(r"^\d+\s*$"),                                # nomor SRT
    re.compile(r"^[\d:.,]+\s*-->\s*[\d:.,]+.*$"),           # timestamp SRT/VTT
    re.compile(r"^(WEBVTT|Kind:|Language:|NOTE)\b.*$"),      # header VTT
    re.compile(r"^\s*```.*$"),                              # pagar code block
]
PREFIX_RE = re.compile(
    r"^(\s*(?:\[\d{1,2}:\d{2}(?::\d{2})?\]\s*"   # [mm:ss] atau [hh:mm:ss]
    r"|#{1,6}\s+|[-*+]\s+|\d+\.\s+|>\s*)?)(.*)$"  # heading / list / quote markdown
)


def split_line(line: str):
    """Kembalikan (prefix, teks). teks=None berarti baris disalin utuh."""
    for pat in KEEP_WHOLE:
        if pat.match(line):
            return line, None
    m = PREFIX_RE.match(line)
    prefix, text = m.group(1) or "", m.group(2)
    if not text.strip() or not re.search(r"[A-Za-z]", text):
        return line, None
    return prefix, text


def call_claude(prompt: str, model: str, timeout: int) -> str:
    cmd = [
        "claude", "-p",
        "--model", model,
        "--system-prompt", SYSTEM_PROMPT,
        "--tools", "",
        "--no-session-persistence",
        "--output-format", "text",
    ]
    res = subprocess.run(cmd, input=prompt, capture_output=True,
                         text=True, timeout=timeout)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or res.stdout.strip())
    return res.stdout


def translate_chunk(items, model, timeout, retries=2):
    """items: list of (idx, text). Return dict idx -> terjemahan."""
    pending = dict(items)
    result = {}
    for attempt in range(retries + 1):
        if not pending:
            break
        ids = list(pending)
        body = "\n".join(f"{i}|{pending[i]}" for i in ids)
        try:
            out = call_claude(USER_PROMPT.format(n=len(ids), body=body),
                              model, timeout)
        except Exception as e:
            print(f"  [!] percobaan {attempt + 1} gagal: {e}", file=sys.stderr)
            continue
        for row in out.splitlines():
            m = re.match(r"^\s*(\d+)\s*\|(.*)$", row)
            if m and int(m.group(1)) in pending:
                i = int(m.group(1))
                result[i] = m.group(2).strip()
                pending.pop(i)
        if pending:
            print(f"  [!] {len(pending)} baris belum diterjemahkan, "
                  f"coba lagi...", file=sys.stderr)
    for i, text in pending.items():          # fallback: biarkan teks asli
        print(f"  [!] baris {i + 1} gagal, dibiarkan dalam bahasa Inggris",
              file=sys.stderr)
        result[i] = text
    return result


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Terjemahkan file Inggris -> Indonesia pakai Claude Code")
    ap.add_argument("input", help="File yang mau diterjemahkan")
    ap.add_argument("-o", "--output",
                    help="File hasil (default: <nama>_id<ekstensi>)")
    ap.add_argument("-m", "--model", default="sonnet",
                    help="Model Claude: sonnet / opus / haiku (default: sonnet)")
    ap.add_argument("-c", "--chunk", type=int, default=80,
                    help="Jumlah baris per permintaan (default: 80)")
    ap.add_argument("-w", "--workers", type=int, default=3,
                    help="Permintaan paralel (default: 3)")
    ap.add_argument("--timeout", type=int, default=300,
                    help="Batas waktu per permintaan, detik (default: 300)")
    args = ap.parse_args()

    if not shutil.which("claude"):
        print("Perintah `claude` tidak ditemukan. Install Claude Code dulu.",
              file=sys.stderr)
        return 1

    src = Path(args.input)
    if not src.is_file():
        print(f"File tidak ditemukan: {src}", file=sys.stderr)
        return 1
    dst = Path(args.output) if args.output else src.with_name(
        f"{src.stem}_id{src.suffix}")

    lines = src.read_text(encoding="utf-8").splitlines()
    parts = [split_line(l) for l in lines]
    todo = [(i, t) for i, (_, t) in enumerate(parts) if t is not None]
    if not todo:
        print("Tidak ada teks yang perlu diterjemahkan.", file=sys.stderr)
        return 1

    chunks = [todo[i:i + args.chunk] for i in range(0, len(todo), args.chunk)]
    print(f"Menerjemahkan {len(todo)} baris dalam {len(chunks)} bagian "
          f"(model: {args.model})...", file=sys.stderr)

    translated = {}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(translate_chunk, c, args.model, args.timeout)
                   for c in chunks]
        for n, f in enumerate(futures, 1):
            translated.update(f.result())
            print(f"  bagian {n}/{len(chunks)} selesai", file=sys.stderr)

    out_lines = [
        prefix if text is None else prefix + translated[i]
        for i, (prefix, text) in enumerate(parts)
    ]
    dst.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    print(f"Tersimpan: {dst}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
