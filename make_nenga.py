#!/usr/bin/env python3
"""年賀のごあいさつ(1月1日 朝に出す、会社としての正式な「あけましておめでとうございます」)。
出力: posts/day_YYYY0101_nenga.jpg + .txt  (動画は `python make_videos.py day_YYYY0101_nenga`)
slug が day_YYYYMMDD_ で始まる投稿は、その日(〜2日後)だけ、ほかより先に出る(post_ig.py day_ready)。
使い方: python make_nenga.py 2027
"""
import sys, math
from PIL import Image, ImageDraw, ImageFont
import make_posts as mp

RED = (200, 30, 45)
GOLD = (201, 160, 60)
MIN = str(mp.FONTS / "yumindb.ttf")   # 游明朝(正式なあいさつらしく)


def mincho(size):
    try:
        return ImageFont.truetype(MIN, size)
    except OSError:
        return mp.font(size)


def center(d, y, text, f, fill, gap=0):
    """字間 gap を空けて中央に書く"""
    w = sum(f.getlength(c) for c in text) + gap * (len(text) - 1)
    x = (mp.W - w) / 2
    for c in text:
        d.text((x, y), c, font=f, fill=fill)
        x += f.getlength(c) + gap


def make(year):
    reiwa = year - 2018
    slug = f"day_{year}0101_nenga"
    im, d = mp.base()
    W = mp.W
    # --- 絵: 屋根の向こうからのぼる初日の出 ---
    cx, cy, r = W // 2, 368, 122
    for i in range(24):   # 金色の光
        a = math.pi * (i / 23) + math.pi
        x0, y0 = cx + math.cos(a) * (r + 22), cy + math.sin(a) * (r + 22)
        x1, y1 = cx + math.cos(a) * (r + (48 if i % 2 else 78)), cy + math.sin(a) * (r + (48 if i % 2 else 78))
        d.line([(x0, y0), (x1, y1)], fill=GOLD, width=6)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED)
    # 屋根(切妻)と瓦の線
    top, bot = 408, 486
    d.polygon([(70, bot), (cx, top), (W - 70, bot)], fill=mp.BLUE)
    d.polygon([(70, bot), (cx, top), (W - 70, bot), (W - 70, bot - 10), (cx, top - 14), (70, bot - 10)], fill=mp.INK)
    for k in range(1, 12):
        for sgn in (-1, 1):
            x = cx + sgn * k * 40
            yt = top + (bot - top) * (k * 40) / (cx - 70)
            d.line([(x, yt + 4), (x, bot)], fill=(255, 255, 255), width=2)
    d.rectangle([70, bot, W - 70, bot + 8], fill=mp.INK)
    # --- 謹賀新年 ---
    center(d, 518, "謹賀新年", mincho(132), RED, gap=34)
    # --- あけましておめでとうございます(黄色の帯) ---
    t = "あけましておめでとうございます"
    f = mp.font(54)
    mp.title_hl(d, t, 700, 54, 1000, x=int((W - f.getlength(t) - 28) / 2))
    # --- 本文 ---
    lines = ["旧年中は格別のお引き立てを賜り、厚く御礼申し上げます。",
             "本年も、地域の皆さまの屋根と住まいをお守りできるよう、",
             "社員一同、誠心誠意つとめてまいります。",
             "本年もどうぞよろしくお願い申し上げます。"]
    fb = mincho(35)
    y = 812
    for ln in lines:
        center(d, y, ln, fb, mp.INK)
        y += 56
    # --- 日付・署名・社長写真 ---
    d.line([(120, 1058), (W - 120, 1058)], fill=GOLD, width=3)
    d.text((130, 1092), f"令和{reiwa}年 元旦", font=mincho(40), fill=mp.INK)
    d.text((130, 1150), "株式会社北野工作所　代表 北野 完", font=mincho(36), fill=mp.INK)
    mp.person(im, d, 800, 1070, 150)
    cap = f"""あけましておめでとうございます🎍

旧年中は格別のお引き立てを賜り、厚く御礼申し上げます。

北野工作所は大正9年の創業以来、香芝市を中心に、地域の皆さまの屋根と住まいを守る仕事を続けてまいりました。

本年も、皆さまに安心してお過ごしいただけるよう、社員一同、誠心誠意つとめてまいります。

{year}年も、どうぞよろしくお願い申し上げます。

令和{reiwa}年 元旦
株式会社北野工作所
代表 北野 完"""
    im.save(mp.OUT / f"{slug}.jpg", quality=92)
    (mp.OUT / f"{slug}.txt").write_text(mp.with_cta(cap).strip() + "\n\n" + mp.TAGS + " #謹賀新年 #あけましておめでとうございます\n", encoding="utf-8")
    print("saved", slug)
    return slug


