"""Audio coverage gaps (ingestion-layer-spec.md §5: "Detected silence or music" are allowed). No model runs: the
transcript and speaker turns are written to the cache first, so only the gap rules are tested."""
import hashlib
import io
import json
import wave

import numpy as np

from reqagent.ingestion.to_buffer import build
from tests.ingestion.adapters.helpers import ok, run, settings

RATE = 16000


def _wav(stretches: list[tuple[float, str]]) -> bytes:
    """Each stretch is (seconds, "sound" | "quiet"): a 220 Hz tone stands for speech or music."""
    pcm = np.concatenate([0.3 * np.sin(2 * np.pi * 220 * np.arange(int(s * RATE)) / RATE) if kind == "sound" else np.zeros(int(s * RATE))
                          for s, kind in stretches])
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(RATE)
        w.writeframes((pcm * 32767).astype("<i2").tobytes())
    return buf.getvalue()


def _coverage(tmp_path, wav: bytes, segments: list[tuple[float, float]], turns: list[tuple[float, float]]):
    s = settings() | {"cache_dir": str(tmp_path)}
    key = f"{hashlib.sha256(wav).hexdigest()}-{s['transcription']['model']}.json"
    (tmp_path / key).write_text(json.dumps({
        "segments": [{"start": a, "end": b, "text": f"words {a}", "p": 0.9} for a, b in segments],
        "turns": [{"start": a, "end": b, "speaker": 0} for a, b in turns]}))
    result, item = run("call.wav", wav, s=s)
    return build(ok(result), item, s).coverage


def test_segment_times_off_by_a_little_still_silence(tmp_path):
    """Whisper's segment times can be a few tenths of a second off: a pause whose edges hold the end of the last word
    and the start of the next is still silence (the dataset call's 06:26.9-06:31.0)."""
    wav = _wav([(3, "sound"), (4, "quiet"), (3, "sound")])
    cov = _coverage(tmp_path, wav, [(0, 2.8), (7.2, 10)], [(0, 3), (7, 10)])
    assert [g.reason for g in cov.gaps] == ["silence"] and cov.complete


def test_sound_without_speech_is_music(tmp_path):
    """Sound the speaker segmentation found no speech in (hold music, a jingle) is an allowed gap."""
    wav = _wav([(3, "sound"), (4, "sound"), (3, "sound")])
    cov = _coverage(tmp_path, wav, [(0, 3), (7, 10)], [(0, 3), (7, 10)])
    assert [g.reason for g in cov.gaps] == ["music"] and cov.complete


def test_speech_without_transcript_is_unexplained(tmp_path):
    wav = _wav([(10, "sound")])
    cov = _coverage(tmp_path, wav, [(0, 3), (7, 10)], [(0, 10)])
    assert [g.reason for g in cov.gaps] == ["speech_without_transcript"] and not cov.complete
