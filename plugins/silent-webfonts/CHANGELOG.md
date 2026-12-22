# Changelog

## 0.1.0
- Initial release, extracted from a production typography pass and the three fixes it took
- `font-synthesis: none` and what it makes silent; getting every weight, style and axis into the font request; the HTTP 400 an out-of-range weight returns
- Fallback stacks, and tabular figures depending on a `tnum` table in the family
- Glyph-measurement verification calibrated against a bogus family, because `document.fonts.check()` counts a fallback as a yes
