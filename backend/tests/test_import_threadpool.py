import inspect

from app.routers import reviews


def test_import_runs_off_the_event_loop():
    # đọc file và ghi DB đều chặn: để async thì cả server đứng trong lúc một quán nhập file lớn
    assert not inspect.iscoroutinefunction(reviews.import_reviews)