# ---------------- 動画: 明るい「新年の幕開け」(ユーザー指示 2026-12-30) ----------------
# 紅白の幕が左右に開く → 初日の出がふわっと出る → 謹賀新年が1文字ずつ → あいさつ文 → 署名。金と紅の紙ふぶきが上から舞う。
# 「下から出る動きなし」のルールは守る(横に開く・上から降る・その場で出る、だけ)。
def make_video(year):
    import random, subprocess
    from PIL import ImageChops
    import make_videos as mv
    slug = f"day_{year}0101_nenga"
    card = Image.open(mp.OUT / f"{slug}.jpg").convert("RGB")
    W, H, VW, VH, OY, FPS = mv.W, mv.H, mv.VW, mv.VH, mv.OY, mv.FPS
    HEAD, FOOT = mv.HEAD, mv.FOOT
    total = 9.0
    ease = mv.ease
    WHITE = (255, 255, 255)

    bg = Image.new("RGB", (VW, VH), WHITE)
    bg.paste(Image.new("RGB", (VW, VH - OY - FOOT), mp.BLUE), (0, OY + FOOT))
    bg.paste(card.crop((0, 0, W, HEAD + 2)), (0, OY))
    bg.paste(card.crop((0, FOOT, W, H)), (0, OY + FOOT))
    final = bg.copy(); final.paste(card, (0, OY))

    def put(fr, img, x, y, p):
        """白地の部品を、濃さ p で重ねる(まわりの白で隣を消さない)"""
        if p <= 0:
            return
        if p < 1:
            img = Image.blend(Image.new("RGB", img.size, WHITE), img, p)
        x, y = int(round(x)), int(round(y))
        box = (max(0, x), max(0, y), min(VW, x + img.width), min(VH, y + img.height))
        if box[2] <= box[0] or box[3] <= box[1]:
            return
        src = img.crop((box[0] - x, box[1] - y, box[2] - x, box[3] - y))
        fr.paste(ImageChops.darker(fr.crop(box), src), box)

    def pop(fr, box, t, dur, s0):
        """その場で、大きさ s0→1 に落ち着きながら出る"""
        p = ease(t / dur)
        if p <= 0:
            return
        im = card.crop(box)
        s = s0 + (1 - s0) * p
        if abs(s - 1) > 0.003:
            im2 = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
        else:
            im2 = im
        put(fr, im2, box[0] + (im.width - im2.width) / 2, OY + box[1] + (im.height - im2.height) / 2, min(1, p * 1.4))

    # 謹賀新年 の4文字の位置(make() の center と同じ計算)
    f = mincho(132); gap = 34
    x0 = (W - (sum(f.getlength(c) for c in "謹賀新年") + gap * 3)) / 2
    chars = []
    for c in "謹賀新年":
        chars.append((int(x0 - gap / 2), 505, int(x0 + f.getlength(c) + gap / 2), 684)); x0 += f.getlength(c) + gap
    lines = [(0, 800 + 56 * i, W, 856 + 56 * i) for i in range(4)]

    # 紅白の幕(たてじま＋ひだの影＋上に金の帯)
    cur = Image.new("RGB", (VW, VH), WHITE)
    cd = ImageDraw.Draw(cur)
    sw = 90
    for k in range(VW // sw):
        col = RED if k % 2 == 0 else (255, 250, 245)
        for dx in range(sw):
            sh = 1 - 0.16 * abs(math.sin(math.pi * dx / sw * 1.0 - math.pi / 2)) if True else 1
            cd.line([(k * sw + dx, 0), (k * sw + dx, VH)], fill=tuple(int(v * sh) for v in col))
    cd.rectangle([0, 0, VW, 70], fill=GOLD)
    cd.rectangle([0, 70, VW, 78], fill=(150, 110, 30))
    left, right = cur.crop((0, 0, VW // 2, VH)), cur.crop((VW // 2, 0, VW, VH))

    # 紙ふぶき(上から降る)
    rnd = random.Random(year)
    bits = [dict(x=rnd.uniform(0, VW), t0=rnd.uniform(0.9, 5.2), v=rnd.uniform(330, 560), sz=rnd.uniform(11, 20),
                 sway=rnd.uniform(20, 60), ph=rnd.uniform(0, 6.28), rot=rnd.uniform(2, 6),
                 col=rnd.choice([GOLD, GOLD, (232, 196, 90), RED, (240, 120, 130), mp.YELLOW])) for _ in range(90)]

    out = mp.OUT / f"{slug}.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{VW}x{VH}", "-r", str(FPS), "-i", "-",
           "-f", "lavfi", "-t", f"{total:.2f}", "-i", "anullsrc=r=44100:cl=stereo",
           "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "96k", "-shortest", "-movflags", "+faststart", str(out)]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    fr = final
    for i in range(int(total * FPS)):
        now = i / FPS
        if now >= 6.9:
            fr = final.copy()
        else:
            fr = bg.copy()
            pop(fr, (0, 150, W, 500), now - 1.1, 0.9, 0.82)                 # 初日の出と屋根
            for k, b in enumerate(chars):                                   # 謹賀新年 1文字ずつ
                pop(fr, b, now - (2.1 + 0.32 * k), 0.45, 1.5)
            p = ease((now - 3.6) / 0.6)                                     # 黄色の帯: 左から開く
            if p > 0:
                wv = int(W * p)
                fr.paste(card.crop((0, 688, wv, 778)), (0, OY + 688))
            for k, b in enumerate(lines):                                   # あいさつ文: 1行ずつ左からすっと
                p = ease((now - (4.3 + 0.38 * k)) / 0.55)
                put(fr, card.crop(b), -40 * (1 - p), OY + b[1], p)
            p = ease((now - 6.0) / 0.7)                                     # 署名
            put(fr, card.crop((0, 1045, W, 1228)), 0, OY + 1045, p)
        d = ImageDraw.Draw(fr)
        for b in bits:                                                      # 紙ふぶき
            t = now - b["t0"]
            if t < 0 or now > 7.6:
                continue
            y = -30 + b["v"] * t
            if y > VH + 30:
                continue
            x = b["x"] + b["sway"] * math.sin(b["ph"] + t * 2.2)
            wv = b["sz"] * abs(math.cos(b["ph"] + t * b["rot"])) + 2
            a = b["ph"] + t * 1.3
            pts = [(x + math.cos(a + q) * (wv if j % 2 else b["sz"]) / 1.4, y + math.sin(a + q) * (b["sz"] if j % 2 else wv) / 1.4)
                   for j, q in enumerate((0, math.pi / 2, math.pi, math.pi * 1.5))]
            d.polygon(pts, fill=b["col"])
        mv.draw_shine(fr, now - 7.3)
        p = ease((now - 0.5) / 1.3)                                         # 幕が左右に開く
        if p < 1:
            off = int((VW // 2 + 10) * p)
            fr.paste(left, (-off, 0)); fr.paste(right, (VW // 2 + off, 0))
        ff.stdin.write(fr.tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError("ffmpeg 失敗")
    mv.add_music(out)
    mv.save_cover(slug, final)
    print("saved", out.name)


if __name__ == "__main__":
    y = int(sys.argv[1]) if len(sys.argv) > 1 else 2027
    make(y)
    make_video(y)
