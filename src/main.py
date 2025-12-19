import tkinter as tk
from tkinter import filedialog, Scale, Label, Button, Frame, messagebox, Entry
from PIL import Image, ImageTk
import cv2
import numpy as np
import os
import tempfile
import threading
import time
import math
import subprocess  # Để mở thư mục trên Windows

# --- CẤU HÌNH ---
WINDOW_TITLE = "Smart ROI Image Compressor (DSP Project - Final)"
WINDOW_SIZE = "1200x750"
IMAGE_DISPLAY_SIZE = (500, 500)

class ROICompressionApp:
    def __init__(self, root):
        self.root = root
        self.root.title(WINDOW_TITLE)
        self.root.geometry(WINDOW_SIZE)

        # --- Biến lưu trữ ---
        self.source_image_path = None
        self.original_cv_image = None
        self.temp_processed_path = os.path.join(tempfile.gettempdir(), "temp_dsp_project.jpg")
        self.original_size_kb = 0
        self.faces_coords = [] 
        self.processing_time = 0

        # --- GIAO DIỆN (GUI) ---
        self.setup_ui()

    def setup_ui(self):
        # 1. KHUNG ĐIỀU KHIỂN (BÊN TRÁI)
        control_frame = Frame(self.root, width=320, bg="#f0f2f5", padx=15, pady=15, relief=tk.RIDGE, bd=2)
        control_frame.pack(side=tk.LEFT, fill=tk.Y)

        Label(control_frame, text="BẢNG ĐIỀU KHIỂN DSP", bg="#f0f2f5", font=("Segoe UI", 12, "bold"), fg="#1a73e8").pack(pady=(0, 20))

        # Chọn ảnh
        Button(control_frame, text="📂 1. Chọn Ảnh Gốc", command=self.select_image, bg="#1a73e8", fg="white", font=("Segoe UI", 10, "bold"), height=2, relief=tk.FLAT).pack(fill=tk.X, pady=(0, 15))

        # --- KHU VỰC 1: CHỈNH TAY ---
        lf_manual = tk.LabelFrame(control_frame, text="🛠️ Chỉnh Tay (Manual)", bg="#f0f2f5", padx=10, pady=10, font=("Segoe UI", 9, "bold"))
        lf_manual.pack(fill=tk.X, pady=(0, 15))

        Label(lf_manual, text="Độ mờ nền (Low-pass Filter):", bg="#f0f2f5").pack(anchor=tk.W)
        self.blur_slider = Scale(lf_manual, from_=1, to=151, orient=tk.HORIZONTAL, bg="#f0f2f5", command=lambda x: self.force_odd(x))
        self.blur_slider.set(51)
        self.blur_slider.pack(fill=tk.X)

        Label(lf_manual, text="Chất lượng JPEG (Quantization):", bg="#f0f2f5").pack(anchor=tk.W)
        self.quality_slider = Scale(lf_manual, from_=1, to=100, orient=tk.HORIZONTAL, bg="#f0f2f5")
        self.quality_slider.set(90)
        self.quality_slider.pack(fill=tk.X)

        self.btn_manual = Button(lf_manual, text="▶ Chạy Xử Lý", command=self.process_manual, state=tk.DISABLED, bg="#34a853", fg="white", font=("Segoe UI", 9, "bold"))
        self.btn_manual.pack(fill=tk.X, pady=5)

        # --- KHU VỰC 2: TỰ ĐỘNG (OPTIMIZATION) ---
        lf_auto = tk.LabelFrame(control_frame, text="🤖 Tự Động Tối Ưu (Auto)", bg="#fff3e0", padx=10, pady=10, font=("Segoe UI", 9, "bold"))
        lf_auto.pack(fill=tk.X, pady=(0, 15))

        Label(lf_auto, text="Mục tiêu dung lượng (KB):", bg="#fff3e0").pack(anchor=tk.W)
        self.entry_target = Entry(lf_auto, font=("Segoe UI", 11))
        self.entry_target.insert(0, "20")
        self.entry_target.pack(fill=tk.X, pady=5)

        self.btn_auto = Button(lf_auto, text="⚡ Tìm Tham Số Tối Ưu", command=self.start_auto_optimization, state=tk.DISABLED, bg="#fbbc05", fg="black", font=("Segoe UI", 9, "bold"))
        self.btn_auto.pack(fill=tk.X, pady=5)
        self.status_label = Label(lf_auto, text="Sẵn sàng", bg="#fff3e0", fg="#555", font=("Segoe UI", 8, "italic"))
        self.status_label.pack()

        # --- NÚT LƯU ---
        self.btn_save = Button(control_frame, text="💾 Lưu Ảnh Kết Quả", command=self.save_image, state=tk.DISABLED, bg="#ea4335", fg="white", font=("Segoe UI", 10, "bold"), height=2)
        self.btn_save.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Nút mở thư mục
        Button(control_frame, text="📂 Mở thư mục chứa file tạm", command=self.open_temp_folder, bg="#ddd", relief=tk.FLAT).pack(side=tk.BOTTOM, fill=tk.X, pady=5)

        # --- BẢNG THÔNG SỐ KỸ THUẬT (METRICS) ---
        self.metrics_label = Label(control_frame, text="[Chưa có dữ liệu]", bg="#e0e0e0", justify=tk.LEFT, padx=10, pady=10, font=("Consolas", 9))
        self.metrics_label.pack(side=tk.BOTTOM, fill=tk.X, pady=(0, 10))

        # 2. KHUNG HIỂN THỊ ẢNH (BÊN PHẢI)
        display_frame = Frame(self.root, bg="white")
        display_frame.pack(side=tk.RIGHT, expand=True, fill=tk.BOTH)

        # Panel trái
        f1 = Frame(display_frame, bg="#f9f9f9", bd=1, relief=tk.SOLID)
        f1.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=10, pady=10)
        Label(f1, text="ẢNH GỐC (Original)", bg="#f9f9f9", font=("Segoe UI", 10, "bold")).pack(pady=5)
        self.panel_original = Label(f1, bg="#eee")
        self.panel_original.pack(expand=True, fill=tk.BOTH)

        # Panel phải
        f2 = Frame(display_frame, bg="#f9f9f9", bd=1, relief=tk.SOLID)
        f2.pack(side=tk.RIGHT, expand=True, fill=tk.BOTH, padx=10, pady=10)
        Label(f2, text="KẾT QUẢ (Processed)", bg="#f9f9f9", font=("Segoe UI", 10, "bold")).pack(pady=5)
        self.panel_processed = Label(f2, bg="#eee")
        self.panel_processed.pack(expand=True, fill=tk.BOTH)

    # --- LOGIC XỬ LÝ (BACKEND) ---
    def force_odd(self, val):
        """Đảm bảo slider độ mờ luôn là số lẻ (yêu cầu của GaussianBlur)"""
        v = int(val)
        if v % 2 == 0:
            self.blur_slider.set(v + 1)

    def select_image(self):
        path = filedialog.askopenfilename(filetypes=[("Image files", "*.jpg *.png *.jpeg")])
        if path:
            self.source_image_path = path
            self.original_cv_image = cv2.imread(path)
            if self.original_cv_image is None: return
            
            self.original_size_kb = os.path.getsize(path) / 1024
            
            # Hiển thị ảnh gốc
            self.show_image(self.original_cv_image, self.panel_original)
            
            # Detect face 1 lần duy nhất để tối ưu tốc độ
            self.detect_faces()
            
            # Reset UI
            self.btn_manual.config(state=tk.NORMAL)
            self.btn_auto.config(state=tk.NORMAL)
            self.panel_processed.config(image='')
            self.update_metrics(None, 0, 0, 0, 0)

    def detect_faces(self):
        gray = cv2.cvtColor(self.original_cv_image, cv2.COLOR_BGR2GRAY)
        # Load Haar Cascade
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        face_cascade = cv2.CascadeClassifier(cascade_path)
        self.faces_coords = face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(30, 30))
        print(f"Detected {len(self.faces_coords)} faces.")

    def calculate_psnr(self, img1, img2):
        """Tính chỉ số PSNR (Peak Signal-to-Noise Ratio)"""
        mse = np.mean((img1 - img2) ** 2)
        if mse == 0: return 100.0
        return 20 * math.log10(255.0 / math.sqrt(mse))

    def process_core(self, blur_val, quality_val):
        """Hàm xử lý lõi: Blur -> Paste Face -> Encode"""
        if blur_val % 2 == 0: blur_val += 1
        
        start_time = time.time() # Bấm giờ
        
        img = self.original_cv_image.copy()
        
        # 1. Spatial Filtering (Lọc không gian) - Làm mờ nền
        blurred_bg = cv2.GaussianBlur(img, (blur_val, blur_val), 0)
        final_img = blurred_bg.copy()

        # 2. ROI Preservation (Bảo toàn vùng quan trọng)
        for (x, y, w, h) in self.faces_coords:
            final_img[y:y+h, x:x+w] = img[y:y+h, x:x+w]

        # 3. Encoding (Nén JPEG)
        # Lưu xuống đĩa để lấy size thật và tạo artifact nén
        cv2.imwrite(self.temp_processed_path, final_img, [int(cv2.IMWRITE_JPEG_QUALITY), quality_val])
        
        end_time = time.time() # Dừng bấm giờ
        self.processing_time = (end_time - start_time) * 1000 # ms
        
        return os.path.getsize(self.temp_processed_path) / 1024

    def analyze_quality(self):
        """Đọc lại ảnh nén và tính toán các chỉ số PSNR"""
        if not os.path.exists(self.temp_processed_path): return 0, 0

        # Đọc ảnh nén lên (Decoder)
        compressed_img = cv2.imread(self.temp_processed_path)
        
        # 1. Tính Global PSNR (Toàn ảnh)
        # Resize ảnh gốc nếu kích thước bị thay đổi (hiếm gặp nhưng an toàn)
        if self.original_cv_image.shape != compressed_img.shape:
             return 0, 0
             
        global_psnr = self.calculate_psnr(self.original_cv_image, compressed_img)

        # 2. Tính ROI PSNR (Chỉ vùng mặt)
        roi_psnrs = []
        for (x, y, w, h) in self.faces_coords:
            face_orig = self.original_cv_image[y:y+h, x:x+w]
            face_comp = compressed_img[y:y+h, x:x+w]
            roi_psnrs.append(self.calculate_psnr(face_orig, face_comp))
        
        avg_roi_psnr = sum(roi_psnrs)/len(roi_psnrs) if roi_psnrs else global_psnr
        
        return global_psnr, avg_roi_psnr

    def process_manual(self):
        b = self.blur_slider.get()
        q = self.quality_slider.get()
        
        size_kb = self.process_core(b, q)
        
        # Hiển thị và đo đạc
        self.show_result_and_metrics(size_kb)

    def start_auto_optimization(self):
        try:
            target = float(self.entry_target.get())
        except:
            messagebox.showerror("Lỗi", "Nhập số KB hợp lệ!")
            return
            
        self.status_label.config(text="Đang tối ưu hóa...", fg="blue")
        self.btn_auto.config(state=tk.DISABLED)
        threading.Thread(target=self.run_optimization_logic, args=(target,)).start()

    def run_optimization_logic(self, target_kb):
        # Thuật toán dò tìm tham số (Heuristic Search)
        best_blur = 1
        best_quality = 95
        found = False

        # Phase 1: Tăng độ mờ nền trước (Ưu tiên giữ Quality cao)
        for b in range(1, 151, 20): # Bước nhảy lớn cho nhanh
            s = self.process_core(b, best_quality)
            self.status_label.config(text=f"Thử Blur={b}, Q={best_quality} -> {s:.1f} KB")
            if s <= target_kb:
                best_blur = b
                found = True
                break
        
        # Phase 2: Nếu Blur max vẫn không đủ -> Giảm Quality
        if not found:
            best_blur = 151
            for q in range(90, 5, -5):
                s = self.process_core(best_blur, q)
                self.status_label.config(text=f"Thử Blur={best_blur}, Q={q} -> {s:.1f} KB")
                if s <= target_kb:
                    best_quality = q
                    found = True
                    break
        
        # Chạy lại lần cuối với tham số tìm được
        final_size = self.process_core(best_blur, best_quality)
        
        # Update UI (phải dùng after vì đang ở thread khác)
        self.root.after(0, lambda: self.finish_optimization(found, best_blur, best_quality, final_size))

    def finish_optimization(self, found, b, q, size):
        self.blur_slider.set(b)
        self.quality_slider.set(q)
        self.show_result_and_metrics(size)
        self.btn_auto.config(state=tk.NORMAL)
        
        if found:
            self.status_label.config(text="Đã tìm thấy tham số tối ưu!", fg="green")
        else:
            self.status_label.config(text="Đã giảm tối đa nhưng vẫn vượt target!", fg="red")

    def show_result_and_metrics(self, current_size_kb):
        # Hiển thị ảnh
        if os.path.exists(self.temp_processed_path):
            img = cv2.imread(self.temp_processed_path)
            self.show_image(img, self.panel_processed)
            self.btn_save.config(state=tk.NORMAL)
            
            # Tính toán chỉ số
            g_psnr, roi_psnr = self.analyze_quality()
            self.update_metrics(current_size_kb, g_psnr, roi_psnr, self.processing_time)

    def update_metrics(self, size_kb, g_psnr, roi_psnr, time_ms, faces=None):
        if size_kb is None:
            # Khi mới chọn ảnh, hiển thị dung lượng gốc luôn
            if self.original_size_kb > 0:
                 self.metrics_label.config(text=f"Ảnh gốc: {self.original_size_kb:.2f} KB\nSẵn sàng xử lý.")
            else:
                 self.metrics_label.config(text="Sẵn sàng xử lý.")
            return

        percent = (1 - size_kb/self.original_size_kb) * 100
        faces_count = len(self.faces_coords)
        
        # --- Cập nhật lại nội dung hiển thị ---
        text = f"--- KẾT QUẢ ĐO ĐẠC DSP ---\n"
        text += f"📦 Gốc: {self.original_size_kb:.2f} KB\n"   # <--- Đã thêm dòng này
        text += f"📉 Nén: {size_kb:.2f} KB (Giảm {percent:.1f}%)\n"
        text += f"⏱️ Thời gian xử lý: {time_ms:.0f} ms\n"
        text += f"--------------------------\n"
        text += f"📊 Global PSNR: {g_psnr:.2f} dB (Toàn ảnh)\n"
        text += f"💎 ROI PSNR:    {roi_psnr:.2f} dB (Vùng mặt)\n"
        text += f"👤 Số khuôn mặt: {faces_count}"
        
        self.metrics_label.config(text=text)
        
        self.metrics_label.config(text=text)

    def show_image(self, cv_img, panel):
        img_rgb = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
        img_pil = Image.fromarray(img_rgb)
        img_pil.thumbnail(IMAGE_DISPLAY_SIZE, Image.LANCZOS)
        img_tk = ImageTk.PhotoImage(img_pil)
        panel.config(image=img_tk)
        panel.image = img_tk

    def save_image(self):
        file_path = filedialog.asksaveasfilename(defaultextension=".jpg", filetypes=[("JPEG", "*.jpg")])
        if file_path and os.path.exists(self.temp_processed_path):
            import shutil
            shutil.copy2(self.temp_processed_path, file_path)
            messagebox.showinfo("Lưu thành công", f"Ảnh đã được lưu tại:\n{file_path}")

    def open_temp_folder(self):
        folder = tempfile.gettempdir()
        try:
            os.startfile(folder)
        except:
            subprocess.Popen(['explorer', folder])

if __name__ == "__main__":
    root = tk.Tk()
    app = ROICompressionApp(root)
    root.mainloop()