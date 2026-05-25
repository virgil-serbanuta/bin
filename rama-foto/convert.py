#!/usr/bin/env python3
"""
Convert an image to a 24-bit BMP using only the 7 colors recognised by
PhotoPainter's on-device BMP reader (lib/GUI/GUI_BMPfile.c).

Output is 800x480 landscape by default, or 480x800 portrait with --portrait.
Floyd-Steinberg dithering is applied unless --no-dither is given.

Requires: Pillow (`pip install Pillow`).

Examples:
    python3 tools/convert.py photo.jpg out.bmp           # single file
    python3 tools/convert.py photo.jpg out_dir           # single file into a directory
    python3 tools/convert.py in_dir out_dir              # every image in in_dir
    python3 tools/convert.py in_dir out_dir --mode fill  # cover and centre-crop
    python3 tools/convert.py in_dir out_dir --portrait   # 480x800 (rotated on-device)
    python3 tools/convert.py in_dir out_dir --no-dither  # nearest-colour, no FS
"""

import argparse
import os
import sys
from PIL import Image

# 7-color palette in RGB. Order matches the colour indices in GUI_BMPfile.c.
PALETTE_RGB = [
    (0,   0,   0),    # 0 Black
    (255, 255, 255),  # 1 White
    (0,   255, 0),    # 2 Green
    (0,   0,   255),  # 3 Blue
    (255, 0,   0),    # 4 Red
    (255, 255, 0),    # 5 Yellow
    (255, 128, 0),    # 6 Orange
]

DISPLAY_W = 800
DISPLAY_H = 480

try:
    DITHER_FS = Image.Dither.FLOYDSTEINBERG
    DITHER_NONE = Image.Dither.NONE
    RESAMPLE_LANCZOS = Image.Resampling.LANCZOS
except AttributeError:
    DITHER_FS = Image.FLOYDSTEINBERG
    DITHER_NONE = Image.NONE
    RESAMPLE_LANCZOS = Image.LANCZOS


def make_palette_image():
    flat = []
    for rgb in PALETTE_RGB:
        flat.extend(rgb)
    # Pillow palettes need 256 RGB triplets; pad the rest with the last colour.
    flat.extend(list(PALETTE_RGB[-1]) * (256 - len(PALETTE_RGB)))
    p = Image.new("P", (1, 1))
    p.putpalette(flat)
    return p


def fit(img, target_w, target_h, mode):
    if mode == "fit":
        canvas = Image.new("RGB", (target_w, target_h), (255, 255, 255))
        scaled = img.copy()
        scaled.thumbnail((target_w, target_h), RESAMPLE_LANCZOS)
        x = (target_w - scaled.width) // 2
        y = (target_h - scaled.height) // 2
        canvas.paste(scaled, (x, y))
        return canvas
    if mode == "fill":
        src_aspect = img.width / img.height
        dst_aspect = target_w / target_h
        if src_aspect > dst_aspect:
            new_h = target_h
            new_w = int(round(target_h * src_aspect))
        else:
            new_w = target_w
            new_h = int(round(target_w / src_aspect))
        scaled = img.resize((new_w, new_h), RESAMPLE_LANCZOS)
        x = (new_w - target_w) // 2
        y = (new_h - target_h) // 2
        return scaled.crop((x, y, x + target_w, y + target_h))
    if mode == "stretch":
        return img.resize((target_w, target_h), RESAMPLE_LANCZOS)
    raise ValueError(f"unknown mode: {mode}")


def convert_one(in_path, out_path, target_w, target_h, mode, dither, palette_img):
    img = Image.open(in_path).convert("RGB")
    img = fit(img, target_w, target_h, mode)
    quantised = img.quantize(palette=palette_img, dither=dither).convert("RGB")
    quantised.save(out_path, format="BMP")
    print(f"Wrote {out_path} ({target_w}x{target_h}, 24-bit BMP)")


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Convert image(s) to 7-colour BMP for PhotoPainter."
    )
    ap.add_argument("input", help="Source image or directory of images.")
    ap.add_argument("output",
                    help="Output BMP path or directory. A directory is required "
                         "when input is a directory.")
    ap.add_argument("--portrait", action="store_true",
                    help="Produce 480x800 portrait instead of 800x480 landscape.")
    ap.add_argument("--mode", choices=["fit", "fill", "stretch"], default="fit",
                    help="How to fit the source to the canvas (default: fit).")
    ap.add_argument("--no-dither", action="store_true",
                    help="Disable Floyd-Steinberg dithering.")
    args = ap.parse_args(argv)

    if args.portrait:
        target_w, target_h = DISPLAY_H, DISPLAY_W
    else:
        target_w, target_h = DISPLAY_W, DISPLAY_H

    palette_img = make_palette_image()
    dither = DITHER_NONE if args.no_dither else DITHER_FS

    if os.path.isdir(args.input):
        os.makedirs(args.output, exist_ok=True)
        entries = sorted(os.listdir(args.input))
        for name in entries:
            in_path = os.path.join(args.input, name)
            if not os.path.isfile(in_path):
                continue
            base, _ = os.path.splitext(name)
            out_path = os.path.join(args.output, base + ".bmp")
            try:
                convert_one(in_path, out_path, target_w, target_h,
                            args.mode, dither, palette_img)
            except (OSError, ValueError) as e:
                print(f"Skipping {in_path}: {e}", file=sys.stderr)
        return

    if os.path.isdir(args.output):
        base, _ = os.path.splitext(os.path.basename(args.input))
        out_path = os.path.join(args.output, base + ".bmp")
    else:
        out_path = args.output
    convert_one(args.input, out_path, target_w, target_h,
                args.mode, dither, palette_img)


if __name__ == "__main__":
    main()
