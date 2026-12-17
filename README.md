# Rockbox Spotify-style theme

Theme Rockbox cho **iPod Classic (320×240)** với giao diện lấy cảm hứng từ app Spotify.

![Preview](preview.png)

![Effects](preview-effects.gif)

## Tính năng

- **Now Playing**: ảnh bìa bo góc, tên bài / nghệ sĩ / album, thanh tiến trình, hàng nút shuffle · prev · play/pause · next · repeat (shuffle và repeat sáng xanh khi bật).
- **Menu, duyệt file, cài đặt**: tiêu đề lớn, dòng chọn chữ xanh, thanh **mini player** ở dưới cùng.
- **Hiệu ứng**:
  - nền gradient
  - sóng nhạc chuyển động khi đang phát
  - popup âm lượng khi chỉnh volume
  - dòng `Next: …` trong 15 giây cuối bài
  - nút tim sáng xanh khi bài đã được chấm điểm
  - lời chào *Good morning / afternoon / evening* ở menu chính
- **Font** [Plus Jakarta Sans](https://github.com/tokotype/PlusJakartaSans) (gần giống font của Spotify), khử răng cưa, **hỗ trợ đầy đủ tiếng Việt**.
- **4 bản màu**: `spotify` (xanh lá), `spotify-purple`, `spotify-blue`, `spotify-red`.

![Colour variants](preview-colors.png)

## Cài đặt

1. Tải [`rockbox-spotify-theme.zip`](rockbox-spotify-theme.zip) và giải nén vào **thư mục gốc** của iPod (thư mục `.rockbox` trong zip sẽ gộp vào thư mục `.rockbox` có sẵn).
2. Trên iPod: **Settings → Theme Settings → Browse Theme Files** → chọn `spotify` (hoặc một bản màu khác).

Ảnh bìa: đặt `cover.jpg` trong thư mục album hoặc nhúng ảnh vào file nhạc (dùng JPEG baseline, không dùng progressive).

## Tự build lại

Cần Python 3, [Pillow](https://pypi.org/project/pillow/) và [fontTools](https://pypi.org/project/fonttools/):

```sh
pip install pillow fonttools
python build_theme.py
```

Lệnh trên tạo lại thư mục `theme/`, các ảnh xem trước và file zip.

- `build_theme.py`: tạo bitmap, file `.wps` / `.sbs` / `.cfg` và ảnh xem trước. Màu, bố cục và cỡ chữ nằm ở phần đầu file.
- `rbfont.py`: chuyển TTF sang font `.fnt` của Rockbox (định dạng RB12, 4-bit khử răng cưa), và đọc ngược lại để kiểm tra.

## Ghi chú

- Theme được viết cho iPod Classic. Máy có màn hình khác cần chỉnh lại toạ độ trong `build_theme.py`.
- Theme này là dự án cá nhân, không liên quan và không được Spotify bảo trợ. "Spotify" là nhãn hiệu của Spotify AB.
- Font Plus Jakarta Sans dùng giấy phép SIL Open Font License 1.1, xem [`fonts_src/OFL.txt`](fonts_src/OFL.txt).
