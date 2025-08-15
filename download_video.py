from pathlib import Path

import yt_dlp

links_file = Path("links.txt")
save_dir = Path("videos")
save_dir.mkdir(parents=True, exist_ok=True)

if not links_file.exists():
    raise FileNotFoundError(f"{links_file} not found.")

links = [
    line.strip()
    for line in links_file.read_text(encoding="utf-8").splitlines()
    if line.strip()
]

if not links:
    raise ValueError("No valid links found in the file.")

ydl_opts = {
    "format": "best",
    "outtmpl": str(save_dir / "%(title)s.%(ext)s"),
    "noplaylist": True,
    "ignoreerrors": True,
    "continuedl": True,
    "quiet": False,
}

with yt_dlp.YoutubeDL(ydl_opts) as ydl:
    ydl.download(links)

print(f"Finished downloading {len(links)} video(s) into '{save_dir}'.")
