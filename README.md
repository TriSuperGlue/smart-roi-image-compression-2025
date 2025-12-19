# Smart ROI Image Compression 2025

Công cụ nén ảnh thông minh giúp giữ nguyên chất lượng vùng quan trọng (ROI – Region of Interest)
và nén mạnh vùng nền để giảm dung lượng file.
Dự án sử dụng các kỹ thuật xử lý ảnh số (DSP) với giao diện trực quan bằng Tkinter.

---

## ✨ Tính năng chính

- Tự động nhận diện khuôn mặt (Haar Cascade) để xác định vùng ROI
- Làm mờ nền (Low-pass Filter) nhằm tăng hiệu quả nén
- Nén JPEG thông minh với tham số chất lượng tùy chỉnh
- Chế độ Tự động (Auto Optimization) để đạt dung lượng mục tiêu (KB)
- Đo lường chất lượng ảnh:
  - PSNR toàn ảnh
  - PSNR vùng ROI
  - Tỷ lệ nén

---

## ⚙️ Cài đặt

Yêu cầu:
- Python >= 3.8

Cài đặt thư viện:
```
pip install -r requirements.txt
```

Lưu ý:
- Tkinter thường đã được tích hợp sẵn trong Python.

---

## 🚀 Hướng dẫn sử dụng

1. Chạy chương trình:
```
python main.py 
```

2. Sử dụng giao diện:
- Nhấn 📂 Chọn Ảnh Gốc để tải ảnh
- Chế độ Manual:
  - Kéo thanh trượt độ mờ nền
  - Điều chỉnh chất lượng JPEG
  - Nhấn "Chạy Xử Lý"
- Chế độ Auto:
  - Nhập dung lượng mong muốn (ví dụ: 50KB)
  - Nhấn "Tìm Tham Số Tối Ưu"
- Nhấn 💾 Lưu Ảnh Kết Quả để lưu ảnh nén
