import os
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageEnhance, ImageOps, ImageTk


class HighContrastApp:

    def __init__(self, root):
        self.root = root
        self.root.title("Монохромный конвертер")
        self.root.geometry("950x650")
        self.root.configure(bg="#2b2b2b")

        self.original_image = None
        self.preview_base = None
        self.processed_image = None
        self.file_path = None

        self.setup_ui()

    def setup_ui(self):
        # Верхняя панель с кнопками
        top_frame = tk.Frame(self.root, bg="#1e1e1e", pady=10, padx=10)
        top_frame.pack(fill=tk.X)

        btn_style = {
            "bg": "#3c3f41",
            "fg": "white",
            "relief": tk.FLAT,
            "padx": 15,
            "pady": 5,
            "font": ("Arial", 10, "bold"),
        }

        tk.Button(
            top_frame, text="📂 Открыть фото", command=self.open_image, **btn_style
        ).pack(side=tk.LEFT, padx=5)
        tk.Button(
            top_frame,
            text="💾 Сохранить результат",
            command=self.save_image,
            **btn_style,
        ).pack(side=tk.LEFT, padx=5)

        # Основная область: слева настройки, справа картинка
        main_frame = tk.Frame(self.root, bg="#2b2b2b")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Панель настроек
        controls_frame = tk.Frame(
            main_frame, bg="#333333", width=260, padx=15, pady=15
        )
        controls_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        controls_frame.pack_propagate(False)

        tk.Label(
            controls_frame,
            text="Режим обработки:",
            bg="#333333",
            fg="white",
            font=("Arial", 10, "bold"),
        ).pack(anchor="w", pady=(0, 5))

        self.mode_var = tk.StringVar(value="binary")
        rb_style = {
            "bg": "#333333",
            "fg": "white",
            "selectcolor": "#1e1e1e",
            "activebackground": "#333333",
            "activeforeground": "white",
        }

        tk.Radiobutton(
            controls_frame,
            text="Бинарный (только Ч/Б)",
            variable=self.mode_var,
            value="binary",
            command=self.on_mode_change,
            **rb_style,
        ).pack(anchor="w")
        tk.Radiobutton(
            controls_frame,
            text="Сверхконтрастный серый",
            variable=self.mode_var,
            value="extreme_gray",
            command=self.on_mode_change,
            **rb_style,
        ).pack(anchor="w", pady=(0, 15))

        # Ползунок порога (для бинарного режима)
        self.thresh_label = tk.Label(
            controls_frame,
            text="Порог отсечения (128):",
            bg="#333333",
            fg="white",
        )
        self.thresh_label.pack(anchor="w")
        self.thresh_scale = tk.Scale(
            controls_frame,
            from_=0,
            to=255,
            orient=tk.HORIZONTAL,
            bg="#333333",
            fg="white",
            highlightthickness=0,
            command=self.update_preview,
        )
        self.thresh_scale.set(128)
        self.thresh_scale.pack(fill=tk.X, pady=(0, 15))

        # Ползунок контраста (для серого режима)
        self.contrast_label = tk.Label(
            controls_frame,
            text="Сила контраста (3.5):",
            bg="#333333",
            fg="gray",
        )
        self.contrast_label.pack(anchor="w")
        self.contrast_scale = tk.Scale(
            controls_frame,
            from_=1.0,
            to=10.0,
            resolution=0.1,
            orient=tk.HORIZONTAL,
            bg="#333333",
            fg="gray",
            highlightthickness=0,
            state=tk.DISABLED,
            command=self.update_preview,
        )
        self.contrast_scale.set(3.5)
        self.contrast_scale.pack(fill=tk.X, pady=(0, 15))

        # Ползунок обрезки гистограммы (Autocontrast cutoff)
        tk.Label(
            controls_frame,
            text="Отсечение теней/светов (%):",
            bg="#333333",
            fg="white",
        ).pack(anchor="w")
        self.cutoff_scale = tk.Scale(
            controls_frame,
            from_=0,
            to=20,
            orient=tk.HORIZONTAL,
            bg="#333333",
            fg="white",
            highlightthickness=0,
            command=self.update_preview,
        )
        self.cutoff_scale.set(2)
        self.cutoff_scale.pack(fill=tk.X, pady=(0, 15))

        # Область предпросмотра изображения
        self.canvas_frame = tk.Frame(main_frame, bg="#1e1e1e")
        self.canvas_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self.image_label = tk.Label(
            self.canvas_frame,
            text="Нажмите «Открыть фото» для начала работы",
            bg="#1e1e1e",
            fg="#888888",
            font=("Arial", 12),
        )
        self.image_label.pack(expand=True)

    def on_mode_change(self):
        if self.mode_var.get() == "binary":
            self.thresh_scale.config(state=tk.NORMAL, fg="white")
            self.thresh_label.config(fg="white")
            self.contrast_scale.config(state=tk.DISABLED, fg="gray")
            self.contrast_label.config(fg="gray")
        else:
            self.thresh_scale.config(state=tk.DISABLED, fg="gray")
            self.thresh_label.config(fg="gray")
            self.contrast_scale.config(state=tk.NORMAL, fg="white")
            self.contrast_label.config(fg="white")
        self.update_preview()

    def open_image(self):
        path = filedialog.askopenfilename(
            filetypes=[
                ("Изображения", "*.jpg *.jpeg *.png *.bmp *.webp *.tiff")
            ]
        )
        if not path:
            return

        self.file_path = path
        self.original_image = Image.open(path)

        # Создаем уменьшенную копию для быстрого предпросмотра без тормозов
        preview = self.original_image.copy()
        preview.thumbnail((650, 550), Image.Resampling.LANCZOS)
        self.preview_base = preview

        self.update_preview()

    def process_image(self, img):
        # Переводим в оттенки серого
        gray = img.convert("L")

        # Автоконтраст
        cutoff = self.cutoff_scale.get()
        gray = ImageOps.autocontrast(gray, cutoff=cutoff)

        mode = self.mode_var.get()
        if mode == "binary":
            thresh = self.thresh_scale.get()
            self.thresh_label.config(text=f"Порог отсечения ({thresh}):")
            result = gray.point(lambda p: 255 if p > thresh else 0)
            return result.convert("1")
        else:
            factor = self.contrast_scale.get()
            self.contrast_label.config(text=f"Сила контраста ({factor}):")
            enhancer = ImageEnhance.Contrast(gray)
            return enhancer.enhance(factor)

    def update_preview(self, *args):
        if self.preview_base is None:
            return

        processed_preview = self.process_image(self.preview_base)
        # Для отображения в Tkinter переводим обратно в RGB/L
        tk_img = ImageTk.PhotoImage(processed_preview.convert("L"))

        self.image_label.config(image=tk_img, text="")
        self.image_label.image = tk_img

    def save_image(self):
        if self.original_image is None:
            messagebox.showwarning("Внимание", "Сначала откройте изображение!")
            return

        default_ext = ".png" if self.mode_var.get() == "binary" else ".jpg"
        base_name = os.path.splitext(os.path.basename(self.file_path))[0]

        save_path = filedialog.asksaveasfilename(
            initialfile=f"{base_name}_mono{default_ext}",
            defaultextension=default_ext,
            filetypes=[
                ("PNG (рекомендуется)", "*.png"),
                ("JPEG", "*.jpg"),
                ("BMP", "*.bmp"),
            ],
        )

        if save_path:
            # Обрабатываем оригинал в полном разрешении перед сохранением
            final_img = self.process_image(self.original_image)
            final_img.save(save_path)
            messagebox.showinfo(
                "Готово", f"Изображение успешно сохранено:\n{save_path}"
            )


if __name__ == "__main__":
    root = tk.Tk()
    app = HighContrastApp(root)
    root.mainloop()
