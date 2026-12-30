import cv2
import numpy as np

src = cv2.imread(r"D:\NNclient\data\menu_background.png", cv2.IMREAD_COLOR)
h, w = src.shape[:2]

patch = src[8:150, 760:1180]
sky = cv2.resize(patch, (w, h), interpolation=cv2.INTER_CUBIC)
sky = cv2.GaussianBlur(sky, (0, 0), 8)
for y in range(h):
    t = y / (h - 1)
    sky[y] = np.clip(sky[y].astype(np.float32) * (1.0 - 0.08 * t), 0, 255).astype(np.uint8)

# Soft cloud accents in the empty center.
rng = np.random.default_rng(7)
clouds = np.zeros((h, w), dtype=np.float32)
for cx, cy, rx, ry, alpha in (
    (860, 430, 180, 70, 0.18),
    (1100, 520, 220, 80, 0.16),
    (980, 700, 200, 75, 0.14),
    (760, 640, 150, 60, 0.12),
):
    overlay = np.zeros((h, w), dtype=np.float32)
    cv2.ellipse(overlay, (cx, cy), (rx, ry), 0, 0, 360, 1.0, -1)
    overlay = cv2.GaussianBlur(overlay, (0, 0), 25)
    clouds = np.maximum(clouds, overlay * alpha)
cloud_color = np.array([255, 210, 230], dtype=np.float32)  # BGR light pink
sky_f = sky.astype(np.float32)
sky_f = sky_f * (1.0 - clouds[:, :, None]) + cloud_color * clouds[:, :, None]
sky = np.clip(sky_f, 0, 255).astype(np.uint8)

mask = np.zeros((h, w), dtype=np.uint8)
cv2.rectangle(mask, (0, 0), (800, 310), 255, -1)
cv2.rectangle(mask, (545, 210), (1390, 1065), 255, -1)
cv2.rectangle(mask, (1450, 250), (1919, 620), 255, -1)
cv2.rectangle(mask, (1520, 360), (1800, 610), 255, -1)

mask_f = cv2.GaussianBlur(mask, (121, 121), 0).astype(np.float32) / 255.0
# Keep the flag zone fully covered even after edge feathering.
mask_f[250:620, 1450:] = 1.0
mask_f[360:610, 1520:1800] = 1.0
mask3 = mask_f[:, :, None]
out = (src.astype(np.float32) * (1.0 - mask3) + sky.astype(np.float32) * mask3).astype(np.uint8)

cv2.imwrite(r"D:\NNclient\data\play_background.png", out)
print("saved", out.shape)
