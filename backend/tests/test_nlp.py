from app.services.nlp import analyze, analyze_batch


def test_mixed_review_split_by_aspect():
    r = analyze("Phở ngon nhưng phục vụ chậm, giá hơi cao")
    assert r["aspects"] == {"food": "positive", "service": "negative", "price": "negative"}
    assert r["sentiment"] == "negative"


def test_negation_and_teencode():
    assert analyze("đồ ăn ko ngon")["sentiment"] == "negative"
    assert analyze("giá không quá đắt")["sentiment"] == "positive"


def test_khong_gian_is_not_negation():
    assert analyze("Không gian đẹp, sạch sẽ")["aspects"] == {"ambience": "positive"}


def test_neutral_when_no_opinion():
    assert analyze("Tôi đến quán lúc 7 giờ")["sentiment"] == "neutral"


def test_rating_decides_when_text_has_no_lean():
    texts = ["Không còn gì để nói, luôn là điểm dừng chân lí tưởng"] * 4 + ["Phở ngon"]
    out = [r["sentiment"] for r in analyze_batch(texts, [5, 1, 3, None, 1])]
    assert out == ["positive", "negative", "neutral", "neutral", "positive"]  # nội dung đã rõ thì không xét số sao


def test_topic_filter_drops_off_topic_aspects():
    from app.services.nlp import about_store, on_topic_aspects

    guess = {"food": ("negative", 0.9)}  # PhoBERT gán Món ăn cho câu không nói về quán
    assert on_topic_aspects("Điện thoại này pin yếu quá", guess) == {}
    assert not about_store("Điện thoại này pin yếu quá")
    assert on_topic_aspects("Phở ngon nhưng phục vụ chậm", {"food": "positive", "service": "negative"}) == {"food": "positive", "service": "negative"}
    assert on_topic_aspects("Hột vịt lộn 12k một trứng", {"price": "neutral"}) == {"price": "neutral"}  # số tiền là dấu hiệu giá
    assert on_topic_aspects("giá hơi cao", {"price": "negative"}) == {"price": "negative"}  # dấu tổ hợp (NFD)
    assert about_store("Lần sau sẽ quay lại")
    # câu chỉ có lời khen chê gửi qua form của quán là nói về quán; thêm chủ đề khác thì không
    for text in ["Tệ", "Khá ổn", "Không có gì để chê", "Thôi khỏi", "Cho 5 sao", "Thanh toán chuyển khoản tiện lợi"]:
        assert about_store(text), text
    for text in ["Phim này hay tuyệt vời", "Hôm nay trời đẹp quá", "Kỳ thi khó quá", "Sao hôm nay mưa"]:
        assert not about_store(text), text


def test_complaint_phrases_only_name_real_problems():
    from app.services.nlp import complaint_phrases

    texts = ["Hôm trước đi một mình, phục vụ chậm", "Sáng nay đi với đồng nghiệp, phục vụ chậm, nước dùng đậm đà",
             "Hôm trước đi một mình, giá hơi cao, thịt bò mềm", "Trưa nay đi với đồng nghiệp, giá hơi cao, nước dùng đậm đà, thịt bò mềm"]
    assert {p["phrase"]: p["count"] for p in complaint_phrases(texts)} == {"phục vụ chậm": 2, "giá hơi cao": 2}
    # cụm dài rõ nghĩa hơn được giữ thay cho từ chung chung
    rude = ["Nhân viên thái độ khó chịu", "Nhân viên thái độ khó chịu quá", "Thái độ khó chịu"]
    assert complaint_phrases(rude)[0]["phrase"] in ("nhân viên thái độ khó chịu", "thái độ khó chịu")


def test_complaint_clauses_point_at_the_problem():
    from app.services.nlp import complaint_clauses

    text = "Sáng thứ Bảy đi cùng gia đình, nhân viên lơ là khách, giá rẻ so với chất lượng, quán hơi ồn."
    assert complaint_clauses(text, "service") == ["nhân viên lơ là khách"]
    assert complaint_clauses(text, "ambience") == ["quán hơi ồn"]
    assert complaint_clauses(text, "price") == []  # vế về giá đang khen, không in đậm
    assert complaint_clauses("Phục vụ chậm, đợi lâu quá", "service") == ["Phục vụ chậm", "đợi lâu quá"]  # giữ nguyên chữ hoa của khách
    assert complaint_clauses("Trưa nay dẫn con đi ăn, thịt bò bị hôi", "food") == ["thịt bò bị hôi"]  # bỏ vế chỉ kể hoàn cảnh
    assert complaint_clauses("Phở hơi nhạt, trà đá dở", "food") == ["Phở hơi nhạt"]  # đồ uống không tính vào món ăn
