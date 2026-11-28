"""Previews for humans and agents: contact sheet, full-reel GIFs and 4-up cheer loops with live watch rims."""

import math
from functools import cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

from . import rim
from .canvas import DESIGN, RGB
from .config import load
from .pets import discover
from .render import FPS, Rendered
from .tones import Colorway, Tones, skin_hex

CELL = 228
SS = 4
GOAL_DEMO = 2746
SAMPLE_ICONS_7 = {
    "left_top": "...#...|#..#..#|..###..|.#####.|#######|.......|#######",
    "left_low": ".##.##.|#######|##.#.##|#.#.#.#|.#####.|..###..|...#...",
    "bottom_left": ".#...#.|#######|#.....#|#.#.#.#|#.....#|#.#.#.#|#######",
    "right_top": "..###..|.#####.|.#...#.|.#####.|.#####.|.#####.|.#####.",
    "right_low": ".##....|.###...|..##...|.......|...##..|...###.|....##.",
    "bottom_right": "..###..|.#...#.|.#...#.|.#...#.|#######|.......|...#...",
}


@cache
def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(rim.FONTS / f"{name}.ttf"), size)


def _tint_rgba(im: Image.Image, rgb: RGB) -> Image.Image:
    return ImageChops.multiply(im.convert("RGBA"), Image.new("RGBA", im.size, (*rgb, 255)))


@cache
def _slot_px_icon(slot_name: str) -> Image.Image:
    rows = SAMPLE_ICONS_7[slot_name].split("|")
    im = Image.new("RGBA", (7, 7), (0, 0, 0, 0))
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == "#":
                im.putpixel((i, j), (255, 255, 255, 255))
    return im.resize((14, 14), Image.Resampling.NEAREST)


def _paste_outlined(dst: Image.Image, src: Image.Image, x: int, y: int) -> None:
    sil = Image.new("RGBA", src.size, (0, 0, 0, 0))
    sil.putalpha(src.getchannel("A"))
    for dx, dy in rim.OUTLINE:
        dst.alpha_composite(sil, (x + dx, y + dy))
    dst.alpha_composite(src, (x, y))


def _scenario(clip_name: str, milestones: tuple[float, ...]) -> tuple[float, float, str, str]:
    """(progress_frac, expected_pace, clock_str, hr_str) matching each clip's real watch context."""
    if clip_name == "asleep":
        return 0.82, 0.95, "23:30", "58"
    if clip_name == "ambient":
        return 0.0, 0.0, "10:08", "72"
    if clip_name == "exercise":
        return 0.84, 0.72, "17:40", "138"
    if clip_name == "react":
        return 0.76, 0.58, "14:20", "76"
    if clip_name.startswith("idle"):
        idx = min(4, int(clip_name[4:]))
        return (0.20, 0.40, 0.58, 0.78, 0.94)[idx], 0.58, "14:20", "72"
    if clip_name.startswith("cheer"):
        tier = max(1, int(clip_name[5:]))
        frac = milestones[min(tier - 1, len(milestones) - 1)]
        return frac, 0.80, "19:15", "84"
    return 0.65, 0.58, "14:20", "72"


def _util_samples(hr: str) -> dict[str, str]:
    return {
        "left_top": "20:14",
        "left_low": hr,
        "bottom_left": "Fri 28",
        "right_top": "84%",
        "right_low": "6.4k",
        "bottom_right": "2",
    }


def _draw_arc(d: ImageDraw.ImageDraw, a0: float, a1: float, r: float, thick: float, rgb: RGB) -> None:
    if a1 - a0 <= 0.4:
        return
    c, rr, hw = DESIGN * SS / 2, r * SS, thick * SS / 2
    box = (c - rr - hw, c - rr - hw, c + rr + hw, c + rr + hw)
    d.arc(box, a0 - 90, a1 - 90, fill=(*rgb, 255), width=round(thick * SS))
    for ang in (a0, a1):
        rad = math.radians(ang)
        px, py = c + rr * math.sin(rad), c - rr * math.cos(rad)
        d.ellipse((px - hw, py - hw, px + hw, py + hw), fill=(*rgb, 255))


