import streamlit as st
import os
import random
import zipfile
from io import BytesIO
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
import arabic_reshaper
from bidi.algorithm import get_display

st.set_page_config(page_title="استوديو أغلفة الزفات", page_icon="🎬", layout="centered")

st.markdown("""
    <style>
    .stApp {
        direction: rtl;
        text-align: right;
    }
    h1, h2, h3, p, label, .stMarkdown {
        text-align: right !important;
    }
    div[data-testid="stRadio"] > div {
        flex-direction: row-reverse;
        justify-content: flex-end;
    }
    </style>
""", unsafe_allow_html=True)

def format_arabic(text):
    if not text:
        return ""
    reshaped = arabic_reshaper.reshape(str(text))
    return get_display(reshaped)

def get_main_bold_font():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    bold_fonts = [
        os.path.join(script_dir, "Amiri-Bold.ttf"),
        os.path.join(script_dir, "Cairo-Bold.ttf"),
        os.path.join(script_dir, "Tajawal-Bold.ttf"),
        os.path.join(script_dir, "tradbdo.ttf"),
        "Amiri-Bold.ttf",
        "Cairo-Bold.ttf",
        "Tajawal-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/tradbdo.ttf",
        "C:/Windows/Fonts/arialbd.ttf"
    ]
    for f in bold_fonts:
        if os.path.exists(f):
            return f
    return None

def get_sub_elegant_font():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    sub_fonts = [
        os.path.join(script_dir, "Amiri-Regular.ttf"),
        os.path.join(script_dir, "Cairo-Regular.ttf"),
        os.path.join(script_dir, "Tajawal-Regular.ttf"),
        os.path.join(script_dir, "trado.ttf"),
        "Amiri-Regular.ttf",
        "Cairo-Regular.ttf",
        "Tajawal-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/trado.ttf",
        "C:/Windows/Fonts/arial.ttf"
    ]
    for f in sub_fonts:
        if os.path.exists(f):
            return f
    return None

def load_safe_font(font_source, size):
    try:
        if font_source is None:
            return ImageFont.load_default()
        if isinstance(font_source, bytes):
            return ImageFont.truetype(BytesIO(font_source), size)
        if isinstance(font_source, str) and os.path.exists(font_source):
            return ImageFont.truetype(font_source, size)
    except Exception:
        pass
    return ImageFont.load_default()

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

@st.cache_data(show_spinner=False)
def isolate_artist_cached(img_bytes, do_isolate):
    pil_img = Image.open(BytesIO(img_bytes)).convert("RGBA")
    if do_isolate:
        from rembg import remove
        artist_rgba = remove(pil_img)
    else:
        artist_rgba = pil_img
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

def prepare_artist_for_canvas(raw_artist_rgba, target_height, cut_percent=85):
    orig_w, orig_h = raw_artist_rgba.size
    crop_h = max(80, int(orig_h * (cut_percent / 100.0)))
    crop_h = min(orig_h, crop_h)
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
    rng = random.Random(seed)
    c1, c2, bokeh_c, light_c, txt_c = theme
    r1, g1, b1 = c1
    r2, g2, b2 = c2
    bg = Image.new("RGB", (width, height), c1)
    draw = ImageDraw.Draw(bg)
    for y in range(height):
        ratio = y / max(1, height)
        r = int(r1 * (1 - ratio) + r2 * ratio)
        g = int(g1 * (1 - ratio) + g2 * ratio)
        b = int(b1 * (1 - ratio) + b2 * ratio)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    layer1 = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(layer1)
    for _ in range(30):
        side = rng.choice(["left", "right", "bottom", "top_corner"])
        if side == "left":
            cx, cy = rng.randint(-50, int(width * 0.25)), rng.randint(0, height)
        elif side == "right":
            cx, cy = rng.randint(int(width * 0.75), width + 50), rng.randint(0, height)
        elif side == "bottom":
            cx, cy = rng.randint(0, width), rng.randint(int(height * 0.68), height + 50)
        else:
            cx, cy = rng.randint(0, width), rng.randint(-50, int(height * 0.2))
        rx = rng.randint(int(width * 0.04), int(width * 0.12))
        ry = rng.randint(int(height * 0.04), int(height * 0.12))
        d1.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(*bokeh_c, rng.randint(70, 145)))
    layer1 = layer1.filter(ImageFilter.GaussianBlur(radius=34))

    layer2 = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(layer2)
    for _ in range(12):
        cx = rng.randint(int(width * 0.15), int(width * 0.85))
        cy = rng.randint(int(height * 0.25), int(height * 0.75))
        rx = rng.randint(int(width * 0.15), int(width * 0.35))
        ry = rng.randint(int(height * 0.15), int(height * 0.35))
        d2.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(*light_c, rng.randint(80, 140)))
    layer2 = layer2.filter(ImageFilter.GaussianBlur(radius=55))

    final_bg = Image.alpha_composite(bg.convert("RGBA"), layer1)
    return Image.alpha_composite(final_bg, layer2).convert("RGB"), txt_c

