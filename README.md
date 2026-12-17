# Rockbox Spotify-style theme

**[Tiếng Việt](#tiếng-việt)** · **[English](#english)**

![Preview](preview.png)

![Effects](preview-effects.gif)

---

## Tiếng Việt

Theme Rockbox cho **iPod Classic (320×240)** với giao diện lấy cảm hứng từ app Spotify.

### Tính năng

- **Now Playing**: ảnh bìa bo góc, tên bài / nghệ sĩ / album, thanh tiến trình, hàng nút shuffle · prev · play/pause · next · repeat. Shuffle và repeat sáng xanh khi bật.
- **Menu, duyệt file, cài đặt**: tiêu đề lớn, dòng chọn chữ xanh, thanh **mini player** ở dưới cùng.
- **Màn hình USB**: khi cắm iPod vào máy tính, logo USB mặc định của Rockbox được thay bằng biểu tượng laptop màu xanh kiểu Spotify Connect, chữ *Connected to computer* và thẻ *Don't unplug yet*.
- **Quick Screen và màn hình Pitch**: tiêu đề *Quick settings* / *Pitch*, bố cục đủ chỗ cho mọi mục.
- **Trạng thái**: góc phải hiện `+` khi đang sạc và *Locked* khi gạt nút Hold.
- **Hiệu ứng**:
  - nền gradient
  - sóng nhạc chuyển động khi đang phát
  - popup âm lượng khi chỉnh volume
  - dòng `Next: …` trong 15 giây cuối bài
  - nút tim sáng xanh khi bài đã được chấm điểm
  - lời chào *Good morning / afternoon / evening* ở menu chính
- **Font** [Plus Jakarta Sans](https://github.com/tokotype/PlusJakartaSans) (gần giống font của Spotify), khử răng cưa, **hỗ trợ đầy đủ tiếng Việt**.
- **4 bản màu**: `spotify` (xanh lá), `spotify-purple`, `spotify-blue`, `spotify-red`.

![Các bản màu](preview-colors.png)

![Màn hình USB và Quick Screen](preview-screens.png)

### Cài đặt

1. Tải [`rockbox-spotify-theme.zip`](rockbox-spotify-theme.zip) và giải nén vào **thư mục gốc** của iPod. Thư mục `.rockbox` trong zip sẽ gộp vào thư mục `.rockbox` có sẵn.
2. Trên iPod: **Settings → Theme Settings → Browse Theme Files** → chọn `spotify` (hoặc một bản màu khác).

Ảnh bìa: đặt `cover.jpg` trong thư mục album hoặc nhúng ảnh vào file nhạc. Dùng JPEG baseline, không dùng progressive.

### Tự build lại

Cần Python 3, [Pillow](https://pypi.org/project/pillow/) và [fontTools](https://pypi.org/project/fonttools/):

```sh
pip install pillow fonttools
python build_theme.py
```

Lệnh trên tạo lại thư mục `theme/`, các ảnh xem trước và file zip.

- `build_theme.py`: tạo bitmap, file `.wps` / `.sbs` / `.cfg` và ảnh xem trước. Màu, bố cục và cỡ chữ nằm ở phần đầu file.
- `rbfont.py`: chuyển TTF sang font `.fnt` của Rockbox (định dạng RB12, 4-bit khử răng cưa), và đọc ngược lại để kiểm tra.

### Ghi chú

- Theme được viết cho iPod Classic. Máy có màn hình khác cần chỉnh lại toạ độ trong `build_theme.py`.
- Theme này là dự án cá nhân, không liên quan và không được Spotify bảo trợ. "Spotify" là nhãn hiệu của Spotify AB.
- Font Plus Jakarta Sans dùng giấy phép SIL Open Font License 1.1, xem [`fonts_src/OFL.txt`](fonts_src/OFL.txt).

---

## English

A Rockbox theme for the **iPod Classic (320×240)** inspired by the Spotify app.

### Features

- **Now Playing**: rounded album art, title / artist / album, progress bar, and a shuffle · prev · play/pause · next · repeat row. Shuffle and repeat turn green when on.
- **Menus, file browser, settings**: large page titles, green text on the selected row, and a **mini player** bar at the bottom.
- **USB screen**: when the iPod is connected to a computer, Rockbox's own USB logo is replaced by a green Spotify Connect-style laptop, *Connected to computer* and a *Don't unplug yet* card.
- **Quick Screen and Pitch screen**: a *Quick settings* / *Pitch* title and a layout with room for every item.
- **Status**: the top-right corner shows `+` while charging and *Locked* when the Hold switch is on.
- **Effects**:
  - gradient backgrounds
  - animated equaliser bars while playing
  - volume popup while you change the volume
  - a `Next: …` line in the last 15 seconds of a track
  - a heart that turns green when the track has a rating
  - a *Good morning / afternoon / evening* greeting on the main menu
- **Font**: [Plus Jakarta Sans](https://github.com/tokotype/PlusJakartaSans), a close match to Spotify's typeface. It is anti-aliased and includes **full Vietnamese support**.
- **4 colour variants**: `spotify` (green), `spotify-purple`, `spotify-blue`, `spotify-red`.

![Colour variants](preview-colors.png)

![USB and Quick Screen](preview-screens.png)

### Installation

1. Download [`rockbox-spotify-theme.zip`](rockbox-spotify-theme.zip) and extract it to the **root** of your iPod. The `.rockbox` folder in the zip merges into your existing `.rockbox` folder.
2. On the iPod: **Settings → Theme Settings → Browse Theme Files** → pick `spotify` (or another colour variant).

Album art: put a `cover.jpg` in the album folder or embed the art in the music files. Use baseline JPEG, not progressive.

### Building from source

You need Python 3, [Pillow](https://pypi.org/project/pillow/) and [fontTools](https://pypi.org/project/fonttools/):

```sh
pip install pillow fonttools
python build_theme.py
```

This regenerates the `theme/` folder, the preview images and the zip.

- `build_theme.py`: generates the bitmaps, the `.wps` / `.sbs` / `.cfg` files and the previews. Colours, layout and font sizes are at the top of the file.
- `rbfont.py`: converts a TTF into a Rockbox `.fnt` font (RB12 format, 4-bit anti-aliased), and reads it back for verification.

### Notes

- The theme targets the iPod Classic. Other screen sizes need the coordinates in `build_theme.py` adjusted.
- This is an unofficial fan project, not affiliated with or endorsed by Spotify. "Spotify" is a trademark of Spotify AB.
- Plus Jakarta Sans is licensed under the SIL Open Font License 1.1, see [`fonts_src/OFL.txt`](fonts_src/OFL.txt).
