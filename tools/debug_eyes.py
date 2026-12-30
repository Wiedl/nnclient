import cv2
import numpy as np
from pathlib import Path

OUT = Path(r"D:\NNclient\tools\chars")

for name in ["pink_bow", "blue", "purple", "yellow", "black", "white", "pink_right", "green", "gray"]:
    img = cv2.imread(str(OUT / f"{name}.png"), cv2.IMREAD_UNCHANGED)
    bgr = img[:, :, :3]
    alpha = img[:, :, 3]
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    b, g, r = cv2.split(bgr)
    interior = cv2.erode((alpha > 180).astype(np.uint8) * 255, np.ones((7, 7), np.uint8), 1)
    dark = ((gray < 95) & (interior > 0)).astype(np.uint8) * 255
    opened = cv2.morphologyEx(dark, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    magenta = ((r > 130) & (g < 120) & (b > 70) & (interior > 0)).astype(np.uint8) * 255
    vis = cv2.cvtColor(bgr, cv2.COLOR_BGR2BGRA)
    vis[:, :, 3] = 255
    print("===", name, img.shape)
    for label, mask in [("open", opened), ("mag", magenta)]:
        num, labels, stats, cents = cv2.connectedComponentsWithStats(mask, 8)
        for i in range(1, num):
            area = stats[i, cv2.CC_STAT_AREA]
            x, y, w, h, _ = stats[i]
            if area < 8 or area > 400:
                continue
            if w > 28 or h > 28:
                continue
            print(f"  {label} area={area} box=({x},{y},{w},{h}) c=({cents[i][0]:.1f},{cents[i][1]:.1f})")
            cv2.circle(vis, (int(cents[i][0]), int(cents[i][1])), 4, (0, 255, 255, 255), 1)
    cv2.imwrite(str(OUT / f"{name}_eyes.png"), vis)
