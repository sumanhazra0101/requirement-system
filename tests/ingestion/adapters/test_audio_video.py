"""Audio and video adapters (plan Task 6.5): whisper.cpp transcription, sherpa-onnx diarization, PyAV decoding.
Slow: the first run downloads the models (whisper `small` about 466 MB, diarization about 47 MB)."""
import io
import wave

import pytest

from reqagent.ingestion.schemas import HintParticipant, Hints
from reqagent.ingestion.to_buffer import build, seconds
from tests.ingestion import files as f
from tests.ingestion.adapters.helpers import ok, run, settings

pytestmark = pytest.mark.slow

TURNS = [("Samantha", "Hi, this is Priya from Globex. For us blocking is a must, logging is not enough."),
         ("Daniel", "Thanks Priya. I am Daniel from Northwind. We will block pasted prompts in the pilot.")]
HINTS = Hints(meeting_id="mtg-1", participants=[
    HintParticipant(participant_id="pt_aaaaaa", name="Priya Nair", org="Globex", side="customer", role="CISO"),
    HintParticipant(participant_id="pt_bbbbbb", name="Daniel Ortiz", org="Northwind Cyber", side="internal", role="Director of Product")])


@pytest.fixture(scope="module")
def call():
    return f.say_wav(TURNS)


@pytest.fixture(scope="module")
def transcribed(call, tmp_path_factory):
    s = settings()
    s["cache_dir"] = str(tmp_path_factory.mktemp("transcripts"))
    result, item = run("call.wav", call, hints=HINTS, s=s)
    return ok(result), item, s


def _duration(wav: bytes) -> float:
    with wave.open(io.BytesIO(wav)) as w:
        return w.getnframes() / w.getframerate()


@pytest.mark.spec("ingestion-layer-spec.md §7 hop 3a audio")
def test_quote_and_times(transcribed, call):
    """The plan's version uses the dataset's kickoff call (part 0042 within 0.5 s of 00:14:41.200); the dataset is not built
    yet, so a generated call stands in: the quote is found, inside the stretch where it was spoken."""
    r, _, _ = transcribed
    quote = next(b for b in r.blocks if "logging is not enough" in b.text.lower())
    assert quote.kind == "audio_clip" and seconds(quote.locator.start) < 2.0
    first_turn_end = _duration(f.say_wav(TURNS[:1])) - 1.0  # minus the second of silence after it
    assert abs(seconds(quote.locator.end) - first_turn_end) < 1.5
    assert r.method == "transcription" and r.model.startswith("whisper.cpp-small")
    assert r.coverage.unit == "seconds" and r.coverage.expected == round(_duration(call))


def test_speakers_mapped_to_participants(transcribed):
    r, item, _ = transcribed
    priya = next(b for b in r.blocks if "priya from glob" in b.text.lower())
    daniel = next(b for b in r.blocks if "daniel from north" in b.text.lower())
    assert priya.speaker_label != daniel.speaker_label and priya.speaker_label.startswith("SPEAKER_")
    assert priya.speaker_proposal.participant_id == "pt_aaaaaa" and daniel.speaker_proposal.participant_id == "pt_bbbbbb"
    record = build(r, item, settings())
    part = next(p for p in record.parts if "priya from glob" in p.text.lower())
    assert part.speaker.status == "proposed" and part.speaker.org == "Globex" and part.speaker.role == "CISO"
    assert 'speaker="SPEAKER_' in part.llm_content[0].text and "(proposed: pt_aaaaaa, Globex, customer, CISO)" in part.llm_content[0].text


def test_silence_is_an_allowed_gap(transcribed):
    r, item, _ = transcribed
    record = build(r, item, settings())
    assert record.coverage.complete and all(g.reason == "silence" for g in record.coverage.gaps)


def test_transcript_cached(transcribed, call, monkeypatch):
    r, _, s = transcribed
    import pywhispercpp.model

    monkeypatch.setattr(pywhispercpp.model, "Model", lambda *a, **k: (_ for _ in ()).throw(AssertionError("model loaded again")))
    again, _ = run("call.wav", call, hints=HINTS, s=s)
    assert ok(again).blocks == r.blocks


def test_policy_none_runs_no_model(call):
    r = ok(run("call.wav", call, policy="none")[0])
    [b] = r.blocks
    assert b.kind == "unparsed" and r.model is None and r.coverage.covered == 0
    assert r.coverage.gaps[0].reason == "model_policy_none"  # not an allowed gap: the file is accepted as incomplete


@pytest.mark.spec("ingestion-layer-spec.md §8.3 Video")
def test_video_produces_audio_and_frames(tmp_path):
    speech = f.say_wav(TURNS[:1])
    video = f.mp4_with_speech(["Roadmap: pilot in Q1", "Price: twelve per seat"], 12, speech)
    s = settings()
    s["cache_dir"] = str(tmp_path)
    r = ok(run("demo.mp4", video, hints=HINTS, s=s)[0])
    clips = [b for b in r.blocks if b.kind == "video_clip"]
    frames = [b for b in r.blocks if b.kind == "image"]
    assert any("logging is not enough" in b.text.lower() for b in clips)
    assert any("Roadmap" in (b.text or "") for b in frames) and any("twelve per seat" in (b.text or "") for b in frames), frames
    times = [seconds(b.locator.frame_at) for b in frames]
    assert times[0] == 0 and all(b - a <= 10.01 for a, b in zip(times, times[1:]))  # at least every 10 s
    assert any(abs(t - 12) < 0.5 for t in times)  # and on the scene change
    assert r.coverage.unit == "seconds" and r.coverage.expected == 24


def test_recording_through_the_layer(layer, case_id):
    """Consent, meeting hints, speakers and tokenised names, end to end."""
    from reqagent.ingestion.schemas import FileRecord
    from reqagent.stores.objects import ObjectStore

    res = layer.ingest(*f.submission({"call.wav": f.say_wav(TURNS)}, case_id=case_id, meeting_for="call.wav"))
    line = res.manifest.files[0]
    assert res.status == "accepted" and line.coverage_complete
    record = FileRecord.model_validate_json(ObjectStore(layer.pool).get(res.manifest.storage + line.record_key))
    priya = res.manifest.header.metadata.participants[0]
    first, second = record.parts
    assert first.speaker.proposed_participant == priya.participant_id and first.speaker.org == "Globex"
    assert "Priya" not in second.text and priya.name in second.text and "pii_tokenised" in second.flags  # "Thanks Priya."
    assert res.manifest.header.metadata.meetings[0].participant_ids[0] == priya.participant_id
