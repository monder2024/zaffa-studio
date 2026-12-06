import streamlit as st
from PIL import Image, ImageDraw, ImageFont
import requests
from io import BytesIO
import arabic_reshaper
from bidi.algorithm import get_display
import os

st.set_page_config(page_title="استوديو أغلفة الزفات", page_icon="🎬", layout="centered")

st.markdown("""
    <style>
    .stApp {
        direction: rtl;
        text-align: right;
    }
    h1 {
        text-align: center;
    }
    </style>
""", unsafe_allow_html=True)

st.title("🎬 استوديو أغلفة الزفات")

def fix_arabic(text):
    if not text:
        return ""
    reshaped_text = arabic_reshaper.reshape(text)
    return get_display(reshaped_text)

def load_font(font_path, size):
    if os.path.exists(font_path):
        return ImageFont.truetype(font_path, size=size)
    else:
        st.warning(f"⚠️ ملف الخط '{font_path}' غير موجود في المجلد الرئيسي! تأكد من رفعه.")
        return ImageFont.load_default()

def remove_bg_api(image_bytes, api_key):
    response = requests.post(
        'https://api.remove.bg/v1.0/removebg',
        files={'image_file': image_bytes},
        data={'size': 'auto'},
        headers={'X-Api-Key': api_key},
    )
    if response.status_code == 200:
        return Image.open(BytesIO(response.content)).convert("RGBA")
    else:
        st.error(f"خطأ في Remove.bg: {response.text}")
        return None

bg_method = st.radio(
    "طريقة عزل خلفية الفنان:",
    ["عزل تلقائي مجاني (عبر Remove.bg API)", "صورة مفرغة جاهزة (PNG شفاف)"]
)

api_key = ""
if bg_method == "عزل تلقائي مجاني (عبر Remove.bg API)":
    api_key = st.text_input("🔑 مفتاح Remove.bg API المجاني", type="password")

uploaded_file = st.file_uploader("🖼️ 1. رفع صورة الفنان", type=["jpg", "jpeg", "png", "webp"])

col1, col2 = st.columns(2)
with col1:
    aspect_ratio = st.radio("المقاس:", ["طولي (1080×1920)", "عرضي (1920×1080)"])
with col2:
    bg_color = st.color_picker("🎨 لون الخلفية الأساسي", "#E6E6FA")

with st.expander("⚙️ ضبط الأحجام والمواقع"):
    title_size = st.slider("حجم خط اسم الزفة", 40, 150, 95)
    sub_size = st.slider("حجم خط النوع واسم الفنان", 20, 80, 42)
    artist_scale = st.slider("حجم صورة الفنان (%)", 30, 120, 75)
    text_y_offset = st.slider("إزاحة النصوص عمودياً", -400, 400, 120)

track_type = st.text_input("1. النوع (زفة / شيلة)", value="زفة")
track_names = st.text_area("2. أسماء الزفات (كل اسم في سطر)", value="ادخلي عمري\nنجمة سهيل")
artist_name = st.text_input("3. غناء الفنان", value="غناء : حسين الجسمي")

if st.button("✨ تصميم الأغلفة", use_container_width=True):
    if not uploaded_file:
        st.warning("يرجى رفع صورة الفنان أولاً.")
    elif bg_method == "عزل تلقائي مجاني (عبر Remove.bg API)" and not api_key:
        st.warning("يرجى إدخال مفتاح API أو اختيار (صورة مفرغة جاهزة).")
    else:
        with st.spinner("جاري تجهيز التصاميم..."):
            if bg_method == "عزل تلقائي مجاني (عبر Remove.bg API)":
                artist_img = remove_bg_api(uploaded_file.getvalue(), api_key)
            else:
                artist_img = Image.open(uploaded_file).convert("RGBA")

            if artist_img:
                width, height = (1080, 1920) if "طولي" in aspect_ratio else (1920, 1080)

                font_title = load_font("Amiri-Bold.ttf", title_size)
                font_sub = load_font("Amiri-Regular.ttf", sub_size)

                names_list = [name.strip() for name in track_names.split("\n") if name.strip()]

                for idx, title in enumerate(names_list):
                    canvas = Image.new("RGBA", (width, height), bg_color)

                    scale_factor = (width * (artist_scale / 100.0)) / artist_img.width
                    new_w = int(artist_img.width * scale_factor)
                    new_h = int(artist_img.height * scale_factor)
                    resized_artist = artist_img.resize((new_w, new_h), Image.Resampling.LANCZOS)

                    alpha = resized_artist.split()[3]
                    fade_mask = Image.new("L", (new_w, new_h), 255)
                    fade_draw = ImageDraw.Draw(fade_mask)
                    fade_start = int(new_h * 0.65)
                    for y in range(fade_start, new_h):
                        opacity = int(255 * (1 - (y - fade_start) / (new_h - fade_start)))
                        fade_draw.line([(0, y), (new_w, y)], fill=opacity)
                    
                    combined_alpha = Image.composite(alpha, Image.new("L", (new_w, new_h), 0), fade_mask)
                    resized_artist.putalpha(combined_alpha)

                    artist_x = (width - new_w) // 2
                    artist_y = int(height * 0.08)
                    canvas.paste(resized_artist, (artist_x, artist_y), resized_artist)

                    draw = ImageDraw.Draw(canvas)
                    center_x = width // 2
                    base_y = (height // 2) + text_y_offset

                    fixed_type = fix_arabic(f"♪ {track_type}")
                    draw.text((center_x, base_y - title_size - 20), fixed_type, font=font_sub, fill="#222222", anchor="mm")

                    fixed_title = fix_arabic(title)
                    draw.text((center_x, base_y), fixed_title, font=font_title, fill="#111111", anchor="mm")

                    fixed_artist = fix_arabic(artist_name)
                    draw.text((center_x, base_y + title_size + 25), fixed_artist, font=font_sub, fill="#333333", anchor="mm")

                    final_img = canvas.convert("RGB")
                    st.image(final_img, caption=f"غلاف: {title}", use_container_width=True)

                    buf = BytesIO()
                    final_img.save(buf, format="PNG")
                    st.download_button(
                        label=f"⬇️ تحميل غلاف ({title})",
                        data=buf.getvalue(),
                        file_name=f"{title}.png",
                        mime="image/png",
                        key=f"dl_{idx}"
                    )