def _curve_segs(
    im: Image.Image, a: float, segs: list[tuple[str, ImageFont.FreeTypeFont, RGB]], r: float, bottom: bool = False
) -> float:
    sign = -1 if bottom else 1
    c = DESIGN * SS / 2
    for s, f, col in segs:
        for ch in s:
            adv = f.getlength(ch)
            step = sign * math.degrees(adv / SS / r)
            mid = a + step / 2
            bx = f.getbbox(ch)
            if bx[2] > bx[0] and bx[3] > bx[1]:
                pad = 8
                tw, th = bx[2] - bx[0] + pad * 2, bx[3] - bx[1] + pad * 2
                tile = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
                ImageDraw.Draw(tile).text((pad - bx[0], pad - bx[1]), ch, font=f, fill=(*col, 255))
                rot = tile.rotate(-(mid + (180 if bottom else 0)), Image.Resampling.BICUBIC, expand=True)
                rad = math.radians(mid)
                rr = (r + (rim.TEXT_DR if bottom else 0)) * SS
                px, py = c + rr * math.sin(rad), c - rr * math.cos(rad)
                im.alpha_composite(rot, (round(px - rot.width / 2), round(py - rot.height / 2)))
            a += step
    return a


def _span_deg(segs: list[tuple[str, ImageFont.FreeTypeFont, RGB]], r: float = rim.R) -> float:
    return sum(math.degrees(f.getlength(s) / SS / r) for s, f, _ in segs)


