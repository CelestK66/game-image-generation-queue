import base64
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from game_image_service import AssetRequest, GameImageService, moderation_decision


class FakeImages:
    def generate(self, **kwargs):
        assert kwargs["model"] == "auto"
        assert kwargs["response_format"] == "b64_json"
        return type("Response", (), {"data": [type("Image", (), {"b64_json": base64.b64encode(b"png").decode()})()]})()


def test_generated_asset_enters_moderation_queue(tmp_path: Path) -> None:
    event = GameImageService(tmp_path, FakeImages()).submit(
        AssetRequest(player_id="p-7", prompt="a cobalt arena banner", event_id="evt-9")
    )

    assert event.moderation_status == "queued"
    assert Path(event.asset_path).read_bytes() == b"png"
    assert moderation_decision(event, approved=True).moderation_status == "approved"
