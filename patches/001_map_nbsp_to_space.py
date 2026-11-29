"""Map U+00A0 NO-BREAK SPACE to the space glyph.

Defect: Selawik 1.01 has no cmap entry for U+00A0, so documents that use
non-breaking spaces (common in pt-BR legal text, e.g. "art. 5º") fall back
to another font for that character, changing its advance width.

Fix: add U+00A0 to every Unicode cmap subtable, pointing at the glyph already
mapped to U+0020. No outline or advance width changes.

Affected faces: metric-ui-* (Selawik).
Verification: tools/build.py reports U+00A0 absent from the face's
facts.missing_office_latin in dist/manifest.json.
"""


def apply(font, row):
    for table in font["cmap"].tables:
        if not table.isUnicode():
            continue
        space = table.cmap.get(0x20)
        assert space is not None, f"{row['pack']}: no space glyph in cmap subtable"
        table.cmap.setdefault(0xA0, space)
