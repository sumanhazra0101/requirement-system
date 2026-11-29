"""Image adapter (ingestion-layer-spec.md §3, §5, §8.3): keeps the whole image as the part's native content, with all
the OCR text Tesseract finds in it. Rejects an image whose header claims more pixels than the limit (image bomb)."""
import io
import subprocess
from statistics import mean

from PIL import Image

from reqagent.ingestion.adapters import reject
from reqagent.ingestion.schemas import AdapterCoverage, AdapterResult, Block, ImageLocator, Media

VERSION = "1.0.0"
NAME = f"image@{VERSION}"
OCR_MODEL = "tesseract-5 (local)"


def ocr(img: Image.Image) -> tuple[str, int, float]:
    """(text, text regions, mean confidence) from Tesseract. Lines of a region are joined with spaces, regions with ' | '."""
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "PNG")
    out = subprocess.run(["tesseract", "stdin", "stdout", "tsv"], input=buf.getvalue(), capture_output=True, check=True).stdout
    rows = [r.split("\t") for r in out.decode("utf-8", "replace").splitlines()[1:]]
    words = [r for r in rows if len(r) == 12 and r[0] == "5" and r[11].strip()]
    regions: dict[str, dict[tuple, list[str]]] = {}
    for r in words:
        regions.setdefault(r[2], {}).setdefault((r[3], r[4]), []).append(r[11])
    text = " | ".join(" ".join(" ".join(w) for w in lines.values()) for lines in regions.values())
    return text, len(regions), (mean(float(r[10]) for r in words) / 100 if words else 1.0)


def run(data: bytes, item, settings) -> AdapterResult:
    img = Image.open(io.BytesIO(data))
    w, h = img.size
    limit = settings["thresholds"]["image_megapixels"]
    if w * h > limit * 1_000_000:
        return reject(item, "unsafe_content", f"{w}x{h} pixels is over the {limit} megapixel limit (image bomb)", NAME)
    img.load()
    text, regions, conf = ocr(img)
    quality = {"confidence": round(conf, 2), "width": w, "height": h}
    if 34853 in img.getexif():  # GPS: recorded here; the original keeps it, and no image goes to a model on the prototype
        quality["location_metadata"] = 1
    block = Block(block_no=1, kind="image", text=text or None, media=Media(ref=f"artifact:{item.artifact_id}", mime=item.detected_type),
                  locator=ImageLocator(region="whole"), confidence=round(conf, 2))
    return AdapterResult(artifact_id=item.artifact_id, adapter=NAME, method="ocr", model=OCR_MODEL, quality=quality,
                         coverage=AdapterCoverage(unit="text_regions", expected=regions, covered=regions), blocks=[block])
