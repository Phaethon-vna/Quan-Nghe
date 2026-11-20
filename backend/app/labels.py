"""Tên tiếng Việt hiển thị cho chủ quán (Excel, email, prompt AI). Frontend có bản tương ứng trong lib/labels.ts."""

SENTIMENT_VI = {"positive": "Tích cực", "neutral": "Trung lập", "negative": "Tiêu cực"}
SPAM_VI = {"duplicate": "Trùng lặp", "burst": "Gửi dồn dập", "gibberish": "Nội dung vô nghĩa",
           "rating_mismatch": "Số sao ngược nội dung"}
STATUS_VI = {"doing": "Đang xử lý", "done": "Đã xử lý"}
SOURCE_VI = {"google": "Google Maps", "qr": "QR tại quán", "csv": "Import file", "manual": "Nhập tay"}
ASPECT_VI = {"food": "Món ăn", "drink": "Đồ uống", "service": "Phục vụ", "price": "Giá cả",
             "ambience": "Không gian", "location": "Vị trí"}

# Ô "Chọn nhanh" trên form góp ý QR, theo thứ tự hiện trên form:
# (mã, khía cạnh, cảm xúc, chữ trên ô, cụm ghép vào nội dung để phân tích, AI và báo cáo đọc được)
QUICK_TAGS = [
    ("food_good", "food", "positive", "Ngon", "món ăn ngon"),
    ("food_bad", "food", "negative", "Chưa ngon", "món ăn chưa ngon"),
    ("drink_good", "drink", "positive", "Ngon", "đồ uống ngon"),
    ("drink_bad", "drink", "negative", "Chưa ngon", "đồ uống chưa ngon"),
    ("service_good", "service", "positive", "Nhanh, nhiệt tình", "phục vụ nhanh và nhiệt tình"),
    ("service_bad", "service", "negative", "Chậm", "phục vụ chậm"),
    ("price_good", "price", "positive", "Hợp lý", "giá hợp lý"),
    ("price_bad", "price", "negative", "Hơi cao", "giá hơi cao"),
    ("ambience_good", "ambience", "positive", "Sạch, thoáng", "quán sạch sẽ và thoáng mát"),
    ("ambience_bad", "ambience", "negative", "Ồn, chật, chưa sạch", "không gian chưa thoải mái"),
    ("location_good", "location", "positive", "Dễ tìm", "quán dễ tìm"),
    ("location_bad", "location", "negative", "Khó tìm, khó để xe", "quán khó tìm và khó để xe"),
]
QUICK_TAG_BY_ID = {t[0]: t for t in QUICK_TAGS}
