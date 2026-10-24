from __future__ import annotations

import base64
import os
from pathlib import Path
from typing import Any, Protocol

from openai import OpenAI
from pydantic import BaseModel, Field


class AssetRequest(BaseModel):
    player_id: str = Field(min_length=1)
    prompt: str = Field(min_length=1)
    event_id: str = Field(min_length=1)


class LiveEvent(BaseModel):
    event_id: str
    player_id: str
    asset_path: str
    moderation_status: str


class ImageGenerator(Protocol):
    def generate(self, *, model: str, prompt: str, size: str, response_format: str) -> Any: ...


class GameImageService:
    def __init__(self, output_dir: Path, generator: ImageGenerator | None = None) -> None:
        self.output_dir = output_dir
        self.generator = generator or OpenAI(
            base_url="https://api.infrai.cc/v1", api_key=os.environ["INFRAI_API_KEY"]
        ).images

    def submit(self, request: AssetRequest) -> LiveEvent:
        # OpenAI's images.generate method calls Infrai's images.generations endpoint.
        response = self.generator.generate(
            model="auto",
            prompt=request.prompt,
            size="1024x1024",
            response_format="b64_json",
        )
        encoded = response.data[0].b64_json
        path = self.output_dir / request.player_id / f"{request.event_id}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(base64.b64decode(encoded))
        return LiveEvent(
            event_id=request.event_id,
            player_id=request.player_id,
            asset_path=str(path),
            moderation_status="queued",
        )


def moderation_decision(event: LiveEvent, approved: bool) -> LiveEvent:
    status = "approved" if approved else "rejected"
    return event.model_copy(update={"moderation_status": status})


def main() -> None:
    request = AssetRequest(
        player_id=os.environ["PLAYER_ID"],
        prompt=os.environ["IMAGE_PROMPT"],
        event_id=os.environ["EVENT_ID"],
    )
    event = GameImageService(Path(os.environ.get("IMAGE_DIR", "./generated-images"))).submit(request)
    print(event.model_dump_json())


if __name__ == "__main__":
    main()
