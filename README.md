# MAI — kho lưu trữ vật thể

Một khung 16:10, mỗi đồ vật là một lối vào câu chuyện. Vật phẩm của Mai và Lucrezia nằm chung
một khung, không tách riêng.

## Cấu trúc

- `content/scene.json` — danh sách vật phẩm và vị trí trên khung: `x`, `y`, `w` tính bằng phần
  trăm khung, `rot` là độ xoay, `z` là thứ tự vẽ. Không có trường chiều cao; chiều cao đi theo
  tỉ lệ ảnh.
- `content/stories/<id>.vi.md` và `<id>.en.md` — chữ của từng vật, một tệp cho mỗi ngôn ngữ.
- `content/briefs/<id>.md` — ghi chú gốc của khách cho người vẽ. Không lên web.
- `assets/obj/<id>.svg` — hình tạm. Thay bằng ảnh thật cùng tên: `assets/obj/<id>.jpg` (hoặc
  `.png`, `.webp`, `.avif`). Bản dựng tự chọn ảnh thật trước, không phải sửa gì thêm.
- `scripts/ingest.py` và `scripts/make-objects.py` — sinh lại chữ và hình tạm.
- `scripts/translations.py` — bản dịch cho những vật còn thiếu ngôn ngữ. Sửa ở đây rồi chạy
  `python3 scripts/ingest.py` để ghi lại vào `content/stories/`.

## Thêm hoặc sửa một vật

1. Đặt ảnh vào `assets/obj/<id>.jpg`.
2. Viết `content/stories/<id>.vi.md` (và `.en.md` nếu có bản tiếng Anh). Phần đầu tệp cần
   `id`, `title`, `author`, `lang`.
3. Thêm vật vào `content/scene.json`.
4. `npm run build`.

Bản dựng sẽ dừng và báo lỗi nếu thiếu ảnh, thiếu chữ ở cả hai ngôn ngữ, trùng id, toạ độ ra
ngoài khung, hoặc có chữ mà không có vật.

## Ngôn ngữ

Mỗi vật chỉ cần một ngôn ngữ. Khi người đọc chọn ngôn ngữ chưa có, họ vẫn thấy nội dung đang có
kèm một dòng báo. Muốn bỏ dòng báo đó thì thêm bản dịch còn thiếu.

## Chỉnh vị trí

Mở `/arrange`, kéo vật bằng chuột hoặc phím mũi tên, rồi Lưu lên GitHub. Cần mã GitHub
(quyền Contents: Read & Write) dán vào ô đầu tiên, mã chỉ lưu trong trình duyệt của máy đó.
Mỗi lần lưu là một lần commit, Cloudflare Pages tự dựng lại.
