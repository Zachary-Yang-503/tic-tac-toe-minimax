"""Render two compact, per-position comparisons for the README."""

from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

INK, SUBTLE, GRID = "#152339", "#50617a", "#dce4ed"
BLUE, GREEN = "#6379ad", "#007a68"


@lru_cache(maxsize=None)
def font(size, bold):
    families = (("segoeui.ttf", "segoeuib.ttf"),
                ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf"),
                ("Arial.ttf", "Arial Bold.ttf"))
    for pair in families:
        try:
            return ImageFont.truetype(pair[bold], size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def plot_results(rows, folder):
    folder.mkdir(exist_ok=True)
    for metric in ("nodes", "runtime"):
        _chart(rows, metric).save(folder / f"{metric}_comparison.png")


def _chart(rows, metric):
    timing = metric == "runtime"
    img = Image.new("RGB", (1800, 350 + 116 * len(rows)), "white")
    draw = ImageDraw.Draw(img)

    def text(x, y, message, size=32, color=INK, bold=False, align="l"):
        draw.text((x, y), message, fill=color, font=font(size, bold), anchor=align+"m")

    title = "Median search time" if timing else "Search nodes visited"
    detail = (f"Milliseconds per move, median of {rows[0]['repeats']} runs"
              if timing else "Recursive calls, including the starting position")
    text(66, 70, title, 54, bold=True)
    text(66, 140, detail, 33, SUBTLE)
    text(66, 233, "Empty cells", 30, SUBTLE, True)
    text(450, 233, "Minimax", 30, BLUE, True, "r")
    text(743, 233, "Alpha-beta", 30, GREEN, True, "r")
    text(830, 233, "Relative work per position", 30, SUBTLE, True)
    text(1730, 233, "Speedup" if timing else "Reduction", 30, SUBTLE, True, "r")

    for index, row in enumerate(rows):
        y = 318 + 116 * index
        draw.line((66, y-56, 1730, y-56), fill=GRID, width=2)
        text(146, y, str(row["empty_cells"]), 36, INK, True, "m")
        field = "median_ms" if timing else "nodes"
        base, new = row["minimax_" + field], row["alpha_beta_" + field]
        fmt = ",.3f" if timing else ",d"
        text(450, y, format(base, fmt), 36, BLUE, align="r")
        text(743, y, format(new, fmt), 36, GREEN, True, "r")
        # Each pair has a separate scale so the small endgames stay legible.
        for value, dy, color in ((base, -16, BLUE), (new, 16, GREEN)):
            width = round(595 * value / max(base, new))
            draw.rectangle((830, y+dy-9, 830+width, y+dy+9), fill=color)
        change = (f"{row['speedup']:.2f}x" if timing
                  else f"{row['node_reduction_pct']:.2f}%")
        text(1730, y, change, 38, INK, True, "r")
    text(66, img.height-57, "Bars share a scale within each row only. Shorter is better.",
         30, SUBTLE)
    return img
