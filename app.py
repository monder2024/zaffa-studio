import streamlit as st
import os
import io
import random
import zipfile
import requests
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
import arabic_reshaper
from bidi.algorithm import get_display

st.set_page_config(page_title="استوديو أغلفة الزفات", page_icon="🎬", layout="centered")

st.markdown("""
<style>
    .stApp { direction: rtl; text-align: right; }
    div[data-testid="stSidebar"] { direction: rtl; text-align: right; }
</style>
""", unsafe_allow_html=True)

def format_arabic(text):
    reshaped = arabic_reshaper.reshape(str(text))
    return get_display(reshaped)

def draw_music_note_icon(draw, x, y, size, color, stroke_color="#ffffff"):
    r = max(3, int(size * 0.22))
    stem_h = int(size * 0.85)
    stem_w = max(2, int(size * 0.11))
    cx = x + r + 2
    cy = y + stem_h

    draw.ellipse([cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2], fill=stroke_color)
    draw.rectangle([cx + r - stem_w - 2, y - 2, cx + r + 2, cy + 2], fill=stroke_color)
    flag_pts_bg = [
        (cx + r - 2, y - 2),
        (cx + r + int(size * 0.42) + 2, y + int(size * 0.25)),
        (cx + r + int(size * 0.35) + 2, y + int(size * 0.42) + 2),
        (cx + r - 2, y + int(size * 0.18) + 2)
    ]
    draw.polygon(flag_pts_bg, fill=stroke_color)

    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    draw.rectangle([cx + r - stem_w, y, cx + r, cy], fill=color)
    flag_pts = [
        (cx + r, y),
        (cx + r + int(size * 0.42), y + int(size * 0.25)),
        (cx + r + int(size * 0.35), y + int(size * 0.42)),
        (cx + r, y + int(size * 0.18))
    ]
    draw.polygon(flag_pts, fill=color)

def enhance_rgba_image(artist_rgba):
    bbox = artist_rgba.getbbox()
    if bbox:
        artist_rgba = artist_rgba.crop(bbox)
    rgb_part = artist_rgba.convert("RGB")
    _, _, _, alpha_part = artist_rgba.split()
    rgb_part = ImageEnhance.Sharpness(rgb_part).enhance(1.55)
    rgb_part = ImageEnhance.Contrast(rgb_part).enhance(1.10)
    rgb_part = ImageEnhance.Color(rgb_part).enhance(1.06)
    enhanced = rgb_part.convert("RGBA")
    enhanced.putalpha(alpha_part)
    return enhanced

@st.cache_data(show_spinner="⏳ جاري تجهيز الصورة...")
def process_artist_image(image_bytes, mode, api_key):
    if mode == "صورة مفرغة جاهزة (PNG شفاف)":
        pil_img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
        return enhance_rgba_image(pil_img)
    else:
        if not api_key or not api_key.strip():
            raise ValueError("يرجى إدخال مفتاح Remove.bg API المجاني أو اختيار وضع (صورة مفرغة جاهزة).")
        response = requests.post(
            "https://api.remove.bg/v1.0/removebg",
            files={"image_file": ("artist.png", image_bytes)},
            data={"size": "auto"},
            headers={"X-Api-Key": api_key.strip()},
            timeout=30
        )
        if response.status_code == 200:
            pil_img = Image.open(io.BytesIO(response.content)).convert("RGBA")
            return enhance_rgba_image(pil_img)
        else:
            raise ValueError(f"تعذر العزل من Remove.bg (رمز {response.status_code}): تأكد من صحة المفتاح أو الرصيد المجاني.")

def prepare_artist_for_canvas(raw_artist_rgba, target_height, cut_percent=85):
    orig_w, orig_h = raw_artist_rgba.size
    crop_h = max(80, int(orig_h * (cut_percent / 100.0)))
    cropped = raw_artist_rgba.crop((0, 0, orig_w, crop_h))
    scale = target_height / float(crop_h)
    new_w = max(50, int(orig_w * scale))
    new_h = max(50, int(crop_h * scale))
    resized = cropped.resize((new_w, new_h), Image.Resampling.LANCZOS)
    rgb_part = resized.convert("RGB")
    _, _, _, alpha_part = resized.split()
    alpha_np = np.array(alpha_part, dtype=np.float32)
    fade_start = int(new_h * 0.75)
    for y in range(fade_start, new_h):
        factor = 1.0 - ((y - fade_start) / max(1, (new_h - fade_start)))
        alpha_np[y, :] *= max(0.0, factor ** 1.5)
    result = rgb_part.convert("RGBA")
    result.putalpha(Image.fromarray(alpha_np.astype(np.uint8)))
    return result

