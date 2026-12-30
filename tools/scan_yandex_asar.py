from pathlib import Path

data = Path(r"C:\Users\wiedl\AppData\Local\Programs\YandexMusic\resources\app.asar").read_bytes()
needles = [
    b"mediaSession",
    b"MediaSession",
    b"SystemMediaTransportControls",
    b"smtc",
    b"SMTC",
    b"nowPlaying",
    b"desktop:player",
    b"player:state",
    b"setPositionState",
    b"media-keys",
    b"MediaKeys",
    b"globalShortcut",
    b"thumbar",
    b"navigator.mediaSession",
]
for needle in needles:
    idx = 0
    hits = 0
    print(f"=== {needle.decode()} ===")
    while hits < 8:
        pos = data.find(needle, idx)
        if pos < 0:
            break
        start = max(0, pos - 80)
        end = min(len(data), pos + 120)
        chunk = data[start:end]
        text = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        print(f"{pos}: {text}")
        hits += 1
        idx = pos + len(needle)
    if hits == 0:
        print("none")
