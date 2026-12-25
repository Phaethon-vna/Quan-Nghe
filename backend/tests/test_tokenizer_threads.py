import importlib
import threading

from app.services.nlp import word_tokenize


def test_first_use_from_many_threads():
    """Nhiều luồng cùng gọi khi model tách từ chưa nạp: từng lỗi 'NoneType' object has no attribute 'process'."""
    importlib.import_module("underthesea.pipeline.word_tokenize").word_tokenize_model = None  # như lúc vừa khởi động
    results, gate = [], threading.Barrier(6)

    def work():
        gate.wait()
        results.append(word_tokenize("phục vụ chậm"))

    threads = [threading.Thread(target=work) for _ in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results == [["phục vụ", "chậm"]] * 6
