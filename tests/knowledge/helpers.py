"""Sample files and collections for the knowledge tests."""
from reqagent.knowledge.collections import load_collections

COLLECTIONS = load_collections()
PRODUCTS = COLLECTIONS["products"]

DOC = """---
doc_id: products-sample
title: "Sample product note"
collection: products
summary: "A short note."
as_of: 2026-10-01
retrieved: 2026-11-29
classification: public
sources:
  - {id: S1, title: "Admin guide", publisher: "Vendor", url: "https://docs.example/guide", date: "2026-09-01"}
  - {id: S2, title: "Datasheet", publisher: "Vendor", url: "https://docs.example/sheet", date: "2026-08-01"}
---

# Sample product note

Intro line.

## Browser controls

Prisma Browser blocks paste of source code into GenAI tools [S1].

It can also warn before upload [S2].

## Licensing

Licensed per user per year [S2].
"""


def write_md(folder, name="sample.md", text=DOC):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(text)
    return folder / name
