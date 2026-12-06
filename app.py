import streamlit as st
import streamlit.components.v1 as components
import os
import io
import zipfile
import random
import base64
import urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
import arabic_reshaper
from bidi.algorithm import get_display

st.set_page_config(
    page_title="استوديو أغلفة اليوتيوب المتكامل",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- تنسيق CSS لمحاكاة واجهة البرنامج الأصلية بالضبط ودعم الجوال ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Cairo', sans-serif !important;
    direction: rtl;
    text-align: right;
}

.stApp {
    background-color: #f1f5f9;
}

.main-header {
    background-color: #0f172a;
    color: white;
    padding: 12px 16px;
    border-radius: 8px;
    text-align: center;
    font-weight: 800;
    font-size: 1.05rem;
    margin-bottom: 12px;
    box-shadow: 0 2px 6px rgba(0,0,0,0.15);
}

.preview-header {
    background-color: #1e293b;
    color: white;
    padding: 8px 12px;
    border-radius: 8px 8px 0 0;
    text-align: center;
    font-weight: 700;
    font-size: 0.95rem;
}

.section-bar {
    background-color: #e2e8f0;
    padding: 8px 12px;
    border-radius: 8px;
    margin-bottom: 8px;
    border: 1px solid #cbd5e1;
}

.logo-bar {
    background-color: #fef3c7;
    padding: 8px 12px;
    border-radius: 8px;
    border: 1px solid #f59e0b;
    margin-top: 8px;
}

/* أزرار ملونة مطابقة للصورة */
div.stButton > button {
    width: 100%;
    border-radius: 6px;
    font-weight: 700 !important;
    padding: 0.45rem 0.6rem;
    transition: all 0.2s;
}

/* زر التوليد الأخضر */
div[data-testid="stDownloadButton"] > button {
    width: 100%;
    background-color: #10b981 !important;
    color: white !important;
    font-weight: 800 !important;
    font-size: 1rem !important;
    padding: 0.7rem !important;
    border-radius: 8px !important;
    border: none !important;
}

