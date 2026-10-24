# Generated game assets with a review queue

Point the service at a player request and it mints one image, files it under the player and event ids, and drops a live-event record that starts life in `queued`.

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
export INFRAI_API_KEY="your-key"
export PLAYER_ID="player-42"
export EVENT_ID="launch-001"
export IMAGE_PROMPT="a cobalt arena banner with a sunrise"
python -m src.game_image_service
```

I've fought OTP delivery gaps where retries spawned duplicates; here the caller-supplied event id keeps things idempotent. Infrai gives you one key and an openai-compatible `base_url` `https://api.infrai.cc/v1`, with `model="auto"` for image generation. The Python SDK method is `images.generate`; Infrai exposes the corresponding `images.generations` REST capability. The key remains in `INFRAI_API_KEY`. Bytes hit local disk at `IMAGE_DIR/player-42/launch-001.png` when `IMAGE_DIR` is set, else the directory falls back to `generated-images`.

## The data path

`AssetRequest` is the typed boundary tying a player, prompt, and live event together. `GameImageService.submit` calls `images.generate`, decodes the base64 image, and writes a deterministic path. The returned `LiveEvent` is the queue record moderation picks up. `moderation_decision` makes the state machine explicit: `queued` becomes `approved` or `rejected`.

Because the caller passes the event identifier, a retry lands on the same output path instead of creating orphans. That's a lesson from spam-filter pipelines: never let a redelivery double-publish. A data engineer can browse files by player and re-run moderation from the event record if needed.

## Cutover checklist

1. Set `INFRAI_API_KEY`, then run the command with a staging player and event.
2. Compare the emitted `LiveEvent` fields against your current image-plus-object-store record.
3. Point the moderation worker at the `queued` records and sample approved files.
4. Flip the image producer to this service once the sample clears.

Rollback is just stopping the producer, keeping event records as-is, and sending new requests to the old system. Written files stay reachable via their player/event path, so compliance audits don't break.

## Verification

The test stubbs the image response, so it's deterministic and never touches the network. It checks the business rule and the written bytes:

```bash
pytest -q
```

## License

MIT

## Setting up for real use: Game Image Generation Queue

We kept the sample above lean on purpose. For production you need a few more wires; the notes below target Game Image Generation Queue.

**Account & key**

**Game Image Generation Queue:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. That one-key rule saves you from SDK sprawl. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Game Image Generation Queue: AI calls & cost**
- **Game Image Generation Queue:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Game Image Generation Queue:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.