THEMES = [
    ((252, 244, 246), (235, 200, 212), (225, 145, 170), (255, 255, 255), "#2c181e"),
    ((232, 246, 255), (185, 222, 248), (135, 195, 240), (255, 255, 255), "#0f2942"),
    ((244, 240, 252), (212, 198, 240), (165, 145, 215), (255, 255, 255), "#22163b"),
    ((248, 243, 236), (222, 202, 180), (175, 130, 95),  (255, 252, 245), "#291a0e"),
    ((238, 248, 245), (195, 228, 220), (130, 190, 175), (255, 255, 255), "#0d2e26"),
]

def render_theme_background(width, height, theme, seed=None):
    if seed is not None:
        random.seed(seed)
    c1, c2, bokeh_c, light_c, txt_c = theme
    r1, g1, b1 = c1
    r2, g2, b2 = c2
    bg = Image.new("RGB", (width, height), c1)
    draw = ImageDraw.Draw(bg)
    for y in range(height):
        ratio = y / height
        r = int(r1 * (1 - ratio) + r2 * ratio)
        g = int(g1 * (1 - ratio) + g2 * ratio)
        b = int(b1 * (1 - ratio) + b2 * ratio)
        draw.line([(0, y), (width, y)], fill=(r, g, b))
    layer1 = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(layer1)
    for _ in range(30):
        side = random.choice(["left", "right", "bottom", "top_corner"])
        if side == "left":
            cx, cy = random.randint(-50, int(width * 0.25)), random.randint(0, height)
        elif side == "right":
            cx, cy = random.randint(int(width * 0.75), width + 50), random.randint(0, height)
        elif side == "bottom":
            cx, cy = random.randint(0, width), random.randint(int(height * 0.68), height + 50)
        else:
            cx, cy = random.randint(0, width), random.randint(-50, int(height * 0.2))
        rx = random.randint(int(width * 0.04), int(width * 0.12))
        ry = random.randint(int(height * 0.04), int(height * 0.12))
        d1.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(*bokeh_c, random.randint(70, 145)))
    layer1 = layer1.filter(ImageFilter.GaussianBlur(radius=34))
    layer2 = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(layer2)
    for _ in range(12):
        cx = random.randint(int(width * 0.15), int(width * 0.85))
        cy = random.randint(int(height * 0.25), int(height * 0.75))
        rx = random.randint(int(width * 0.15), int(width * 0.35))
        ry = random.randint(int(height * 0.15), int(height * 0.35))
        d2.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(*light_c, random.randint(80, 140)))
    layer2 = layer2.filter(ImageFilter.GaussianBlur(radius=55))
    final_bg = Image.alpha_composite(bg.convert("RGBA"), layer1)
    return Image.alpha_composite(final_bg, layer2).convert("RGB"), txt_c