/* إخفاء المساحات الزائدة في الجوال */
.block-container {
    padding-top: 1rem !important;
    padding-bottom: 2rem !important;
    max-width: 1250px;
}
</style>
""", unsafe_allow_html=True)

# --- تحميل الخطوط العربية تلقائياً داخل التطبيق ---
FONT_SOURCES = {
    "Amiri-Bold.ttf": "https://github.com/google/fonts/raw/main/ofl/amiri/Amiri-Bold.ttf",
    "Amiri-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/amiri/Amiri-Regular.ttf",
    "Cairo-Bold.ttf": "https://github.com/google/fonts/raw/main/ofl/cairo/Cairo%5Bslnt%2Cwght%5D.ttf",
    "Tajawal-Bold.ttf": "https://github.com/google/fonts/raw/main/ofl/tajawal/Tajawal-Bold.ttf",
    "Tajawal-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/tajawal/Tajawal-Regular.ttf",
}

@st.cache_resource
def ensure_arabic_fonts():
    os.makedirs("fonts_cache", exist_ok=True)
    downloaded = {}
    for fname, url in FONT_SOURCES.items():
        local_path = fname if os.path.exists(fname) else os.path.join("fonts_cache", fname)
        if not os.path.exists(local_path):
            try:
                urllib.request.urlretrieve(url, local_path)
            except Exception:
                pass
        if os.path.exists(local_path):
            downloaded[fname] = local_path
    return downloaded

AVAILABLE_FONTS = ensure_arabic_fonts()

def format_arabic(text):
    reshaped = arabic_reshaper.reshape(str(text))
    return get_display(reshaped)

def get_default_bold_font():
    for name in ["Amiri-Bold.ttf", "Tajawal-Bold.ttf", "Cairo-Bold.ttf"]:
        if name in AVAILABLE_FONTS:
            return AVAILABLE_FONTS[name]
    return None

def get_default_sub_font():
    for name in ["Amiri-Regular.ttf", "Tajawal-Regular.ttf", "Cairo-Bold.ttf"]:
        if name in AVAILABLE_FONTS:
            return AVAILABLE_FONTS[name]
    return None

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
def isolate_artist_raw(image_bytes):
    pil_img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
    try:
        from rembg import remove
        artist_rgba = remove(pil_img)
    except Exception:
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

def render_theme_background(width, height, theme, seed=42):
    rng = random.Random(seed)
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

def img_to_base64(pil_img, fmt="PNG"):
    buf = io.BytesIO()
    pil_img.save(buf, format=fmt)
    return base64.b64encode(buf.getvalue()).decode()

# --- تهيئة حالة الجلسة ---
if "theme_idx" not in st.session_state:
    st.session_state.theme_idx = 0
if "bg_seed" not in st.session_state:
    st.session_state.bg_seed = 42
if "names_text" not in st.session_state:
    st.session_state.names_text = "نجمة سهيل\nتشوم الشمس\nانتي غير"
if "art_x" not in st.session_state:
    st.session_state.art_x = 50.0
if "art_y" not in st.session_state:
    st.session_state.art_y = 2.0
if "txt_x" not in st.session_state:
    st.session_state.txt_x = 50.0
if "txt_y" not in st.session_state:
    st.session_state.txt_y = 60.0

# التقاط إحداثيات اللمس من رابط الصفحة إن وُجدت
qp = st.query_params
if "ax" in qp:
    try:
        st.session_state.art_x = float(qp["ax"])
        st.session_state.art_y = float(qp["ay"])
        st.session_state.txt_x = float(qp["tx"])
        st.session_state.txt_y = float(qp["ty"])
    except Exception:
        pass

# --- العنوان العلوي المطابق للصورة ---
st.markdown('<div class="main-header">🎬 استوديو أغلفة الزفات (تحكم باللمس للصورة والنص + توليد صور طولية 1080×1920 + شعار)</div>', unsafe_allow_html=True)

# تقسيم الشاشة: عمود التحكم (يمين) وعمود المعاينة باللمس (يسار)
col_controls, col_preview = st.columns([1.35, 1.0], gap="medium")

with col_controls:
    # شريط الأزرار العلوي
    st.markdown('<div class="section-bar">', unsafe_allow_html=True)
    b1, b2, b3, b4 = st.columns(4)
    with b1:
        artist_file = st.file_uploader("🖼️ 1. رفع صورة الفنان", type=["jpg", "jpeg", "png", "webp"], label_visibility="collapsed")
        st.caption("🖼️ 1. رفع صورة الفنان")
    with b2:
        if st.button("🔄 تغيير الخلفية"):
            st.session_state.theme_idx = (st.session_state.theme_idx + 1) % len(THEMES)
            st.session_state.bg_seed = random.randint(1, 9999)
    with b3:
        custom_bg_file = st.file_uploader("📁 خلفية مخصصة", type=["jpg", "jpeg", "png", "webp"], label_visibility="collapsed")
        st.caption("📁 خلفية مخصصة")
    with b4:
        use_custom_color = st.checkbox("🎨 لون مخصص", value=False)
        custom_color = st.color_picker("اختر اللون", "#1e293b", label_visibility="collapsed") if use_custom_color else None
    st.markdown('</div>', unsafe_allow_html=True)

    # اختيار الخطوط العربية المحملة تلقائياً
    f_col1, f_col2 = st.columns(2)
    font_options = list(AVAILABLE_FONTS.keys()) if AVAILABLE_FONTS else ["افتراضي"]
    with f_col1:
        main_font_choice = st.selectbox("🔤 خط العنوان الرئيسي:", font_options, index=0)
    with f_col2:
        default_sub_idx = 1 if len(font_options) > 1 else 0
        sub_font_choice = st.selectbox("✍️ خط (زفة) و(غناء الفنان):", font_options, index=default_sub_idx)

    # أشرطة ضبط الحجم والقص فقط (لأن التحريك باللمس)
    s1, s2 = st.columns(2)
    with s1:
        base_size = st.slider("حجم الخط:", 50, 200, 115)
    with s2:
        cut_val = st.slider("إظهار الصورة %:", 50, 100, 85)

    # حقل النوع
    top_word = st.text_input("1. النوع (زفة / شيلة):", value="زفة")

    # شريط أدوات قائمة الأسماء
    nh1, nh2, nh3 = st.columns([2, 1.3, 1])
    with nh1:
        st.markdown("**2. أسماء الزفات (كل اسم في سطر):**")
    with nh2:
        txt_import = st.file_uploader("📂 استيراد نصي", type=["txt"], label_visibility="collapsed")
        if txt_import is not None:
            imported_content = txt_import.read().decode("utf-8-sig", errors="ignore")
            clean_imp = "\n".join([l.strip() for l in imported_content.splitlines() if l.strip()])
            if clean_imp:
                st.session_state.names_text = clean_imp
    with nh3:
        if st.button("🗑️ مسح"):
            st.session_state.names_text = ""

    names_input = st.text_area(
        "قائمة الأسماء",
        value=st.session_state.names_text,
        height=130,
        label_visibility="collapsed"
    )
    st.session_state.names_text = names_input
    titles_list = [l.strip() for l in names_input.splitlines() if l.strip()]
    st.caption(f"العدد الحالي: ({len(titles_list)} اسم) — يمكنك اللصق مباشرة داخل المربع")

    # حقل غناء الفنان
    artist_line = st.text_input("3. غناء الفنان:", value="غناء : حسين الجسمي")

    # شريط الشعار الأصفر المطابق للصورة
    st.markdown('<div class="logo-bar">', unsafe_allow_html=True)
    lg1, lg2 = st.columns([1.2, 1.8])
    with lg1:
        logo_file = st.file_uploader("⭐ إضافة شعار (أسفل التصميم)", type=["png", "jpg", "jpeg", "webp"])
    with lg2:
        logo_size = st.slider("حجم الشعار:", 120, 1000, 550)
    st.markdown('</div>', unsafe_allow_html=True)

# معالجة صورة الفنان والشعار
raw_artist_rgba = None
if artist_file is not None:
    with st.spinner("⏳ جاري عزل صورة الفنان وتوضيحها..."):
        raw_artist_rgba = isolate_artist_raw(artist_file.getvalue())

logo_rgba = None
if logo_file is not None:
    logo_rgba = Image.open(logo_file).convert("RGBA")

# تجهيز الخطوط المختارة
main_font_path = AVAILABLE_FONTS.get(main_font_choice, get_default_bold_font())
sub_font_path = AVAILABLE_FONTS.get(sub_font_choice, get_default_sub_font())

def compose_vertical_cover(w, h, theme, seed, custom_bg_bytes, t_word, z_name, a_line, art_x_pct, art_y_pct, txt_x_pct, txt_y_pct):
    if custom_bg_bytes is not None:
        bg_img = Image.open(io.BytesIO(custom_bg_bytes)).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
        txt_col = "#1e293b"
    else:
        bg_img, txt_col = render_theme_background(w, h, theme, seed=seed)

    canvas = bg_img.copy().convert("RGBA")

    if raw_artist_rgba is not None:
        processed_artist = prepare_artist_for_canvas(raw_artist_rgba, int(h * 0.62), cut_val)
        artist_x = int(w * (art_x_pct / 100.0)) - (processed_artist.width // 2)
        artist_y = int(h * (art_y_pct / 100.0))
        canvas.paste(processed_artist, (artist_x, artist_y), processed_artist)

    active_color = custom_color if custom_color else txt_col
    text_center_x = int(w * (txt_x_pct / 100.0))
    y_center = int(h * (txt_y_pct / 100.0))

    if logo_rgba is not None:
        aspect_ratio = logo_rgba.height / logo_rgba.width
        target_logo_h = int(logo_size * aspect_ratio)
        resized_logo = logo_rgba.resize((logo_size, target_logo_h), Image.Resampling.LANCZOS)
        logo_x = (w - logo_size) // 2
        logo_y = h - target_logo_h - 50
        canvas.paste(resized_logo, (logo_x, logo_y), resized_logo)

    final_rgb = canvas.convert("RGB")
    draw = ImageDraw.Draw(final_rgb)

    try:
        font_main = ImageFont.truetype(main_font_path, int(base_size * 1.25)) if main_font_path else ImageFont.load_default()
        font_top = ImageFont.truetype(sub_font_path, int(base_size * 0.44)) if sub_font_path else ImageFont.load_default()
        font_sub = ImageFont.truetype(sub_font_path, int(base_size * 0.48)) if sub_font_path else ImageFont.load_default()
    except Exception:
        font_top = font_main = font_sub = ImageFont.load_default()

    fmt_main = format_arabic(str(z_name))
    mx1, my1, mx2, my2 = draw.textbbox((0, 0), fmt_main, font=font_main)
    main_w, main_h = mx2 - mx1, my2 - my1
    main_x = text_center_x - (main_w // 2)

    if t_word.strip():
        clean_top = t_word.strip().replace("♪", "").strip()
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

    if a_line.strip():
        fmt_sub = format_arabic(a_line.strip())
        sx1, sy1, sx2, sy2 = draw.textbbox((0, 0), fmt_sub, font=font_sub)
        sub_x = text_center_x - ((sx2 - sx1) // 2)
        sub_y = y_center + main_h + 55
        draw.text((sub_x, sub_y), fmt_sub, font=font_sub, fill=active_color, stroke_width=2, stroke_fill="#ffffff")

    return final_rgb

# --- لوحة المعاينة التفاعلية باللمس على الجوال ---
with col_preview:
    st.markdown('<div class="preview-header">👁️ معاينة الغلاف الطولي (اسحب الصورة أو النص بإصبعك للتحريك)</div>', unsafe_allow_html=True)

    current_theme = THEMES[st.session_state.theme_idx]
    custom_bg_bytes = custom_bg_file.getvalue() if custom_bg_file is not None else None
    sample_title = titles_list[0] if titles_list else "نجمة سهيل"

    # توليد طبقات منفصلة للتحريك الفوري السلس باللمس على الجوال
    if custom_bg_bytes is not None:
        bg_preview = Image.open(io.BytesIO(custom_bg_bytes)).convert("RGB").resize((540, 960), Image.Resampling.LANCZOS)
        txt_col_prev = "#1e293b"
    else:
        bg_preview, txt_col_prev = render_theme_background(540, 960, current_theme, seed=st.session_state.bg_seed)

    bg_b64 = img_to_base64(bg_preview, "JPEG")

    artist_b64 = ""
    art_w_pct = 65
    if raw_artist_rgba is not None:
        proc_art = prepare_artist_for_canvas(raw_artist_rgba, int(960 * 0.62), cut_val)
        art_w_pct = round((proc_art.width / 540.0) * 100, 1)
        artist_b64 = img_to_base64(proc_art, "PNG")

    # طبقة النص الشفافة للتحريك باللمس
    txt_layer = Image.new("RGBA", (540, 960), (0, 0, 0, 0))
    draw_t = ImageDraw.Draw(txt_layer)
    active_c = custom_color if custom_color else txt_col_prev
    prev_size = int(base_size * 0.5)

    try:
        f_main_p = ImageFont.truetype(main_font_path, int(prev_size * 1.25)) if main_font_path else ImageFont.load_default()
        f_top_p = ImageFont.truetype(sub_font_path, int(prev_size * 0.44)) if sub_font_path else ImageFont.load_default()
        f_sub_p = ImageFont.truetype(sub_font_path, int(prev_size * 0.48)) if sub_font_path else ImageFont.load_default()
    except Exception:
        f_main_p = f_top_p = f_sub_p = ImageFont.load_default()

    cx_p = 270
    cy_p = 480
    fmt_m = format_arabic(sample_title)
    mx1, my1, mx2, my2 = draw_t.textbbox((0, 0), fmt_m, font=f_main_p)
    mw, mh = mx2 - mx1, my2 - my1
    mx = cx_p - (mw // 2)

    if top_word.strip():
        clean_t = top_word.strip().replace("♪", "").strip()
        fmt_t = format_arabic(clean_t)
        tx1, ty1, tx2, ty2 = draw_t.textbbox((0, 0), fmt_t, font=f_top_p)
        tw, th = tx2 - tx1, ty2 - ty1
        ns = max(14, int(th * 0.90))
        tx = cx_p - (tw // 2) + int(mw * 0.12)
        ty = cy_p - th - 8
        draw_t.text((tx, ty), fmt_t, font=f_top_p, fill=active_c, stroke_width=1, stroke_fill="#ffffff")
        draw_music_note_icon(draw_t, tx + tw + 6, ty + int((th - ns) * 0.3), ns, active_c, "#ffffff")

    draw_t.text((mx + 2, cy_p + 2), fmt_m, font=f_main_p, fill="#cbd5e1")
    draw_t.text((mx, cy_p), fmt_m, font=f_main_p, fill=active_c, stroke_width=2, stroke_fill="#ffffff")

    if artist_line.strip():
        fmt_s = format_arabic(artist_line.strip())
        sx1, sy1, sx2, sy2 = draw_t.textbbox((0, 0), fmt_s, font=f_sub_p)
        sx = cx_p - ((sx2 - sx1) // 2)
        sy = cy_p + mh + 28
        draw_t.text((sx, sy), fmt_s, font=f_sub_p, fill=active_c, stroke_width=1, stroke_fill="#ffffff")

    # قص طبقة النص حول المحتوى لتكون سهلة السحب باللمس
    tbbox = txt_layer.getbbox()
    if tbbox:
        pad = 20
        crop_box = (max(0, tbbox[0]-pad), max(0, tbbox[1]-pad), min(540, tbbox[2]+pad), min(960, tbbox[3]+pad))
        txt_cropped = txt_layer.crop(crop_box)
        txt_w_pct = round((txt_cropped.width / 540.0) * 100, 1)
    else:
        txt_cropped = txt_layer
        txt_w_pct = 80
    txt_b64 = img_to_base64(txt_cropped, "PNG")

    logo_b64 = ""
    logo_w_pct = round((logo_size / 1080.0) * 100, 1)
    if logo_rgba is not None:
        logo_b64 = img_to_base64(logo_rgba, "PNG")

    # مكون HTML5 Canvas / Touch تفاعلي للتحريك باللمس على الجوال
    touch_html = f"""
    <div id="stage-wrap" style="width:100%; display:flex; flex-direction:column; align-items:center; background:#cbd5e1; padding:10px; border-radius:0 0 8px 8px; user-select:none;">
        <div id="canvas-box" style="position:relative; width:270px; height:480px; background-image:url('data:image/jpeg;base64,{bg_b64}'); background-size:cover; border:2px solid #1e293b; border-radius:6px; overflow:hidden; touch-action:none;">
            {f'<img id="artist-el" src="data:image/png;base64,{artist_b64}" style="position:absolute; width:{art_w_pct}%; left:{st.session_state.art_x}%; top:{st.session_state.art_y}%; transform:translateX(-50%); cursor:grab; touch-action:none; border:1px dashed rgba(37,99,235,0.4);" />' if artist_b64 else '<div style="position:absolute; top:25%; width:100%; text-align:center; color:#475569; font-weight:bold; font-family:sans-serif;">ارفع صورة الفنان<br>للتحريك باللمس هنا</div>'}
            <img id="text-el" src="data:image/png;base64,{txt_b64}" style="position:absolute; width:{txt_w_pct}%; left:{st.session_state.txt_x}%; top:{st.session_state.txt_y}%; transform:translate(-50%, -50%); cursor:grab; touch-action:none; border:1px dashed rgba(16,185,129,0.5);" />
            {f'<img src="data:image/png;base64,{logo_b64}" style="position:absolute; width:{logo_w_pct}%; left:50%; bottom:12px; transform:translateX(-50%); pointer-events:none;" />' if logo_b64 else ''}
        </div>
        <div style="margin-top:8px; font-family:sans-serif; font-size:12px; color:#1e293b; text-align:center; font-weight:bold;">
            👆 المس الصورة أو النص واسحبه للمكان المطلوب
        </div>
        <button id="apply-btn" style="margin-top:6px; background:#2563eb; color:white; border:none; padding:6px 14px; border-radius:6px; font-weight:bold; cursor:pointer; font-size:13px;">
            ✅ تثبيت المواقع المختارة باللمس
        </button>
    </div>

    <script>
    const box = document.getElementById('canvas-box');
    const artist = document.getElementById('artist-el');
    const textEl = document.getElementById('text-el');
    const applyBtn = document.getElementById('apply-btn');

    let state = {{
        ax: {st.session_state.art_x},
        ay: {st.session_state.art_y},
        tx: {st.session_state.txt_x},
        ty: {st.session_state.txt_y}
    }};

    function makeDraggable(el, keyX, keyY) {{
        if (!el) return;
        let dragging = false;

        const onStart = (e) => {{
            dragging = true;
            e.preventDefault();
        }};

        const onMove = (e) => {{
            if (!dragging) return;
            const rect = box.getBoundingClientRect();
            const clientX = e.touches ? e.touches[0].clientX : e.clientX;
            const clientY = e.touches ? e.touches[0].clientY : e.clientY;
            let pctX = ((clientX - rect.left) / rect.width) * 100;
            let pctY = ((clientY - rect.top) / rect.height) * 100;
            pctX = Math.max(5, Math.min(95, pctX));
            pctY = Math.max(0, Math.min(90, pctY));
            state[keyX] = pctX.toFixed(1);
            state[keyY] = pctY.toFixed(1);
            el.style.left = state[keyX] + '%';
            el.style.top = state[keyY] + '%';
        }};

        const onEnd = () => {{
            dragging = false;
        }};

        el.addEventListener('mousedown', onStart);
        el.addEventListener('touchstart', onStart, {{passive: false}});
        window.addEventListener('mousemove', onMove);
        window.addEventListener('touchmove', onMove, {{passive: false}});
        window.addEventListener('mouseup', onEnd);
        window.addEventListener('touchend', onEnd);
    }}

    makeDraggable(artist, 'ax', 'ay');
    makeDraggable(textEl, 'tx', 'ty');

    applyBtn.addEventListener('click', () => {{
        const url = new URL(window.parent.location.href);
        url.searchParams.set('ax', state.ax);
        url.searchParams.set('ay', state.ay);
        url.searchParams.set('tx', state.tx);
        url.searchParams.set('ty', state.ty);
        window.parent.history.replaceState({{}}, '', url);
        applyBtn.innerText = '✔️ تم حفظ الموقع! اضغط زر التوليد بالأسفل';
        applyBtn.style.background = '#059669';
    }});
    </script>
    """
    components.html(touch_html, height=575)

# --- زر التوليد الأخضر في الأسفل ---
st.markdown("---")
if st.button("🚀 توليد وحفظ صورة طولية لكل زفة (الصور الطولية فقط 1080×1920)", use_container_width=True):
    if raw_artist_rgba is None:
        st.warning("⚠️ يرجى رفع صورة الفنان أولاً!")
    elif not titles_list:
        st.warning("⚠️ يرجى كتابة أو لصق اسم زفة واحد على الأقل!")
    else:
        with st.spinner("⏳ جاري توليد الصور الطولية عالية الجودة (1080×1920)..."):
            zip_buffer = io.BytesIO()
            generated_images = []
            with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
                for idx, title in enumerate(titles_list):
                    theme_choice = THEMES[(st.session_state.theme_idx + idx) % len(THEMES)]
                    seed_choice = st.session_state.bg_seed + idx
                    img_vert = compose_vertical_cover(
                        1080, 1920,
                        theme_choice,
                        seed_choice,
                        custom_bg_bytes,
                        top_word,
                        title,
                        artist_line,
                        st.session_state.art_x,
                        st.session_state.art_y,
                        st.session_state.txt_x,
                        st.session_state.txt_y
                    )
                    safe_name = "".join(c for c in title if c.isalnum() or c in (" ", "-", "_")).strip() or f"zaffa_{idx+1}"
                    filename = f"{safe_name}_طولي_1080x1920.jpg"
                    img_bytes_io = io.BytesIO()
                    img_vert.save(img_bytes_io, format="JPEG", quality=95)
                    zf.writestr(filename, img_bytes_io.getvalue())
                    generated_images.append((filename, img_bytes_io.getvalue(), title))

            st.success(f"🎉 تم توليد {len(generated_images)} صورة طولية بنجاح!")
            st.download_button(
                label=f"📦 تحميل جميع الأغلفة دفعة واحدة ({len(generated_images)} صورة ZIP)",
                data=zip_buffer.getvalue(),
                file_name="اغلفة_الزفات_1080x1920.zip",
                mime="application/zip"
            )

            cols = st.columns(min(3, len(generated_images)))
            for i, (fname, data_bytes, t_label) in enumerate(generated_images):
                with cols[i % 3]:
                    st.image(data_bytes, caption=t_label, use_container_width=True)
                    st.download_button(
                        label=f"⬇️ تحميل ({t_label})",
                        data=data_bytes,
                        file_name=fname,
                        mime="image/jpeg",
                        key=f"dl_single_{i}"
                    )
