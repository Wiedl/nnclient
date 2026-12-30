from pathlib import Path

data = Path(r"C:\Users\wiedl\AppData\Local\Programs\YandexMusic\resources\app.asar").read_bytes()
for needle in [b"KEY_F", b"KEY_N", b"KEY_P", b"KEY_K", b"like", b"player-bar"]:
    print("skip")

# dump keyboard shortcut handler around first KEY_F occurrence in app code
idx = 0
count = 0
while count < 12:
    pos = data.find(b"KEY_F", idx)
    if pos < 0:
        break
    start = max(0, pos - 120)
    end = min(len(data), pos + 220)
    chunk = data[start:end]
    text = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
    if "KEY_N" in text or "like" in text.lower() or "player" in text.lower() or "shortcut" in text.lower():
        print(f"{pos}: {text}\n")
        count += 1
    idx = pos + 5
print("done", count)