def compose_cover(w, h, raw_artist_rgba, theme, seed, custom_bg_bytes, logo_rgba,
                  top_word, zaffa_name, artist_line, base_size, cut_val,
                  art_x_pct, txt_x_pct, txt_y_pct, logo_w_val,
                  custom_color, main_font_src, sub_font_src):
    if custom_bg_bytes is not None:
        bg_img = Image.open(BytesIO(custom_bg_bytes)).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
        txt_col = "#1e293b"
    else:
        bg_img, txt_col = render_theme_background(w, h, theme, seed=seed)

    canvas = bg_img.copy().convert("RGBA")
    is_horizontal = (w > h)

    if is_horizontal:
        processed_artist = prepare_artist_for_canvas(raw_artist_rgba, int(h * 0.92), cut_val)
        artist_y = int(h * 0.05)
    else:
        processed_artist = prepare_artist_for_canvas(raw_artist_rgba, int(h * 0.62), cut_val)
        artist_y = 25

    artist_x = int(w * (art_x_pct / 100.0)) - (processed_artist.width // 2)
    canvas.paste(processed_artist, (artist_x, artist_y), processed_artist)

    active_color = custom_color if custom_color else txt_col
    text_center_x = int(w * (txt_x_pct / 100.0))
    y_center = int(h * (txt_y_pct / 100.0))

    if logo_rgba is not None:
        aspect_ratio = logo_rgba.height / max(1, logo_rgba.width)
        target_logo_h = int(logo_w_val * aspect_ratio)
        resized_logo = logo_rgba.resize((logo_w_val, target_logo_h), Image.Resampling.LANCZOS)
        logo_x = (text_center_x - (logo_w_val // 2)) if is_horizontal else ((w - logo_w_val) // 2)
        logo_y = h - target_logo_h - (35 if is_horizontal else 50)
        canvas.paste(resized_logo, (logo_x, logo_y), resized_logo)

    final_rgb = canvas.convert("RGB")
    draw = ImageDraw.Draw(final_rgb)

    font_main = load_safe_font(main_font_src, int(base_size * 1.25))
    font_top = load_safe_font(sub_font_src, int(base_size * 0.44))
    font_sub = load_safe_font(sub_font_src, int(base_size * 0.48))

    fmt_main = format_arabic(str(zaffa_name))
    mx1, my1, mx2, my2 = draw.textbbox((0, 0), fmt_main, font=font_main)
    main_w, main_h = mx2 - mx1, my2 - my1
    main_x = text_center_x - (main_w // 2)

    if top_word.strip():
        clean_top = top_word.strip().replace("♪", "").strip()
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

    if artist_line.strip():
        fmt_sub = format_arabic(artist_line.strip())
        sx1, sy1, sx2, sy2 = draw.textbbox((0, 0), fmt_sub, font=font_sub)
        sub_x = text_center_x - ((sx2 - sx1) // 2)
        sub_y = y_center + main_h + 55
        draw.text((sub_x, sub_y), fmt_sub, font=font_sub, fill=active_color, stroke_width=2, stroke_fill="#ffffff")

    return final_rgb

if "theme_idx" not in st.session_state:
    st.session_state.theme_idx = 0
if "bg_seed" not in st.session_state:
    st.session_state.bg_seed = 42
if "custom_bg_idx" not in st.session_state:
    st.session_state.custom_bg_idx = 0

st.title("🎬 استوديو أغلفة الزفات")

default_main_font = get_main_bold_font()
default_sub_font = get_sub_elegant_font()
if default_main_font is None:
    st.warning("⚠️ لم يتم العثور على ملف خط عربي في المستودع. ارفع ملف Amiri-Bold.ttf في GitHub أو ارفعه من خيارات الخطوط بالأسفل.")

st.subheader("1️⃣ صورة الفنان والخلفية")
iso_mode = st.radio(
    "طريقة تجهيز صورة الفنان:",
    ["عزل تلقائي للخلفية (rembg)", "صورة مفرغة جاهزة (PNG شفاف)"],
    horizontal=True
)
artist_file = st.file_uploader("ارفع صورة الفنان", type=["jpg", "jpeg", "png", "webp"])

col_bg1, col_bg2 = st.columns(2)
with col_bg1:
    if st.button("🔄 تغيير شكل الخلفية", use_container_width=True):
        st.session_state.theme_idx = (st.session_state.theme_idx + 1) % len(THEMES)
        st.session_state.bg_seed = random.randint(1, 999999)
        st.session_state.custom_bg_idx += 1
with col_bg2:
    format_choice = st.radio("المقاس:", ["📱 طولي (1080×1920)", "🖥️ عرضي (1920×1080)"])

is_horiz = "عرضي" in format_choice

st.subheader("2️⃣ النصوص والأسماء")
top_word = st.text_input("1. النوع (زفة / شيلة)", value="زفة")
names_text = st.text_area("2. أسماء الزفات (كل اسم في سطر)", value="نجمة سهيل\nتشوم الشمس\nانتي غير", height=110)
artist_line = st.text_input("3. غناء الفنان", value="غناء : حسين الجسمي")

titles = [l.strip() for l in names_text.splitlines() if l.strip()]
st.caption(f"عدد الأسماء المدخلة: ({len(titles)} اسم)")

with st.expander("⚙️ ضبط الأحجام، المواقع، الخطوط، والشعار"):
    size_val = st.slider("حجم الخط", 50, 200, 115)
    pos_val = st.slider("ارتفاع النص %", 25, 82, 42 if is_horiz else 60)
    cut_val = st.slider("إظهار الصورة %", 50, 100, 85)
    art_x_val = st.slider("↔️ موقع الصورة %", 10, 90, 75 if is_horiz else 50)
    txt_x_val = st.slider("↔️ موقع النص %", 10, 90, 33 if is_horiz else 50)

    use_custom_color = st.checkbox("تخصيص لون النص يدوياً")
    custom_color = st.color_picker("اختر لون النص", "#2c181e") if use_custom_color else None

    st.markdown("---")
    uploaded_main_font = st.file_uploader("🔤 رفع خط العنوان (.ttf / .otf) - اختياري", type=["ttf", "otf"])
    uploaded_sub_font = st.file_uploader("✍️ رفع خط الفنان (.ttf / .otf) - اختياري", type=["ttf", "otf"])
    custom_bgs = st.file_uploader("📁 رفع خلفيات مخصصة - اختياري", type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True)
    logo_file = st.file_uploader("⭐ إضافة شعار (أسفل التصميم) - اختياري", type=["png", "jpg", "jpeg", "webp"])
    logo_size_val = st.slider("حجم الشعار", 120, 1000, 550)

main_font_src = uploaded_main_font.getvalue() if uploaded_main_font else default_main_font
sub_font_src = uploaded_sub_font.getvalue() if uploaded_sub_font else default_sub_font
logo_rgba = Image.open(logo_file).convert("RGBA") if logo_file else None

if artist_file is not None:
    with st.spinner("⏳ جاري تجهيز صورة الفنان..."):
        raw_artist_rgba = isolate_artist_cached(artist_file.getvalue(), "عزل تلقائي" in iso_mode)

    current_theme = THEMES[st.session_state.theme_idx]
    current_bg_bytes = None
    if custom_bgs:
        chosen_bg = custom_bgs[st.session_state.custom_bg_idx % len(custom_bgs)]
        current_bg_bytes = chosen_bg.getvalue()

    st.subheader("👁️ معاينة الغلاف المباشرة")
    sample_title = titles[0] if titles else "نجمة سهيل"
    prev_w, prev_h = (1920, 1080) if is_horiz else (1080, 1920)
    preview_img = compose_cover(
        prev_w, prev_h, raw_artist_rgba, current_theme, st.session_state.bg_seed,
        current_bg_bytes, logo_rgba, top_word, sample_title, artist_line,
        size_val, cut_val, art_x_val, txt_x_val, pos_val, logo_size_val,
        custom_color, main_font_src, sub_font_src
    )
    st.image(preview_img, caption=f"معاينة: {sample_title}", use_container_width=True)

    st.markdown("---")
    if st.button("🚀 توليد جميع الأغلفة للتحميل", type="primary", use_container_width=True):
        if not titles:
            st.warning("يرجى كتابة اسم زفة واحد على الأقل!")
        else:
            zip_buffer = BytesIO()
            generated_items = []
            progress = st.progress(0)
            with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
                for idx, title in enumerate(titles):
                    item_theme = random.choice(THEMES)
                    item_seed = random.randint(1, 999999)
                    item_bg_bytes = random.choice(custom_bgs).getvalue() if custom_bgs else None
                    safe_name = "".join(c for c in title if c.isalnum() or c in (" ", "-", "_")).strip() or f"zaffa_{idx+1}"

                    img_out = compose_cover(
                        prev_w, prev_h, raw_artist_rgba, item_theme, item_seed,
                        item_bg_bytes, logo_rgba, top_word, title, artist_line,
                        size_val, cut_val, art_x_val, txt_x_val, pos_val, logo_size_val,
                        custom_color, main_font_src, sub_font_src
                    )
                    img_buf = BytesIO()
                    img_out.save(img_buf, format="JPEG", quality=95)
                    dim_label = "عرضي_1920x1080" if is_horiz else "طولي_1080x1920"
                    filename = f"{safe_name}_{dim_label}.jpg"
                    zf.writestr(filename, img_buf.getvalue())
                    generated_items.append((title, filename, img_buf.getvalue()))
                    progress.progress((idx + 1) / len(titles))

            st.success(f"🎉 تم توليد {len(generated_items)} غلاف بنجاح!")
            st.download_button(
                label="📦 تحميل جميع الأغلفة دفعة واحدة (ZIP)",
                data=zip_buffer.getvalue(),
                file_name="zaffa_covers.zip",
                mime="application/zip",
                use_container_width=True
            )
            for idx, (t_name, f_name, f_bytes) in enumerate(generated_items):
                st.image(f_bytes, caption=t_name, use_container_width=True)
                st.download_button(
                    label=f"⬇️ تحميل: {t_name}",
                    data=f_bytes,
                    file_name=f_name,
                    mime="image/jpeg",
                    key=f"dl_btn_{idx}",
                    use_container_width=True
                )
else:
    st.info("👆 ارفع صورة الفنان من الأعلى لبدء المعاينة وتصميم الأغلفة.")
