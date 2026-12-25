# Roadmap

Ordered by value. Each line links to issues once they exist.

## Now (v0.2)
- Levantine class in `detect_dialect` (markers + bench split), then Iraqi and Maghrebi.
- Raise Gulf F1 above 0.42 on hidden without touching the test split.
- More currencies in `number_to_words` (KWD/BHD/OMR/QAR/JOD/SDG/MAD/IQD) with correct sub-units.
- Correct counted-noun order and accusative ("دينار واحد", "ريالًا").

## Next (v0.3)
- `search_folder`: PDF and .docx input (optional extra, not a core dependency).
- Arabic sentence splitting tool.
- Ordinal numbers and dates in words ("الخامس عشر من رمضان").
- A small trained dialect classifier as an optional extra, measured on the same splits.

## Later
- Arabizi (Franco) → Arabic script.
- Docs site with an Arabic version of the README.
