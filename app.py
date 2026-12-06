import streamlit as st
import streamlit.components.v1 as components
import os
import random
import base64
from io import BytesIO
import zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
import arabic_reshaper
from bidi.algorithm import get_display

st.set_page_config(page_title="استوديو أغلفة اليوتيوب المتكامل", page_icon="🎬", layout="wide", initial_sidebar_state="collapsed")

# --- تنسيق الواجهة لمطابقة التصميم الأصلي ودعم الجوال ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@600;700;800&display=swap');
html, body, [class*="css"] {
    font-family: 'Cairo', sans-serif;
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
    font-size: 1.15rem;
    margin-bottom: 12px;
    box-shadow: 0 2px 6px rgba(0,0,0,0.15);
}
.panel-header {
    background-color: #1e293b;
    color: white;
    padding: 8px 12px;
    border-radius: 6px 6px 0 0;
    text-align: center;
    font-weight: 700;
    font-size: 0.95rem;
}
.logo-bar {
    background-color: #fef3c7;
    border: 1px solid #f59e0b;
    border-radius: 8px;
    padding: 10px 14px;
    margin-top: 8px;
    margin-bottom: 8px;
}
div.stButton > button {
    font-family: 'Cairo', sans-serif;
    font-weight: 700;
    border-radius: 6px;
}
</style>
""", unsafe_allow_html=True)

# --- دوال معالجة اللغة العربية والخطوط ---
def format_arabic(text):
    if not text:
        return ""
    reshaped = arabic_reshaper.reshape(str(text))
    return get_display(reshaped)

def get_main_bold_font():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(base_dir, "Amiri-Bold.ttf"),
        "Amiri-Bold.ttf",
        os.path.join(base_dir, "Cairo-Bold.ttf"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None

def get_sub_elegant_font():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(base_dir, "Amiri-Regular.ttf"),
        "Amiri-Regular.ttf",
        os.path.join(base_dir, "Cairo-Regular.ttf"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None

# --- دالة رسم شعار الموسيقى بدقة عالية ---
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

# --- تحسين وعزل صورة الفنان ---
def enhance_artist_rgba(pil_img):
    artist_rgba = pil_img.convert("RGBA")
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

@st.cache_data(show_spinner=False)
def isolate_artist_cached(image_bytes):
    pil_img = Image.open(BytesIO(image_bytes)).convert("RGBA")
    # التحقق مما إذا كانت الصورة شفافة مسبقاً
    extrema = pil_img.split()[3].getextrema()
    if extrema[0] < 250:
        return enhance_artist_rgba(pil_img)
    try:
        from rembg import remove, new_session
        session = new_session("u2netp")
        removed = remove(pil_img, session=session)
        return enhance_artist_rgba(removed)
    except Exception:
        return enhance_artist_rgba(pil_img)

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

# --- الثيمات والخلفيات ---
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

# --- تهيئة حالة الجلسة ---
if "theme_idx" not in st.session_state:
    st.session_state.theme_idx = 0
if "bg_seed" not in st.session_state:
    st.session_state.bg_seed = 42
if "custom_bg_bytes" not in st.session_state:
    st.session_state.custom_bg_bytes = None
if "art_x" not in st.session_state:
    st.session_state.art_x = 50
if "art_y" not in st.session_state:
    st.session_state.art_y = 2
if "txt_x" not in st.session_state:
    st.session_state.txt_x = 50
if "txt_y" not in st.session_state:
    st.session_state.txt_y = 60

# --- دالة بناء الغلاف الطولي 1080×1920 ---
def compose_vertical_cover(raw_artist, logo_img, theme_idx, bg_seed, custom_bg_bytes,
                           top_word, zaffa_name, artist_line,
                           base_size, cut_val, art_x_pct, art_y_pct, txt_x_pct, txt_y_pct,
                           logo_w, custom_color, main_font_path, sub_font_path):
    w, h = 1080, 1920
    if custom_bg_bytes:
        bg_img = Image.open(BytesIO(custom_bg_bytes)).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
        txt_col = "#1e293b"
    else:
        bg_img, txt_col = render_theme_background(w, h, THEMES[theme_idx % len(THEMES)], seed=bg_seed)

    canvas = bg_img.copy().convert("RGBA")

    # وضع صورة الفنان
    processed_artist = prepare_artist_for_canvas(raw_artist, int(h * 0.62), cut_val)
    artist_x = int(w * (art_x_pct / 100.0)) - (processed_artist.width // 2)
    artist_y = int(h * (art_y_pct / 100.0))
    canvas.paste(processed_artist, (artist_x, artist_y), processed_artist)

    active_color = custom_color if custom_color else txt_col
    text_center_x = int(w * (txt_x_pct / 100.0))
    y_center = int(h * (txt_y_pct / 100.0))

    # وضع الشعار أسفل التصميم
    if logo_img is not None:
        aspect_ratio = logo_img.height / logo_img.width
        target_logo_h = int(logo_w * aspect_ratio)
        resized_logo = logo_img.resize((logo_w, target_logo_h), Image.Resampling.LANCZOS)
        logo_x = (w - logo_w) // 2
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

    # 1. اسم الزفة الرئيسي
    fmt_main = format_arabic(str(zaffa_name))
    mx1, my1, mx2, my2 = draw.textbbox((0, 0), fmt_main, font=font_main)
    main_w, main_h = mx2 - mx1, my2 - my1
    main_x = text_center_x - (main_w // 2)

    # 2. كلمة النوع (زفة/شيلة) مع النوتة الموسيقية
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

    # 3. نص غناء الفنان
    if artist_line.strip():
        fmt_sub = format_arabic(artist_line.strip())
        sx1, sy1, sx2, sy2 = draw.textbbox((0, 0), fmt_sub, font=font_sub)
        sub_x = text_center_x - ((sx2 - sx1) // 2)
        sub_y = y_center + main_h + 55
        draw.text((sub_x, sub_y), fmt_sub, font=font_sub, fill=active_color, stroke_width=2, stroke_fill="#ffffff")

    return final_rgb

# --- العنوان الرئيسي ---
st.markdown('<div class="main-header">🎬 استوديو أغلفة الزفات الطولية (1080×1920) — تحكم باللمس</div>', unsafe_allow_html=True)

col_controls, col_preview = st.columns([1.35, 1])

with col_controls:
    # صف 1: رفع الصورة وتغيير الخلفية واللون
    c1, c2, c3 = st.columns([2, 1, 1])
    with c1:
        artist_file = st.file_uploader("🖼️ 1. رفع صورة الفنان", type=["jpg", "jpeg", "png", "webp"], key="artist_up")
    with c2:
        st.write("")
        if st.button("🔄 خلفية جديدة", use_container_width=True):
            st.session_state.custom_bg_bytes = None
            st.session_state.theme_idx = (st.session_state.theme_idx + 1) % len(THEMES)
            st.session_state.bg_seed = random.randint(1, 99999)
    with c3:
        use_custom_color = st.checkbox("🎨 لون مخصص", value=False)
        picked_color = st.color_picker("اختر اللون", "#2c181e", label_visibility="collapsed") if use_custom_color else None

    # خيارات إضافية مطوية
    with st.expander("📁 خلفية مخصصة أو خط مخصص (اختياري — خطوط Amiri مفعلة تلقائياً)"):
        ec1, ec2, ec3 = st.columns(3)
        with ec1:
            custom_bg_up = st.file_uploader("رفع صورة خلفية", type=["jpg", "jpeg", "png", "webp"], key="bg_up")
            if custom_bg_up:
                st.session_state.custom_bg_bytes = custom_bg_up.getvalue()
        with ec2:
            custom_main_font = st.file_uploader("خط العنوان (.ttf)", type=["ttf", "otf"], key="f_main")
        with ec3:
            custom_sub_font = st.file_uploader("خط الفنان (.ttf)", type=["ttf", "otf"], key="f_sub")

    # صف 2: أشرطة الحجم والارتفاع وإظهار الصورة
    s1, s2, s3 = st.columns(3)
    with s1:
        size_val = st.slider("حجم الخط", 50, 200, 115)
    with s2:
        st.session_state.txt_y = st.slider("ارتفاع النص %", 20, 85, st.session_state.txt_y)
    with s3:
        cut_val = st.slider("إظهار الصورة %", 50, 100, 85)

    # صف 3: ضبط دقيق للموقع الأفقي/العمودي بجانب اللمس
    with st.expander("🎯 ضبط دقيق لموقع الصورة والنص (أو اسحب باللمس على المعاينة)"):
        p1, p2, p3 = st.columns(3)
        with p1:
            st.session_state.art_x = st.slider("↔️ موقع الصورة أفقي %", 10, 90, st.session_state.art_x)
        with p2:
            st.session_state.art_y = st.slider("↕️ موقع الصورة عمودي %", -10, 40, st.session_state.art_y)
        with p3:
            st.session_state.txt_x = st.slider("↔️ موقع النص أفقي %", 10, 90, st.session_state.txt_x)

    # صف 4: النصوص
    top_word_val = st.text_input("1. النوع (زفة / شيلة)", value="زفة")

    # صف 5: مربع الأسماء مع الاستيراد
    txt_import = st.file_uploader("📂 استيراد أسماء من ملف نصي (.txt) اختياري", type=["txt"], key="txt_up")
    default_names = "نجمة سهيل\nتشوم الشمس\nانتي غير"
    if txt_import is not None:
        try:
            imported_lines = [l.strip() for l in txt_import.getvalue().decode("utf-8-sig").splitlines() if l.strip()]
            if imported_lines:
                default_names = "\n".join(imported_lines)
        except Exception:
            pass

    names_text = st.text_area("2. أسماء الزفات (كل اسم في سطر — يمكنك اللصق مباشرة هنا)", value=default_names, height=130)
    titles_list = [l.strip() for l in names_text.splitlines() if l.strip()]
    st.caption(f"عدد الأسماء الجاهزة للتوليد: **{len(titles_list)}** اسم")

    artist_line_val = st.text_input("3. غناء الفنان", value="غناء : حسين الجسمي")

    # صف 6: الشعار الأصفر
    st.markdown('<div class="logo-bar">', unsafe_allow_html=True)
    lc1, lc2 = st.columns([1.2, 1])
    with lc1:
        logo_up = st.file_uploader("⭐ إضافة شعار (أسفل التصميم)", type=["png", "jpg", "jpeg", "webp"], key="logo_up")
    with lc2:
        logo_size_val = st.slider("حجم الشعار", 120, 900, 480)
    st.markdown('</div>', unsafe_allow_html=True)

# تجهيز مسارات الخطوط
main_font_file = get_main_bold_font()
sub_font_file = get_sub_elegant_font()
if custom_main_font:
    with open("/tmp/custom_main.ttf", "wb") as f:
        f.write(custom_main_font.getvalue())
    main_font_file = "/tmp/custom_main.ttf"
if custom_sub_font:
    with open("/tmp/custom_sub.ttf", "wb") as f:
        f.write(custom_sub_font.getvalue())
    sub_font_file = "/tmp/custom_sub.ttf"

# معالجة صورة الفنان والشعار
raw_artist = None
if artist_file is not None:
    with st.spinner("⏳ جاري عزل صورة الفنان وتوضيحها..."):
        raw_artist = isolate_artist_cached(artist_file.getvalue())

logo_rgba = Image.open(logo_up).convert("RGBA") if logo_up is not None else None

# --- لوحة المعاينة التفاعلية باللمس ---
with col_preview:
    st.markdown('<div class="panel-header">👁️ معاينة الغلاف (المس واسحب لتحريك الصورة أو النص)</div>', unsafe_allow_html=True)
    if raw_artist is None:
        st.info("ارفع صورة الفنان من الأعلى لمعاينة الغلاف الطولي والتحكم به باللمس.")
    else:
        touch_target = st.radio(
            "اختر العنصر لتحريكه باللمس على الصورة:",
            ["🧑 تحريك صورة الفنان", "✍️ تحريك كتلة النصوص"],
            horizontal=True
        )
        sample_title = titles_list[0] if titles_list else "نجمة سهيل"
        preview_img = compose_vertical_cover(
            raw_artist, logo_rgba, st.session_state.theme_idx, st.session_state.bg_seed,
            st.session_state.custom_bg_bytes, top_word_val, sample_title, artist_line_val,
            size_val, cut_val, st.session_state.art_x, st.session_state.art_y,
            st.session_state.txt_x, st.session_state.txt_y, logo_size_val, picked_color,
            main_font_file, sub_font_file
        )

        # عرض الصورة في لوحة لمس تفاعلية للجوال
        buf_prev = BytesIO()
        preview_img.resize((360, 640), Image.Resampling.LANCZOS).save(buf_prev, format="JPEG", quality=85)
        b64_img = base64.b64encode(buf_prev.getvalue()).decode()

        touch_html = f"""
        <div style="display:flex; flex-direction:column; align-items:center; user-select:none;">
            <div id="touchBox" style="position:relative; width:270px; height:480px; border:2px solid #334155; border-radius:10px; overflow:hidden; touch-action:none; cursor:grab; box-shadow:0 4px 12px rgba(0,0,0,0.2);">
                <img src="data:image/jpeg;base64,{b64_img}" style="width:100%; height:100%; pointer-events:none; display:block;" />
                <div id="crosshair" style="position:absolute; width:18px; height:18px; border:2px solid #ef4444; background:rgba(239,68,68,0.3); border-radius:50%; transform:translate(-50%,-50%); display:none; pointer-events:none;"></div>
            </div>
            <div id="coordText" style="margin-top:6px; font-family:sans-serif; font-size:12px; color:#1e293b; font-weight:bold;">
                المس الصورة واسحب لتحديد الموضع
            </div>
        </div>
        <script>
        const box = document.getElementById('touchBox');
        const dot = document.getElementById('crosshair');
        const txt = document.getElementById('coordText');
        let dragging = false;

        function updatePos(clientX, clientY) {{
            const rect = box.getBoundingClientRect();
            let xPct = Math.round(((clientX - rect.left) / rect.width) * 100);
            let yPct = Math.round(((clientY - rect.top) / rect.height) * 100);
            xPct = Math.max(10, Math.min(90, xPct));
            yPct = Math.max(0, Math.min(90, yPct));
            dot.style.left = xPct + '%';
            dot.style.top = yPct + '%';
            dot.style.display = 'block';
            txt.innerText = 'الموضع: أفقي ' + xPct + '% | عمودي ' + yPct + '% (استخدم أشرطة الضبط لتثبيت الإحداثي الدقيق)';
        }}

        box.addEventListener('pointerdown', (e) => {{
            dragging = true;
            updatePos(e.clientX, e.clientY);
        }});
        box.addEventListener('pointermove', (e) => {{
            if (dragging) updatePos(e.clientX, e.clientY);
        }});
        window.addEventListener('pointerup', () => {{ dragging = false; }});
        </script>
        """
        components.html(touch_html, height=525)

# --- زر التوليد والتحميل ---
st.markdown("---")
if st.button("🚀 توليد وحفظ صورة طولية لكل زفة (الصور الطولية فقط 1080×1920)", type="primary", use_container_width=True):
    if raw_artist is None:
        st.warning("⚠️ يرجى رفع صورة الفنان أولاً!")
    elif not titles_list:
        st.warning("⚠️ يرجى كتابة أو لصق اسم زفة واحد على الأقل!")
    else:
        with st.spinner(f"⏳ جاري توليد {len(titles_list)} غلاف طولي بدقة عالية..."):
            zip_buffer = BytesIO()
            generated_images = []
            with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
                for idx, title in enumerate(titles_list):
                    t_idx = (st.session_state.theme_idx + idx) % len(THEMES)
                    seed_val = st.session_state.bg_seed + idx * 17
                    cover = compose_vertical_cover(
                        raw_artist, logo_rgba, t_idx, seed_val,
                        st.session_state.custom_bg_bytes, top_word_val, title, artist_line_val,
                        size_val, cut_val, st.session_state.art_x, st.session_state.art_y,
                        st.session_state.txt_x, st.session_state.txt_y, logo_size_val, picked_color,
                        main_font_file, sub_font_file
                    )
                    img_bytes = BytesIO()
                    cover.save(img_bytes, format="JPEG", quality=95)
                    safe_name = "".join(c for c in title if c.isalnum() or c in (" ", "-", "_")).strip() or f"zaffa_{idx+1}"
                    filename = f"{safe_name}_طولي_1080x1920.jpg"
                    zf.writestr(filename, img_bytes.getvalue())
                    generated_images.append((filename, img_bytes.getvalue()))

            st.success(f"🎉 تم توليد {len(generated_images)} غلاف طولي بنجاح!")
            st.download_button(
                label=f"📦 تحميل جميع الأغلفة ({len(generated_images)} صورة) في ملف ZIP واحد",
                data=zip_buffer.getvalue(),
                file_name="zaffa_covers_1080x1920.zip",
                mime="application/zip",
                use_container_width=True
            )

            st.subheader("🖼️ معاينة وتحميل الصور الفردية:")
            cols = st.columns(3)
            for i, (fname, fbytes) in enumerate(generated_images):
                with cols[i % 3]:
                    st.image(fbytes, caption=fname, use_container_width=True)
                    st.download_button(
                        label="⬇️ تحميل الصورة",
                        data=fbytes,
                        file_name=fname,
                        mime="image/jpeg",
                        key=f"dl_{i}",
                        use_container_width=True
                    )
