from pathlib import Path

from app.storage import Storage


def test_add_text_and_history(tmp_path: Path):
    s = Storage(received_dir=tmp_path, history_limit=10)
    s.add_text("hello")
    s.add_text("世界")
    items = s.list_history()
    assert len(items) == 2
    assert items[0].content == "hello"
    assert items[1].content == "世界"
    assert items[0].kind == "text"


def test_save_image(tmp_path: Path):
    s = Storage(received_dir=tmp_path)
    item = s.save_image(b"\x89PNG\r\n", "demo/../my photo.png")
    assert item.path is not None
    assert item.path.exists()
    assert item.path.parent == tmp_path
    assert ".." not in item.path.name
    assert item.kind == "image"


def test_history_limit(tmp_path: Path):
    s = Storage(received_dir=tmp_path, history_limit=3)
    for i in range(5):
        s.add_text(str(i))
    items = s.list_history()
    assert [x.content for x in items] == ["2", "3", "4"]


def test_clear_all(tmp_path: Path):
    s = Storage(received_dir=tmp_path)
    s.add_text("keep-me-not")
    item = s.save_image(b"img-bytes", "a.png")
    assert item.path is not None and item.path.exists()
    (tmp_path / ".gitkeep").write_text("", encoding="utf-8")

    result = s.clear_all()
    assert s.list_history() == []
    assert not item.path.exists()
    assert (tmp_path / ".gitkeep").exists()
    assert result["deleted_files"] >= 1
    assert result["errors"] == 0
