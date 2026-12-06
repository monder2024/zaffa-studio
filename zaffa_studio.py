import tkinter as tk
from tkinter import filedialog, messagebox, colorchooser, scrolledtext
import os
import random
import threading
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageTk, ImageEnhance, ImageFilter
import arabic_reshaper
from bidi.algorithm import get_display

def format_arabic(text):
    reshaped = arabic_reshaper.reshape(str(text))
    return get_display(reshaped)

def get_main_bold_font():
    """خط عربي عريض وفخم لاسم الزفة الرئيسي (يبحث في مجلد المشروع أولاً ثم خطوط النظام)"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    bold_fonts = [
        os.path.join(base_dir, "Amiri-Bold.ttf"),
        os.path.join(base_dir, "Cairo-Bold.ttf"),
        os.path.join(base_dir, "Tajawal-Bold.ttf"),
        "Amiri-Bold.ttf",
        "Cairo-Bold.ttf",
        "C:/Windows/Fonts/tradbdo.ttf",     # Traditional Arabic Bold
        "C:/Windows/Fonts/simpbdo.ttf",     # Simplified Arabic Bold
        "C:/Windows/Fonts/arialbd.ttf",     # Arial Bold
        "C:/Windows/Fonts/tahomabd.ttf",    # Tahoma Bold
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    ]
    for f in bold_fonts:
        if os.path.exists(f):
            return f
    return None

def get_sub_elegant_font():
    """خط عربي ناعم وأنيق يدعم كافة الحروف العربية بوضوح (يبحث في مجلد المشروع أولاً ثم خطوط النظام)"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    sub_fonts = [
        os.path.join(base_dir, "Amiri-Regular.ttf"),
        os.path.join(base_dir, "Cairo-Regular.ttf"),
        os.path.join(base_dir, "Tajawal-Regular.ttf"),
        "Amiri-Regular.ttf",
        "Cairo-Regular.ttf",
        "C:/Windows/Fonts/trado.ttf",       # Traditional Arabic Regular
        "C:/Windows/Fonts/simpo.ttf",       # Simplified Arabic Regular
        "C:/Windows/Fonts/arial.ttf",       # Arial Regular
        "C:/Windows/Fonts/tahoma.ttf",      # Tahoma Regular
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    ]
    for f in sub_fonts:
        if os.path.exists(f):
            return f
    return None

def draw_music_note_icon(draw, x, y, size, color, stroke_color="#ffffff"):
    """رسم شعار الموسيقى (♪) بدقة عالية كشكل رسومي ليظهر دائماً بوضوح تام"""
    r = max(3, int(size * 0.22))
    stem_h = int(size * 0.85)
    stem_w = max(2, int(size * 0.11))
    
    # موضع رأس النوتة السفلي
    cx = x + r + 2
    cy = y + stem_h
    
    # 1. تحديد أبيض خارجي للشعار (Stroke)
    draw.ellipse([cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2], fill=stroke_color)
    draw.rectangle([cx + r - stem_w - 2, y - 2, cx + r + 2, cy + 2], fill=stroke_color)
    flag_pts_bg = [
        (cx + r - 2, y - 2),
        (cx + r + int(size * 0.42) + 2, y + int(size * 0.25)),
        (cx + r + int(size * 0.35) + 2, y + int(size * 0.42) + 2),
        (cx + r - 2, y + int(size * 0.18) + 2)
    ]
    draw.polygon(flag_pts_bg, fill=stroke_color)

    # 2. رسم شعار الموسيقى باللون الأساسي
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    draw.rectangle([cx + r - stem_w, y, cx + r, cy], fill=color)
    flag_pts = [
        (cx + r, y),
        (cx + r + int(size * 0.42), y + int(size * 0.25)),
        (cx + r + int(size * 0.35), y + int(size * 0.42)),
        (cx + r, y + int(size * 0.18))
    ]
    draw.polygon(flag_pts, fill=color)

def isolate_artist_raw(pil_img):
    from rembg import remove
    artist_rgba = remove(pil_img.convert("RGBA"))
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