def _rim_vector(t: Tones, frac: float, pace: float, clock_s: str, hr_s: str, ambient: bool) -> Image.Image:
    im = Image.new("RGBA", (DESIGN * SS, DESIGN * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f_clock = _font("fredoka", rim.CLOCK * SS)
    d.text((DESIGN * SS / 2, 401 * SS), clock_s, font=f_clock, fill=(*t.ink, 255), anchor="mm")
    if ambient:
        return im.resize((DESIGN, DESIGN), Image.Resampling.BOX)

    cfg = load()
    f_num, f_goal, f_util = (
        _font("fredoka", rim.NUM * SS),
        _font("fredoka", rim.GOAL * SS),
        _font("fredoka", rim.UTIL * SS),
    )
    f_ico, f_chk = _font("icons", rim.NUM * SS), _font("icons", rim.GOAL * SS)
    val_s, goal_s = f"{round(GOAL_DEMO * frac):,}", f"{GOAL_DEMO:,}"
    done = frac >= 1.0

    for m, (a, b) in zip(cfg.metrics, rim.lanes(len(cfg.metrics), rim.NEED_ARC), strict=True):
        ico = rim.glyph(rim.icon_name(m))
        head = [(ico, f_ico, t.fill), (f" {val_s}", f_num, t.fill)]
        tail = (
            [(rim.glyph("check_circle"), f_chk, t.reward), (f" {goal_s}", f_goal, t.reward)]
            if done
            else [(goal_s, f_goal, t.muted)]
        )
        b0 = _curve_segs(im, a, head, rim.R) + rim.GAP
        b1 = b - _span_deg(tail) - rim.GAP
        _curve_segs(im, b1 + rim.GAP, tail, rim.R)

        def along(f: float, lo: float = b0, hi: float = b1) -> float:
            return lo + (hi - lo) * min(1.0, max(0.0, f))

        _draw_arc(d, b0, b1, rim.R, rim.BAR, t.track)
        if m.mode == "pace" and frac < pace:
            _draw_arc(d, along(frac), along(pace), rim.R, rim.BAR, t.owe)
        _draw_arc(d, b0, along(frac), rim.R, rim.BAR, t.fill)
        if frac > 1.02:
            _draw_arc(d, b0, along(frac - 1.0), rim.R, 6, t.reward)
        if m.mode == "pace" and pace < frac < 1.0:
            na = math.radians(along(pace))
            c = DESIGN * SS / 2
            r_in, r_out = (rim.R - rim.BAR / 2 - 1) * SS, (rim.R + rim.BAR / 2 + 1) * SS
            d.line(
                [
                    (c + r_in * math.sin(na), c - r_in * math.cos(na)),
                    (c + r_out * math.sin(na), c - r_out * math.cos(na)),
                ],
                fill=(0, 0, 0, 255),
                width=4 * SS,
            )

    samples = _util_samples(hr_s)
    for s in rim.SLOTS:
        bottom = 90 < s.angle < 270
        segs = [("• ", f_goal, t.icon), (samples[s.name], f_util, t.text)]
        start = s.angle - (-1 if bottom else 1) * _span_deg(segs) / 2
        _curve_segs(im, start, segs, rim.R, bottom=bottom)

    out = im.resize((DESIGN, DESIGN), Image.Resampling.BOX)
    if done:
        sp = _tint_rgba(rim.sparkle(), t.reward)
        sp_sm = sp.resize((14, 14), Image.Resampling.LANCZOS)
        for _m, (a, b) in zip(cfg.metrics, rim.lanes(len(cfg.metrics), rim.NEED_ARC), strict=True):
            for i, f in enumerate((0.14, 0.38, 0.62, 0.86)):
                cur = sp_sm if i % 2 else sp
                x, y = rim.at(a + (b - a) * f, rim.R + (13 if i % 2 else -15))
                out.alpha_composite(cur, (round(x - cur.width / 2), round(y - cur.height / 2)))
    return out


def _px_text_tile(s: str, size: int, rgb: RGB) -> Image.Image:
    f = _font("pixel", size)
    bx = f.getbbox(s)
    w, h = max(1, bx[2] - bx[0]), max(1, bx[3] - bx[1])
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((-bx[0], -bx[1]), s, font=f, fill=(*rgb, 255))
    return im


def _rim_pixel(t: Tones, frac: float, pace: float, clock_s: str, hr_s: str, ambient: bool) -> Image.Image:
    out = Image.new("RGBA", (DESIGN, DESIGN), (0, 0, 0, 0))
    clk = _px_text_tile(clock_s, rim.PX_CLOCK, t.ink)
    out.alpha_composite(clk, (round(DESIGN / 2 - clk.width / 2), 384))
    if ambient:
        return out

    cfg = load()
    val_s, goal_s = f"{round(GOAL_DEMO * frac):,}", f"{GOAL_DEMO:,}"
    done = frac >= 1.0
    px_sp = _tint_rgba(rim.pixel_sparkle(), t.reward)

    for m, (a, b) in zip(cfg.metrics, rim.lanes(len(cfg.metrics), rim.PIXEL_NEED_ARC), strict=True):
        count = rim.cell_count(a, b)
        bar = rim.pixel_bar(f"px_{m.name}", a, b, count)
        out.alpha_composite(_tint_rgba(bar.track.image, t.track), bar.track.box[:2])
        if m.mode == "pace":
            for k, cell in enumerate(bar.cells):
                if pace * count >= k + 0.5:
                    out.alpha_composite(_tint_rgba(cell.image, t.owe), cell.box[:2])
        for k, cell in enumerate(bar.cells):
            if frac * count >= k + 0.5:
                out.alpha_composite(_tint_rgba(cell.image, t.fill), cell.box[:2])
        for k, core in enumerate(bar.cores):
            if (frac - 1.0) * count >= k + 0.5:
                out.alpha_composite(_tint_rgba(core.image, t.reward), core.box[:2])
        if m.mode == "pace" and pace < frac < 1.0:
            at_pace = int(min(0.999, max(0.0, pace)) * count)
            if frac * count >= at_pace + 0.5:
                cell = bar.cells[at_pace]
                out.alpha_composite(_tint_rgba(cell.image, t.owe), cell.box[:2])
        if done:
            for i, f in enumerate((0.12, 0.37, 0.63, 0.88)):
                x, y = rim.at(a + (b - a) * f, rim.R + (-16 if i % 2 == 0 else 14))
                gx = math.floor(x / rim.GRID) * rim.GRID - 4
                gy = math.floor(y / rim.GRID) * rim.GRID - 4
                out.alpha_composite(px_sp, (gx, gy))

        ya = round(rim.at(a - 11, 186)[1] / 2) * 2
        yb = round(rim.at(b + 11, 186)[1] / 2) * 2
        xa = round((rim.C - math.sqrt((rim.R + 4) ** 2 - (ya - rim.C) ** 2) + 8) / 2) * 2
        xb = rim.W - round((rim.C - math.sqrt((rim.R + 4) ** 2 - (yb - rim.C) ** 2) + 8) / 2) * 2

        ico = _tint_rgba(rim.pixel_icon(rim.icon_name(m)), t.fill)
        _paste_outlined(out, ico, xa, ya - 7)
        vt = _px_text_tile(val_s, rim.PX, t.fill)
        _paste_outlined(out, vt, xa + 20, ya - vt.height // 2)

        gt_col = t.reward if done else t.muted
        gt = _px_text_tile(goal_s, rim.PX, gt_col)
        _paste_outlined(out, gt, xb - gt.width, yb - gt.height // 2)
        if done:
            chk = _tint_rgba(rim.pixel_icon("check_circle"), t.reward)
            _paste_outlined(out, chk, xb - gt.width - 20, yb - 7)

    samples = _util_samples(hr_s)
    for s in rim.SLOTS:
        side, cx, cy = s.pixel
        val = samples[s.name][: s.chars]
        ico = _tint_rgba(_slot_px_icon(s.name), t.icon)
        txt = _px_text_tile(val, rim.PX, t.text)
        strip = Image.new("RGBA", (14 + 6 + txt.width, 16), (0, 0, 0, 0))
        strip.alpha_composite(ico, (0, 1))
        strip.alpha_composite(txt, (20, (16 - txt.height) // 2))
        rot_deg = {"left": 90, "right": -90, "corner": 0}[side]
        if rot_deg:
            strip = strip.rotate(rot_deg, Image.Resampling.NEAREST, expand=True)
        _paste_outlined(out, strip, round(cx - strip.width / 2), round(cy - strip.height / 2))

    return out


@cache
def _rim_overlay(style: str, tint: Colorway, clip_name: str) -> Image.Image:
    cfg = load()
    frac, pace, clock_s, hr_s = _scenario(clip_name, cfg.milestones)
    tones = Tones.of(tint)
    is_amb = clip_name == "ambient"
    return (
        _rim_pixel(tones, frac, pace, clock_s, hr_s, is_amb)
        if style == "pixel"
        else _rim_vector(tones, frac, pace, clock_s, hr_s, is_amb)
    )


def face_image(r: Rendered, i: int, style: str, tint: Colorway) -> Image.Image:
    """Full 456x456 watch face on pure black (used for the APK's Wear OS picker preview)."""
    im = Image.new("RGBA", (DESIGN, DESIGN), (0, 0, 0, 255))
    im.alpha_composite(r.composite(i, skin_hex(tint)))
    im.alpha_composite(_rim_overlay(style, tint, r.clip.name))
    return im.convert("RGB")


def _round_watch(pet_rgba: Image.Image, style: str, tint: Colorway, clip_name: str) -> Image.Image:
    im = Image.new("RGBA", (DESIGN, DESIGN), (0, 0, 0, 255))
    im.alpha_composite(pet_rgba)
    im.alpha_composite(_rim_overlay(style, tint, clip_name))
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, DESIGN - 1, DESIGN - 1], fill=255)
    out = Image.new("RGBA", im.size, (24, 24, 30, 255))
    out.paste(im, mask=mask)
    return out


def _face(r: Rendered, i: int, style: str, tint: Colorway) -> Image.Image:
    return _round_watch(r.composite(i, skin_hex(tint)), style, tint, r.clip.name)


def _cheers_gif(clips: list[Rendered], style: str, tint: Colorway, out_path: Path) -> Path | None:
    cheers = sorted([r for r in clips if r.clip.state.kind == "celebrate"], key=lambda r: r.clip.state.tier)
    if not cheers:
        return None
    n_frames = len(cheers[0])
    pad, cell = 12, 228
    w_tot = pad + len(cheers) * (cell + pad)
    h_tot = 34 + cell + pad
    lbl_font = _font("fredoka", 16)
    resamp = Image.Resampling.NEAREST if style == "pixel" else Image.Resampling.LANCZOS
    cfg = load()
    frames = []
    for k in range(n_frames):
        canvas = Image.new("RGBA", (w_tot, h_tot), (24, 24, 30, 255))
        d = ImageDraw.Draw(canvas)
        for idx, r in enumerate(cheers):
            x = pad + idx * (cell + pad)
            pct = round(cfg.milestones[min(idx, len(cfg.milestones) - 1)] * 100)
            d.text((x + cell // 2, 17), f"{r.clip.name} ({pct}%)", font=lbl_font, fill="white", anchor="mm")
            wf = _face(r, k % len(r), style, tint).resize((cell, cell), resamp)
            canvas.alpha_composite(wf, (x, 34))
        frames.append(canvas.convert("RGB"))
    frames[0].save(out_path, save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0)
    return out_path


def _palettes_sheet(renders, pets, out_path: Path) -> Path:
    """Grid of every rendered pet across all of its colorways so palettes can be reviewed at a glance."""
    pet_names = list(dict.fromkeys(pet for pet, _ in renders))
    max_cols = max(len(pets[p].PALETTE) for p in pet_names)
    cell, top_lbl = 188, 22
    sheet = Image.new("RGBA", (128 + max_cols * cell, 16 + len(pet_names) * (cell + top_lbl)), (24, 24, 30, 255))
    d = ImageDraw.Draw(sheet)
    font, sub_font = _font("fredoka", 18), _font("fredoka", 12)
    for row_i, pet in enumerate(pet_names):
        style = "vector" if (pet, "vector") in renders else next(s for p, s in renders if p == pet)
        clips, _ = renders[pet, style]
        r = next((c for c in clips if c.clip.name == "idle3"), clips[0])
        resamp = Image.Resampling.NEAREST if style == "pixel" else Image.Resampling.LANCZOS
        y = 12 + row_i * (cell + top_lbl)
        d.text((14, y + top_lbl + cell // 2), pet, font=font, fill="white", anchor="lm")
        for col_i, cw in enumerate(pets[pet].PALETTE):
            x = 128 + col_i * cell
            lbl = cw if isinstance(cw, str) else f"{cw[0]} · {cw[1]}"
            d.text((x + cell // 2, y + 11), lbl, font=sub_font, fill=(195, 200, 214, 255), anchor="mm")
            wf = _face(r, len(r) // 3, style, cw).resize((cell - 8, cell - 8), resamp)
            sheet.alpha_composite(wf, (x + 4, y + top_lbl + 2))
    sheet.save(out_path)
    return out_path


def write(renders, out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    pets = discover()
    rows = list(renders)
    names = [r.clip.name for r in renders[rows[0]][0]] + ["ambient"]
    font = _font("fredoka", 18)
    sheet = Image.new("RGBA", (160 + len(names) * CELL, 34 + len(rows) * CELL), (24, 24, 30, 255))
    d = ImageDraw.Draw(sheet)
    for j, n in enumerate(names):
        d.text((160 + j * CELL + CELL / 2, 17), n, font=font, fill="white", anchor="mm")
    written = []
    for i, (pet, style) in enumerate(rows):
        clips, (amb, amb_box) = renders[pet, style]
        tint = pets[pet].PALETTE[i % len(pets[pet].PALETTE)]
        tint_lbl = tint if isinstance(tint, str) else f"{tint[0]} + {tint[1]}"
        resamp = Image.Resampling.NEAREST if style == "pixel" else Image.Resampling.LANCZOS
        y = 34 + i * CELL
        d.text((12, y + CELL / 2), f"{pet}\n{style}\n{tint_lbl}", font=font, fill="white", anchor="lm")
        for j, r in enumerate(clips):
            cell_im = _face(r, len(r) // 3, style, tint).resize((CELL - 8, CELL - 8), resamp)
            sheet.alpha_composite(cell_im, (160 + j * CELL + 4, y + 4))
        a = Image.new("RGBA", (DESIGN, DESIGN), (0, 0, 0, 0))
        a.alpha_composite(amb, amb_box[:2])
        amb_im = _round_watch(a, style, tint, "ambient").resize((CELL - 8, CELL - 8), resamp)
        sheet.alpha_composite(amb_im, (160 + len(clips) * CELL + 4, y + 4))

        frames = [_face(r, k, style, tint).convert("RGB") for r in clips for k in range(len(r))]
        gif = out / f"{pet}_{style}.gif"
        frames[0].save(gif, save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0)
        written.append(gif)
        if cheers_path := _cheers_gif(clips, style, tint, out / f"{pet}_cheers_{style}.gif"):
            written.append(cheers_path)
    sheet.save(out / "sheet.png")
    pals = _palettes_sheet(renders, pets, out / "palettes.png")
    return [out / "sheet.png", pals, *written]