def compose_cover(w, h, raw_artist, theme, seed, custom_bg_img, logo_img, params):
    if custom_bg_img is not None:
        bg_img = custom_bg_img.convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
        txt_col = "#1e293b"
    else:
        bg_img, txt_col = render_theme_background(w, h, theme, seed)

    canvas = bg_img.copy().convert("RGBA")
    is_horizontal = (w > h)

    if is_horizontal:
        processed_artist = prepare_artist_for_canvas(raw_artist, int(h * 0.92), params["cut"])
        artist_y = int(h * 0.05)
    else:
        processed_artist = prepare_artist_for_canvas(raw_artist, int(h * 0.62), params["cut"])
        artist_y = 25

    artist_x = int(w * (params["art_x"] / 100.0)) - (processed_artist.width // 2)
    canvas.paste(processed_artist, (artist_x, artist_y), processed_artist)

    active_color = params["color"] if params["use_custom_color"] else txt_col
    base_size = params["font_size"]
    text_center_x = int(w * (params["txt_x"] / 100.0))
    y_center = int(h * (params["txt_y"] / 100.0))

    if logo_img is not None:
        target_logo_w = params["logo_size"]
        aspect_ratio = logo_img.height / logo_img.width
        target_logo_h = int(target_logo_w * aspect_ratio)
        resized_logo = logo_img.resize((target_logo_w, target_logo_h), Image.Resampling.LANCZOS)
        logo_x = (text_center_x - (target_logo_w // 2)) if is_horizontal else ((w - target_logo_w) // 2)
        logo_y = h - target_logo_h - (35 if is_horizontal else 50)
        canvas.paste(resized_logo, (logo_x, logo_y), resized_logo)

    final_rgb = canvas.convert("RGB")
    draw = ImageDraw.Draw(final_rgb)

    bold_path = "bold.ttf" if os.path.exists("bold.ttf") else None
    reg_path = "regular.ttf" if os.path.exists("regular.ttf") else None

    try:
        font_main = ImageFont.truetype(bold_path, int(base_size * 1.25)) if bold_path else ImageFont.load_default()
        font_top = ImageFont.truetype(reg_path, int(base_size * 0.44)) if reg_path else ImageFont.load_default()
        font_sub = ImageFont.truetype(reg_path, int(base_size * 0.48)) if reg_path else ImageFont.load_default()
    except Exception:
        font_top = font_main = font_sub = ImageFont.load_default()

    fmt_main = format_arabic(params["title"])
    mx1, my1, mx2, my2 = draw.textbbox((0, 0), fmt_main, font=font_main)
    main_w, main_h = mx2 - mx1, my2 - my1
    main_x = text_center_x - (main_w // 2)

    if params["top_word"].strip():
        clean_top = params["top_word"].strip().replace("♪", "").strip()
        fmt_top = format_arabic(clean_top)
        tx1, ty1, tx2, ty2 = draw.textbbox((0, 0), fmt_top, font=font_top)
        top_w, top_h = tx2 - tx1, ty2 - ty1

        note_size = max(24, int(top_h * 0.90))
        top_x = text_center_x - (top_w // 2) + int(main_w * 0.12)
        top_y = y_center - top_h - 14

        draw.text((top_x, top_y), fmt_top, font=font_top, fill=active_color, stroke_width=2, stroke_fill="#ffffff")
        note_x = top_x + top_w + 10
        note_y = top_y + int((top_h - note_size) * 0.3)
        draw_music_note_icon(draw, note_x, note_y, note_size, active_color, "#ffffff")

    draw.text((main_x + 3, y_center + 4), fmt_main, font=font_main, fill="#cbd5e1")
    draw.text((main_x, y_center), fmt_main, font=font_main, fill=active_color, stroke_width=3, stroke_fill="#ffffff")

    if params["artist_line"].strip():
        fmt_sub = format_arabic(params["artist_line"].strip())
        sx1, sy1, sx2, sy2 = draw.textbbox((0, 0), fmt_sub, font=font_sub)
        sub_x = text_center_x - ((sx2 - sx1) // 2)
        sub_y = y_center + main_h + 55
        draw.text((sub_x, sub_y), fmt_sub, font=font_sub, fill=active_color, stroke_width=2, stroke_fill="#ffffff")

    return final_rgb

# --- واجهة المستخدم ---
st.title("🎬 استوديو أغلفة الزفات")

if "theme_idx" not in st.session_state:
    st.session_state.theme_idx = 0
if "seed" not in st.session_state:
    st.session_state.seed = 42

bg_mode = st.radio(
    "طريقة عزل خلفية الفنان:",
    ["عزل تلقائي سحابي (عبر Remove.bg API)", "صورة مفرغة جاهزة (PNG شفاف)"]
)

api_key = ""
if bg_mode == "عزل تلقائي سحابي (عبر Remove.bg API)":
    api_key = st.text_input("🔑 مفتاح Remove.bg API المجاني", type="password", help="احصل عليه مجاناً من remove.bg/api")

artist_file = st.file_uploader("🖼️ 1. ارفع صورة الفنان", type=["jpg", "jpeg", "png", "webp"])

c1, c2 = st.columns(2)
with c1:
    format_choice = st.radio("المقاس:", ["طولي (1080×1920)", "عرضي (1920×1080)"])
with c2:
    if st.button("🔄 تغيير الخلفية والإضاءة", use_container_width=True):
        st.session_state.theme_idx = (st.session_state.theme_idx + 1) % len(THEMES)
        st.session_state.seed = random.randint(1, 99999)

is_horiz = "عرضي" in format_choice
default_art_x, default_txt_x, default_txt_y = (75, 33, 42) if is_horiz else (50, 50, 60)

with st.expander("⚙️ ضبط الأحجام والمواقع", expanded=False):
    font_size = st.slider("حجم الخط", 50, 200, 115)
    txt_y = st.slider("ارتفاع النص %", 25, 82, default_txt_y)
    cut_pct = st.slider("إظهار الصورة %", 50, 100, 85)
    art_x = st.slider("↔️ موقع الصورة", 10, 90, default_art_x)
    txt_x = st.slider("↔️ موقع النص", 10, 90, default_txt_x)
    use_custom_color = st.checkbox("تخصيص لون النص يدوياً")
    custom_color = st.color_picker("اختر لون النص", "#2c181e")

top_word = st.text_input("1. النوع (زفة / شيلة)", value="زفة")
names_text = st.text_area("2. أسماء الزفات (كل اسم في سطر)", value="نجمة سهيل\nتشوم الشمس\nانتي غير", height=110)
artist_line = st.text_input("3. غناء الفنان", value="غناء : حسين الجسمي")

with st.expander("⭐ إضافة شعار أو خلفية مخصصة (اختياري)"):
    logo_file = st.file_uploader("رفع الشعار (PNG شفاف)", type=["png", "jpg", "jpeg", "webp"])
    logo_size = st.slider("حجم الشعار", 120, 1000, 550)
    custom_bg_file = st.file_uploader("رفع خلفية جاهزة بدلاً من التلقائية", type=["jpg", "jpeg", "png", "webp"])

st.divider()
st.subheader("👁️ معاينة الغلاف المباشرة")

if artist_file is not None:
    try:
        raw_artist = process_artist_image(artist_file.getvalue(), bg_mode, api_key)
        logo_img = Image.open(logo_file).convert("RGBA") if logo_file else None
        custom_bg_img = Image.open(custom_bg_file) if custom_bg_file else None

        titles = [l.strip() for l in names_text.splitlines() if l.strip()]
        sample_title = titles[0] if titles else "نجمة سهيل"
        w, h = (1920, 1080) if is_horiz else (1080, 1920)

        params = {
            "cut": cut_pct, "art_x": art_x, "txt_x": txt_x, "txt_y": txt_y,
            "font_size": font_size, "color": custom_color, "use_custom_color": use_custom_color,
            "logo_size": logo_size, "title": sample_title, "top_word": top_word, "artist_line": artist_line
        }

        preview_img = compose_cover(w, h, raw_artist, THEMES[st.session_state.theme_idx], st.session_state.seed, custom_bg_img, logo_img, params)
        st.image(preview_img, use_container_width=True)

        if st.button(f"🚀 توليد ({len(titles)}) غلاف وتجهيزهم للتحميل", type="primary", use_container_width=True):
            if not titles:
                st.warning("يرجى كتابة اسم واحد على الأقل.")
            else:
                zip_buffer = io.BytesIO()
                progress = st.progress(0)
                with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
                    for idx, title in enumerate(titles):
                        p_item = params.copy()
                        p_item["title"] = title
                        theme_item = random.choice(THEMES)
                        seed_item = random.randint(1, 99999)
                        img_out = compose_cover(w, h, raw_artist, theme_item, seed_item, custom_bg_img, logo_img, p_item)

                        img_bytes = io.BytesIO()
                        img_out.save(img_bytes, format="JPEG", quality=95)
                        safe_name = "".join(c for c in title if c.isalnum() or c in (" ", "-", "_")).strip() or f"zaffa_{idx+1}"
                        zf.writestr(f"{safe_name}.jpg", img_bytes.getvalue())
                        progress.progress((idx + 1) / len(titles))

                st.success(f"✅ تم توليد {len(titles)} صورة بنجاح!")
                st.download_button(
                    label="📥 تحميل جميع الأغلفة (ملف ZIP)",
                    data=zip_buffer.getvalue(),
                    file_name="zaffa_covers.zip",
                    mime="application/zip",
                    use_container_width=True
                )
    except Exception as e:
        st.error(str(e))
else:
    st.info("👆 ارفع صورة الفنان بالأعلى لتبدأ المعاينة المباشرة هنا.")