def get_random_theme():
    themes = [
        ((252, 244, 246), (235, 200, 212), (225, 145, 170), (255, 255, 255), "#2c181e"),
        ((232, 246, 255), (185, 222, 248), (135, 195, 240), (255, 255, 255), "#0f2942"),
        ((244, 240, 252), (212, 198, 240), (165, 145, 215), (255, 255, 255), "#22163b"),
        ((248, 243, 236), (222, 202, 180), (175, 130, 95),  (255, 252, 245), "#291a0e"),
        ((238, 248, 245), (195, 228, 220), (130, 190, 175), (255, 255, 255), "#0d2e26"),
    ]
    return random.choice(themes)

def render_theme_background(width, height, theme):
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

raw_artist_rgba = None
logo_rgba = None
current_theme = get_random_theme()
custom_color_override = None
selected_font_path = get_main_bold_font()
sub_font_path = get_sub_elegant_font()
custom_bg_folder = None
current_custom_bg_path = None

def load_and_isolate_artist():
    path = filedialog.askopenfilename(title="اختر صورة الفنان", filetypes=[("ملفات الصور", "*.jpg *.jpeg *.png *.webp")])
    if not path: return
    status_lbl.config(text="⏳ جاري عزل صورة الفنان وتوضيحها...", fg="#2563eb")
    def worker():
        global raw_artist_rgba, current_theme
        try:
            raw_img = Image.open(path)
            raw_artist_rgba = isolate_artist_raw(raw_img)
            current_theme = get_random_theme()
            root.after(0, lambda: on_artist_ready(os.path.basename(path)))
        except Exception as e:
            err = str(e)
            root.after(0, lambda: messagebox.showerror("خطأ", f"حدث خطأ:\n{err}"))
    threading.Thread(target=worker, daemon=True).start()

def upload_logo():
    global logo_rgba
    path = filedialog.askopenfilename(title="اختر صورة الشعار (يفضل PNG شفاف)", filetypes=[("ملفات الصور", "*.png *.jpg *.jpeg *.webp")])
    if path:
        logo_rgba = Image.open(path).convert("RGBA")
        logo_btn.config(text=f"⭐ الشعار: {os.path.basename(path)[:14]}", bg="#059669", fg="white")
        status_lbl.config(text="✅ تم إضافة الشعار أسفل التصميم بنجاح!", fg="#059669")
        update_preview()

def on_artist_ready(filename):
    update_preview()
    status_lbl.config(text=f"✅ تم تجهيز ({filename})! حرك أشرطة الضبط للمعاينة.", fg="#10b981")

def change_background_style():
    global current_theme, custom_color_override, current_custom_bg_path
    if raw_artist_rgba is None:
        messagebox.showwarning("تنبيه", "ارفع صورة الفنان أولاً!")
        return
    custom_color_override = None
    if custom_bg_folder and os.path.isdir(custom_bg_folder):
        imgs = [os.path.join(custom_bg_folder, f) for f in os.listdir(custom_bg_folder) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))]
        if imgs:
            current_custom_bg_path = random.choice(imgs)
    current_theme = get_random_theme()
    update_preview()
    status_lbl.config(text="🎨 تم تغيير الخلفية إلى شكل جديد!", fg="#7c3aed")

def on_format_change():
    if format_var.get() == "horizontal":
        artist_x_slider.set(75)
        text_x_slider.set(33)
        pos_slider.set(42)
    else:
        artist_x_slider.set(50)
        text_x_slider.set(50)
        pos_slider.set(60)
    update_preview()

def select_custom_bg_folder():
    global custom_bg_folder
    folder = filedialog.askdirectory(title="اختر مجلد الخلفيات")
    if folder:
        custom_bg_folder = folder
        change_background_style()

def choose_font_file():
    global selected_font_path
    initial = os.path.dirname(os.path.abspath(__file__))
    if os.path.exists("C:/Windows/Fonts"):
        initial = "C:/Windows/Fonts"
    path = filedialog.askopenfilename(title="اختر خط اسم الزفة الرئيسي (العريض)", initialdir=initial, filetypes=[("ملفات الخطوط", "*.ttf *.otf")])
    if path:
        selected_font_path = path
        font_btn.config(text=f"🔤 العنوان: {os.path.basename(path)[:10]}")
        update_preview()

