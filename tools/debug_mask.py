import cv2
import numpy as np
from make_menu_char_anims import CHARS, extract_sprite, trim_green_crate

menu = cv2.imread(r"D:\NNclient\data\menu_background.png")
clean = cv2.imread(r"D:\NNclient\data\menu_background_clean.png")
overlay = menu.copy()
full = np.zeros(menu.shape[:2], np.uint8)
print("diff mean", float(np.mean(np.abs(menu.astype(np.int16) - clean.astype(np.int16)))))
for char in CHARS:
    rgba, placed, mask = extract_sprite(menu, char["box"], char["method"])
    if char["name"] == "green":
        rgba = trim_green_crate(rgba)
        mask = rgba[:, :, 3]
    x0, y0, x1, y1 = placed
    print(char["name"], "mask", mask.shape, "max", int(mask.max()), "gt20", int((mask > 20).sum()), "placed", placed, "crop", (y1 - y0, x1 - x0))
    full[y0:y1, x0:x1] = np.maximum(full[y0:y1, x0:x1], (mask > 20).astype(np.uint8) * 255)
    overlay[y0:y1, x0:x1][mask > 20] = (0, 0, 255)
print("full", int((full > 0).sum()))
cv2.imwrite(r"D:\NNclient\tools\chars\mask_overlay.png", overlay)
cv2.imwrite(r"D:\NNclient\tools\chars\mask_full.png", full)

# tiny inpaint sanity
img = menu[280:430, 40:190].copy()
m = np.zeros(img.shape[:2], np.uint8)
m[20:120, 20:120] = 255
out = cv2.inpaint(img, m, 12, cv2.INPAINT_TELEA)
print("inpaint local diff", float(np.mean(np.abs(img.astype(np.int16) - out.astype(np.int16)))))
cv2.imwrite(r"D:\NNclient\tools\chars\inpaint_sanity.png", out)
