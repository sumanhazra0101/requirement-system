"""Video adapter (ingestion-layer-spec.md §3, §5, §8.3): the sound track goes through the audio adapter's transcription
and gives `video_clip` blocks; key frames, at least every 10 s and on every scene change, become `image` blocks with
their OCR text, located by `frame_at` in the original video."""
import io

from reqagent.ingestion.adapters import audio
from reqagent.ingestion.adapters.image import OCR_MODEL, ocr
from reqagent.ingestion.schemas import AdapterResult, Block, FrameLocator, Media

VERSION = "1.0.0"
NAME = f"video@{VERSION}"
SCENE_CHANGE = 0.01  # share of a 128x72 grey thumbnail's pixels that changed by more than 32 levels


def key_frames(data: bytes, every: float) -> tuple[list[tuple[float, object]], float]:
    import av
    import numpy as np

    frames, last_t, last_thumb, duration = [], None, None, 0.0
    with av.open(io.BytesIO(data)) as c:
        stream = next((s for s in c.streams if s.type == "video"), None)
        if stream is None:
            return [], (c.duration or 0) / 1_000_000
        duration = float(stream.duration * stream.time_base) if stream.duration else (c.duration or 0) / 1_000_000
        for frame in c.decode(stream):
            t = float(frame.time or 0.0)
            img = frame.to_image()
            thumb = np.asarray(img.convert("L").resize((128, 72)), dtype="float32")
            changed = last_thumb is not None and float((np.abs(thumb - last_thumb) > 32).mean()) > SCENE_CHANGE
            if last_t is None or t - last_t >= every - 1e-6 or changed:
                frames.append((t, img))
                last_t = t
            last_thumb = thumb
    return frames, duration


def run(data: bytes, item, settings) -> AdapterResult:
    every = settings["transcription"]["keyframe_seconds"]
    frames, duration = key_frames(data, every)
    samples = audio.decode(data)
    if item.model_policy == "none":
        result = audio.not_transcribed(item, duration, "video")
        blocks, coverage, quality = result.blocks, result.coverage, result.quality
    else:
        blocks, coverage, quality = audio.speech_blocks(data, samples, item, settings | {"_duration": duration}, "video_clip")
    n = len(blocks)
    for t, img in frames:  # OCR is not a model call, so it runs under every policy
        text, _, conf = ocr(img)
        n += 1
        blocks.append(Block(block_no=n, kind="image", text=text or None, locator=FrameLocator(frame_at=audio.stamp(t)),
                            media=Media(ref=f"artifact:{item.artifact_id}", mime=item.detected_type), confidence=round(conf, 2)))
    model = None if item.model_policy == "none" else f"whisper.cpp-{settings['transcription']['model']} (local)"
    return AdapterResult(artifact_id=item.artifact_id, adapter=NAME, method="transcription", model=model,
                         quality=quality | {"key_frames": len(frames)}, cross_checks=[f"ocr_of_key_frames ({OCR_MODEL})"],
                         coverage=coverage, blocks=blocks)