def choose_sub_font_file():
    global sub_font_path
    initial = os.path.dirname(os.path.abspath(__file__))
    if os.path.exists("C:/Windows/Fonts"):
        initial = "C:/Windows/Fonts"
    path = filedialog.askopenfilename(title="اختر خط (زفة) و(غناء الفنان)", initialdir=initial, filetypes=[("ملفات الخطوط", "*.ttf *.otf")])
    if path:
        sub_font_path = path
        sub_font_btn.config(text=f"✍️ الفرعي: {os.path.basename(path)[:10]}")
        update_preview()

def choose_text_color():
    global custom_color_override
    _, hex_color = colorchooser.askcolor(title="اختر لون النص")
    if hex_color:
        custom_color_override = hex_color
        color_btn.config(bg=custom_color_override)
        update_preview()

def build_background_for_size(w, h, theme, bg_file_path=None):
    if bg_file_path and os.path.exists(bg_file_path):
        bg = Image.open(bg_file_path).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
        return bg, "#1e293b"
    return render_theme_background(w, h, theme)

def compose_cover(w, h, theme, bg_file_path, top_word, zaffa_name, artist_line, ov_art_x=None, ov_txt_x=None, ov_txt_y=None):
    bg_img, txt_col = build_background_for_size(w, h, theme, bg_file_path)
    canvas = bg_img.copy().convert("RGBA")
    cut_val = cut_slider.get()
    is_horizontal = (w > h)
    art_x_pct = ov_art_x if ov_art_x is not None else artist_x_slider.get()
    if is_horizontal:
        processed_artist = prepare_artist_for_canvas(raw_artist_rgba, int(h * 0.92), cut_val)
        artist_y = int(h * 0.05)
    else:
        processed_artist = prepare_artist_for_canvas(raw_artist_rgba, int(h * 0.62), cut_val)
        artist_y = 25
    artist_x = int(w * (art_x_pct / 100.0)) - (processed_artist.width // 2)
    canvas.paste(processed_artist, (artist_x, artist_y), processed_artist)

    active_color = custom_color_override if custom_color_override else txt_col
    base_size = size_slider.get()
    txt_x_pct = ov_txt_x if ov_txt_x is not None else text_x_slider.get()
    txt_y_pct = ov_txt_y if ov_txt_y is not None else pos_slider.get()
    text_center_x = int(w * (txt_x_pct / 100.0))
    y_center = int(h * (txt_y_pct / 100.0))

    if logo_rgba is not None:
        target_logo_w = logo_size_slider.get()
        aspect_ratio = logo_rgba.height / logo_rgba.width
        target_logo_h = int(target_logo_w * aspect_ratio)
        resized_logo = logo_rgba.resize((target_logo_w, target_logo_h), Image.Resampling.LANCZOS)
        logo_x = (text_center_x - (target_logo_w // 2)) if is_horizontal else ((w - target_logo_w) // 2)
        logo_y = h - target_logo_h - (35 if is_horizontal else 50)
        canvas.paste(resized_logo, (logo_x, logo_y), resized_logo)

    final_rgb = canvas.convert("RGB")
    draw = ImageDraw.Draw(final_rgb)
    try:
        if selected_font_path and os.path.exists(selected_font_path):
            font_main = ImageFont.truetype(selected_font_path, int(base_size * 1.25))
        else:
            font_main = ImageFont.load_default(size=int(base_size * 1.25))
        
        if sub_font_path and os.path.exists(sub_font_path):
            font_top = ImageFont.truetype(sub_font_path, int(base_size * 0.44))
            font_sub = ImageFont.truetype(sub_font_path, int(base_size * 0.48))
        else:
            font_top = ImageFont.load_default(size=int(base_size * 0.44))
            font_sub = ImageFont.load_default(size=int(base_size * 0.48))
    except Exception:
        font_top = font_main = font_sub = ImageFont.load_default()

    # 1. اسم الزفة الرئيسي
    fmt_main = format_arabic(str(zaffa_name))
    mx1, my1, mx2, my2 = draw.textbbox((0, 0), fmt_main, font=font_main)
    main_w, main_h = mx2 - mx1, my2 - my1
    main_x = text_center_x - (main_w // 2)
    
    # 2. كلمة "زفة" مع رسم شعار الموسيقى قبلها (على يمينها في العربية) بوضوح تام
    if top_word.strip():
        clean_top = top_word.strip().replace("♪", "").strip()
        fmt_top = format_arabic(clean_top)
        tx1, ty1, tx2, ty2 = draw.textbbox((0, 0), fmt_top, font=font_top)
        top_w, top_h = tx2 - tx1, ty2 - ty1
        
        note_size = max(24, int(top_h * 0.90))
        top_x = text_center_x - (top_w // 2) + int(main_w * 0.12)
        top_y = y_center - top_h - 14
        
        # رسم الكلمة أولاً
        draw.text((top_x, top_y), fmt_top, font=font_top, fill=active_color, stroke_width=2, stroke_fill="#ffffff")
        # رسم شعار الموسيقى قبل الكلمة (على يمينها) مباشرة
        note_x = top_x + top_w + 10
        note_y = top_y + int((top_h - note_size) * 0.3)
        draw_music_note_icon(draw, note_x, note_y, note_size, active_color, "#ffffff")

    draw.text((main_x + 3, y_center + 4), fmt_main, font=font_main, fill="#cbd5e1")
    draw.text((main_x, y_center), fmt_main, font=font_main, fill=active_color, stroke_width=3, stroke_fill="#ffffff")

    # 3. نص "غناء : حسين الجسمي"
    if artist_line.strip():
        fmt_sub = format_arabic(artist_line.strip())
        sx1, sy1, sx2, sy2 = draw.textbbox((0, 0), fmt_sub, font=font_sub)
        sub_x = text_center_x - ((sx2 - sx1) // 2)
        sub_y = y_center + main_h + 55
        draw.text((sub_x, sub_y), fmt_sub, font=font_sub, fill=active_color, stroke_width=2, stroke_fill="#ffffff")

    return final_rgb

def update_names_count():
    """تحديث عداد الأسماء تلقائياً عند الكتابة أو اللصق"""
    lines = [l.strip() for l in names_box.get(1.0, tk.END).splitlines() if l.strip()]
    if "count_lbl" in globals():
        count_lbl.config(text=f"({len(lines)} اسم)")
    return lines

def update_preview(*args):
    lines = update_names_count()
    if raw_artist_rgba is None:
        return
    top_w = top_word_entry.get().strip()
    sample_title = lines[0] if lines else "نجمة سهيل"
    sub_text = artist_entry.get().strip()
    w, h = (1920, 1080) if format_var.get() == "horizontal" else (1080, 1920)
    full_img = compose_cover(w, h, current_theme, current_custom_bg_path, top_w, sample_title, sub_text)
    preview_w, preview_h = (340, 191) if w > h else (250, 444)
    resized_preview = full_img.resize((preview_w, preview_h), Image.Resampling.LANCZOS)
    tk_img = ImageTk.PhotoImage(resized_preview)
    preview_label.config(image=tk_img, text="", width=preview_w, height=preview_h)
    preview_label.image = tk_img

def generate_vertical_covers():
    if raw_artist_rgba is None:
        messagebox.showwarning("تنبيه", "يرجى اختيار صورة الفنان أولاً!")
        return
    titles = [l.strip() for l in names_box.get(1.0, tk.END).splitlines() if l.strip()]
    if not titles:
        messagebox.showwarning("تنبيه", "يرجى كتابة أو لصق اسم زفة واحد على الأقل!")
        return
    out_folder = filedialog.askdirectory(title="حدد المجلد ثم اضغط (Select Folder) لحفظ الصور")
    if not out_folder:
        return
    status_lbl.config(text="⏳ جاري توليد وحفظ الصور... يرجى الانتظار...", fg="#2563eb")
    root.update()
    try:
        top_w = top_word_entry.get().strip()
        sub_text = artist_entry.get().strip()
        is_curr_horiz = (format_var.get() == "horizontal")
        h_art_x = artist_x_slider.get() if is_curr_horiz else 75
        h_txt_x = text_x_slider.get() if is_curr_horiz else 33
        h_txt_y = pos_slider.get() if is_curr_horiz else 42
        v_art_x = artist_x_slider.get() if not is_curr_horiz else 50
        v_txt_x = text_x_slider.get() if not is_curr_horiz else 50
        v_txt_y = pos_slider.get() if not is_curr_horiz else 60
        bg_files = []
        if custom_bg_folder and os.path.isdir(custom_bg_folder):
            bg_files = [os.path.join(custom_bg_folder, f) for f in os.listdir(custom_bg_folder) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))]
        count = 0
        for title in titles:
            shared_theme = get_random_theme()
            shared_bg_file = random.choice(bg_files) if bg_files else None
            safe_name = "".join(c for c in title if c.isalnum() or c in (" ", "-", "_")).strip() or f"zaffa_{count+1}"
            img_vert = compose_cover(1080, 1920, shared_theme, shared_bg_file, top_w, title, sub_text, v_art_x, v_txt_x, v_txt_y)
            img_vert.save(os.path.join(out_folder, f"{safe_name}_طولي_1080x1920.jpg"), quality=95)
            count += 1
        change_background_style()
        status_lbl.config(text=f"🎉 تم حفظ {count} صورة بنجاح!", fg="#10b981")
        if os.name == "nt":
            os.startfile(out_folder)
        messagebox.showinfo("تم الحفظ", f"✅ تم حفظ {count} صورة بنجاح في:\n{out_folder}")
    except Exception as e:
        messagebox.showerror("خطأ", f"حدث خطأ:\n{e}")

# --- دوال اللصق السريع والاستيراد من ملف نصي ---
def paste_names_from_clipboard(event=None):
    """لصق الأسماء من الحافظة مباشرة وتنظيف الأسطر الفارغة"""
    try:
        clip_text = root.clipboard_get()
        clean_lines = [line.strip() for line in clip_text.splitlines() if line.strip()]
        if not clean_lines:
            messagebox.showwarning("تنبيه", "الحافظة فارغة أو لا تحتوي على نصوص صالحة!")
            return "break"
        if event is None:
            names_box.delete(1.0, tk.END)
        else:
            try:
                names_box.delete(tk.SEL_FIRST, tk.SEL_LAST)
            except tk.TclError:
                pass
        
        current_content = names_box.get(1.0, tk.END).strip()
        prefix = "\n" if (current_content and event is not None) else ""
        names_box.insert(tk.INSERT, prefix + "\n".join(clean_lines))
        update_preview()
        status_lbl.config(text=f"📋 تم لصق {len(clean_lines)} اسم بنجاح!", fg="#2563eb")
    except tk.TclError:
        messagebox.showwarning("تنبيه", "لا يوجد نص منسوخ في الحافظة حالياً!")
    return "break"

def import_names_from_txt():
    """استيراد قائمة الأسماء مباشرة من ملف نصي (.txt)"""
    path = filedialog.askopenfilename(
        title="اختر الملف النصي الذي يحتوي على الأسماء",
        filetypes=[("ملفات نصية", "*.txt"), ("جميع الملفات", "*.*")]
    )
    if not path:
        return
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            clean_lines = [line.strip() for line in f.read().splitlines() if line.strip()]
        if not clean_lines:
            messagebox.showwarning("تنبيه", "الملف النصي فارغ!")
            return
        names_box.delete(1.0, tk.END)
        names_box.insert(tk.END, "\n".join(clean_lines))
        update_preview()
        status_lbl.config(text=f"📂 تم استيراد {len(clean_lines)} اسم من الملف النصي!", fg="#059669")
    except Exception as e:
        messagebox.showerror("خطأ", f"تعذر قراءة الملف النصي:\n{e}")

def clear_names_box():
    """مسح جميع الأسماء من المربع"""
    names_box.delete(1.0, tk.END)
    update_preview()
    status_lbl.config(text="🗑️ تم مسح قائمة الأسماء.", fg="#64748b")

def show_context_menu(event):
    """إظهار قائمة الزر الأيمن للفأرة (لصق / نسخ / تحديد الكل / مسح)"""
    context_menu.tk_popup(event.x_root, event.y_root)

root = tk.Tk()
root.title("استوديو أغلفة اليوتيوب المتكامل")
root.geometry("980x780")
root.configure(bg="#f1f5f9")

tk.Label(root, text="🎬 استوديو أغلفة الزفات (تحكم يمين/يسار للصورة والنص + توليد عرضي وطولي معاً + شعار)", font=("Arial", 13, "bold"), bg="#0f172a", fg="white", pady=8).pack(fill=tk.X)
main_frame = tk.Frame(root, bg="#f1f5f9", padx=15, pady=8)
main_frame.pack(fill=tk.BOTH, expand=True)

left_panel = tk.Frame(main_frame, bg="#cbd5e1", width=360, bd=2, relief=tk.GROOVE)
left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 15))
tk.Label(left_panel, text="👁️ معاينة الغلاف المباشرة", font=("Arial", 10, "bold"), bg="#1e293b", fg="white", pady=5).pack(fill=tk.X)
preview_label = tk.Label(left_panel, text="ارفع صورة الفنان\nلمعاينة التعديلات هنا", font=("Arial", 11, "bold"), bg="#e2e8f0", fg="#475569", width=38, height=28)
preview_label.pack(expand=True, padx=10, pady=10)

right_panel = tk.Frame(main_frame, bg="#f1f5f9")
right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

format_bar = tk.Frame(right_panel, bg="#e2e8f0", pady=4, padx=8)
format_bar.pack(fill=tk.X, pady=(0, 5))
tk.Label(format_bar, text=":وضع المعاينة", font=("Arial", 10, "bold"), bg="#e2e8f0").pack(side=tk.RIGHT)
format_var = tk.StringVar(value="vertical")
tk.Radiobutton(format_bar, text="📱 طولي (1080×1920)", variable=format_var, value="vertical", font=("Arial", 9, "bold"), bg="#e2e8f0", command=on_format_change).pack(side=tk.RIGHT, padx=8)
tk.Radiobutton(format_bar, text="🖥️ عرضي (1920×1080)", variable=format_var, value="horizontal", font=("Arial", 9, "bold"), bg="#e2e8f0", command=on_format_change).pack(side=tk.RIGHT, padx=8)

img_btns = tk.Frame(right_panel, bg="#f1f5f9")
img_btns.pack(fill=tk.X, pady=3)
tk.Button(img_btns, text="🖼️ 1. رفع صورة الفنان", font=("Arial", 9, "bold"), bg="#2563eb", fg="white", padx=6, pady=4, command=load_and_isolate_artist).pack(side=tk.RIGHT, padx=(2, 0))
tk.Button(img_btns, text="🔄 خلفية", font=("Arial", 9, "bold"), bg="#7c3aed", fg="white", padx=6, pady=4, command=change_background_style).pack(side=tk.RIGHT, padx=2)
tk.Button(img_btns, text="📁 مجلد", font=("Arial", 9, "bold"), bg="#475569", fg="white", padx=6, pady=4, command=select_custom_bg_folder).pack(side=tk.RIGHT, padx=2)
font_btn = tk.Button(img_btns, text="🔤 خط العنوان", font=("Arial", 9, "bold"), bg="#334155", fg="white", padx=6, pady=4, command=choose_font_file)
font_btn.pack(side=tk.RIGHT, padx=2)
sub_font_btn = tk.Button(img_btns, text="✍️ خط الفنان", font=("Arial", 9, "bold"), bg="#4f46e5", fg="white", padx=6, pady=4, command=choose_sub_font_file)
sub_font_btn.pack(side=tk.RIGHT, padx=2)
color_btn = tk.Button(img_btns, text="🎨 لون", font=("Arial", 9, "bold"), bg="#1e293b", fg="white", padx=6, pady=4, command=choose_text_color)
color_btn.pack(side=tk.RIGHT, padx=2)

sliders_row1 = tk.Frame(right_panel, bg="#f1f5f9")
sliders_row1.pack(fill=tk.X, pady=2)
tk.Label(sliders_row1, text=":حجم الخط", font=("Arial", 8, "bold"), bg="#f1f5f9").pack(side=tk.RIGHT)
size_slider = tk.Scale(sliders_row1, from_=50, to=200, orient=tk.HORIZONTAL, bg="#f1f5f9", command=update_preview)
size_slider.set(115)
size_slider.pack(side=tk.RIGHT, padx=3, fill=tk.X, expand=True)

tk.Label(sliders_row1, text=":ارتفاع النص%", font=("Arial", 8, "bold"), bg="#f1f5f9").pack(side=tk.RIGHT)
pos_slider = tk.Scale(sliders_row1, from_=25, to=82, orient=tk.HORIZONTAL, bg="#f1f5f9", command=update_preview)
pos_slider.set(60)
pos_slider.pack(side=tk.RIGHT, padx=3, fill=tk.X, expand=True)

tk.Label(sliders_row1, text=":إظهار الصورة%", font=("Arial", 8, "bold"), bg="#f1f5f9", fg="#b91c1c").pack(side=tk.RIGHT)
cut_slider = tk.Scale(sliders_row1, from_=50, to=100, orient=tk.HORIZONTAL, bg="#f1f5f9", command=update_preview)
cut_slider.set(85)
cut_slider.pack(side=tk.RIGHT, padx=3, fill=tk.X, expand=True)

sliders_row2 = tk.Frame(right_panel, bg="#e2e8f0", pady=3, padx=5)
sliders_row2.pack(fill=tk.X, pady=3)
tk.Label(sliders_row2, text=":↔️ موقع الصورة", font=("Arial", 9, "bold"), bg="#e2e8f0", fg="#1d4ed8").pack(side=tk.RIGHT)
artist_x_slider = tk.Scale(sliders_row2, from_=10, to=90, orient=tk.HORIZONTAL, bg="#e2e8f0", command=update_preview)
artist_x_slider.set(50)
artist_x_slider.pack(side=tk.RIGHT, padx=6, fill=tk.X, expand=True)

tk.Label(sliders_row2, text=":↔️ موقع النص", font=("Arial", 9, "bold"), bg="#e2e8f0", fg="#047857").pack(side=tk.RIGHT)
text_x_slider = tk.Scale(sliders_row2, from_=10, to=90, orient=tk.HORIZONTAL, bg="#e2e8f0", command=update_preview)
text_x_slider.set(50)
text_x_slider.pack(side=tk.RIGHT, padx=6, fill=tk.X, expand=True)

row_box1 = tk.Frame(right_panel, bg="#f1f5f9")
row_box1.pack(fill=tk.X, pady=2)
top_word_entry = tk.Entry(row_box1, font=("Arial", 10), justify="right", bd=2, relief=tk.GROOVE)
top_word_entry.insert(0, "زفة")
top_word_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=2)
top_word_entry.bind("<KeyRelease>", update_preview)
tk.Label(row_box1, text=":1. النوع (زفة/شيلة)", font=("Arial", 9, "bold"), bg="#f1f5f9", width=18, anchor="e").pack(side=tk.RIGHT)

# --- شريط أدوات اللصق والاستيراد لمربع الأسماء ---
names_header = tk.Frame(right_panel, bg="#f1f5f9")
names_header.pack(fill=tk.X, pady=(4, 2))

tk.Label(names_header, text=":2. أسماء الزفات", font=("Arial", 9, "bold"), bg="#f1f5f9").pack(side=tk.RIGHT)
count_lbl = tk.Label(names_header, text="(3 اسم)", font=("Arial", 9, "bold"), bg="#f1f5f9", fg="#2563eb")
count_lbl.pack(side=tk.RIGHT, padx=4)

tk.Button(names_header, text="📋 لصق الأسماء", font=("Arial", 8, "bold"), bg="#2563eb", fg="white", padx=8, pady=2, cursor="hand2", command=paste_names_from_clipboard).pack(side=tk.LEFT, padx=(0, 3))
tk.Button(names_header, text="📂 استيراد ملف نصي", font=("Arial", 8, "bold"), bg="#059669", fg="white", padx=8, pady=2, cursor="hand2", command=import_names_from_txt).pack(side=tk.LEFT, padx=3)
tk.Button(names_header, text="🗑️ مسح", font=("Arial", 8, "bold"), bg="#dc2626", fg="white", padx=8, pady=2, cursor="hand2", command=clear_names_box).pack(side=tk.LEFT, padx=3)

# مربع النص مع محاذاة يمين ودعم كامل للصق
names_box = scrolledtext.ScrolledText(right_panel, font=("Arial", 11), height=5, bd=1, relief=tk.SOLID, undo=True)
names_box.tag_configure("right_align", justify="right")
names_box.insert(tk.END, "نجمة سهيل\nتشوم الشمس\nانتي غير", "right_align")
names_box.pack(fill=tk.BOTH, expand=True, pady=(0, 3))

# ربط اختصارات اللصق (Ctrl+V) والزر الأيمن وتحديث المعاينة
names_box.bind("<Control-v>", paste_names_from_clipboard)
names_box.bind("<Control-V>", paste_names_from_clipboard)
names_box.bind("<<Paste>>", lambda e: root.after(10, update_preview))
names_box.bind("<KeyRelease>", lambda e: (names_box.tag_add("right_align", "1.0", tk.END), update_preview()))

# قائمة الزر الأيمن للفأرة
context_menu = tk.Menu(root, tearoff=0)
context_menu.add_command(label="📋 لصق (Paste)", command=paste_names_from_clipboard)
context_menu.add_command(label="📄 نسخ (Copy)", command=lambda: names_box.event_generate("<<Copy>>"))
context_menu.add_command(label="🔲 تحديد الكل (Select All)", command=lambda: names_box.tag_add(tk.SEL, "1.0", tk.END))
context_menu.add_separator()
context_menu.add_command(label="🗑️ مسح الكل", command=clear_names_box)
names_box.bind("<Button-3>", show_context_menu)

row_box3 = tk.Frame(right_panel, bg="#f1f5f9")
row_box3.pack(fill=tk.X, pady=2)
artist_entry = tk.Entry(row_box3, font=("Arial", 10), justify="right", bd=2, relief=tk.GROOVE)
artist_entry.insert(0, "غناء : حسين الجسمي")
artist_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=2)
artist_entry.bind("<KeyRelease>", update_preview)
tk.Label(row_box3, text=":3. غناء الفنان", font=("Arial", 9, "bold"), bg="#f1f5f9", width=18, anchor="e").pack(side=tk.RIGHT)

