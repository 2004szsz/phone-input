import base64

from app.config import MAX_IMAGE_BYTES
from app.server import handle_message
from app.storage import Storage


class FakeInjector:
    def __init__(self):
        self.pasted = []
        self.images = []

    def paste_text(self, content: str) -> None:
        self.pasted.append(content)

    def paste_image(self, path) -> None:
        self.images.append(path)

    def copy_image(self, path) -> None:
        self.paste_image(path)


def test_handle_text(tmp_path):
    storage = Storage(received_dir=tmp_path)
    inj = FakeInjector()
    events = []

    reply = handle_message(
        {"type": "text", "content": "你好"},
        storage,
        inj,
        on_history=lambda item, notice: events.append((item, notice)),
    )
    assert reply["type"] == "ok"
    assert inj.pasted == ["你好"]
    assert len(events) == 1


def test_handle_image(tmp_path):
    storage = Storage(received_dir=tmp_path)
    inj = FakeInjector()
    data = base64.b64encode(b"fake-image-bytes").decode()
    reply = handle_message(
        {"type": "image", "name": "a.png", "data": data},
        storage,
        inj,
    )
    assert reply["type"] == "ok"
    assert len(inj.images) == 1
    assert inj.images[0].exists()


def test_image_too_large(tmp_path):
    storage = Storage(received_dir=tmp_path)
    inj = FakeInjector()
    big = base64.b64encode(b"x" * (MAX_IMAGE_BYTES + 10)).decode()
    reply = handle_message({"type": "image", "name": "b.jpg", "data": big}, storage, inj)
    assert reply["type"] == "error"


def test_ping():
    reply = handle_message({"type": "ping"}, Storage(), FakeInjector())
    assert reply == {"type": "pong"}
