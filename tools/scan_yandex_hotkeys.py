from pathlib import Path

data = Path(r"C:\Users\wiedl\AppData\Local\Programs\YandexMusic\resources\app.asar").read_bytes()
needles = [
    b"MOVE_FORWARD",
    b"likeTrack",
    b"toggleLike",
    b"hotkey",
    b"Hotkey",
    b"keydown",
    b"KeyK",
    b"\"k\"",
    b"MediaPlayPause",
    b"globalShortcut",
    b"accelerator",
]
for needle in needles:
    idx = 0
    hits = 0
    print(f"=== {needle!r} ===")
    while hits < 5:
        pos = data.find(needle, idx)
        if pos < 0:
            break
        start = max(0, pos - 60)
        end = min(len(data), pos + 180)
        chunk = data[start:end]
        text = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        print(f"{pos}: {text}")
        hits += 1
        idx = pos + len(needle)
    if hits == 0:
        print("none")