row_box4 = tk.Frame(right_panel, bg="#fef3c7", pady=4, padx=6, bd=1, relief=tk.GROOVE)
row_box4.pack(fill=tk.X, pady=3)
logo_btn = tk.Button(row_box4, text="⭐ إضافة شعار (أسفل التصميم)", font=("Arial", 9, "bold"), bg="#d97706", fg="white", padx=12, pady=3, command=upload_logo)
logo_btn.pack(side=tk.RIGHT, padx=(6, 0))
tk.Label(row_box4, text=":حجم الشعار", font=("Arial", 9, "bold"), bg="#fef3c7", fg="#92400e").pack(side=tk.RIGHT, padx=(8, 2))
logo_size_slider = tk.Scale(row_box4, from_=120, to=1000, orient=tk.HORIZONTAL, bg="#fef3c7", highlightthickness=0, command=update_preview)
logo_size_slider.set(550)
logo_size_slider.pack(side=tk.LEFT, fill=tk.X, expand=True)

tk.Button(right_panel, text="🚀 توليد وحفظ صورة طولية لكل زفة (الصور الطولية فقط 1080×1920)", font=("Arial", 10, "bold"), bg="#10b981", fg="white", pady=8, command=generate_vertical_covers).pack(fill=tk.X, pady=(5, 0))
status_lbl = tk.Label(root, text="جاهز للعمل...", font=("Arial", 9, "bold"), bg="#e2e8f0", fg="#475569", pady=5)
status_lbl.pack(fill=tk.X)
root.mainloop()
