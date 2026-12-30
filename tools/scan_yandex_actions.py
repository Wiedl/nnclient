from pathlib import Path

data = Path(r"C:\Users\wiedl\AppData\Local\Programs\YandexMusic\resources\app.asar").read_bytes()
needles = [
    b"handleMediaActionEvents",
    b"PLAYER_ACTION",
    b"E.NEXT",
    b"E.PREV",
    b"E.LIKE",
    b"\"like\"",
    b"setActionHandler",
    b"MediaMetadata",
]
for needle in needles:
    pos = data.find(needle)
    print(f"=== {needle!r} first={pos} ===")
    if pos < 0:
        continue
    start = max(0, pos - 40)
    end = min(len(data), pos + 900)
    chunk = data[start:end]
    text = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
    print(text)
    print()
