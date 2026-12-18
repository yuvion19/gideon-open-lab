---
name: localization-rtl
description: "Review localized web interfaces, including right-to-left and mixed-direction text, without inventing translations or changing approved content."
license: Apache-2.0
---

# Localization and RTL

Use for multilingual interfaces, language switching or right-to-left layout. Collect supported locales, approved translations, representative screens and the existing localization mechanism. Preserve source meaning and identifiers.

1. Inventory visible text, accessible labels, validation errors, status messages and exported text. Find missing translation keys and define an explicit fallback. Keep unreviewed translations marked for language review; do not silently invent replacements.
2. Set HTML language and base direction independently using appropriate `lang` and `dir` attributes. Use markup for text direction and logical CSS properties for layout. Do not reverse stored strings, numerals or DOM reading order to imitate RTL.
3. Test mixed scripts with numbers, punctuation, URLs and product identifiers. Isolate inserted inline text with suitable `bdi` or `dir` markup; use `dir="auto"` when its direction is unknown. Direction isolation does not sanitize HTML: retain safe text insertion and escaping.
4. Format numbers, dates and plural messages with the project's locale-aware mechanism. Keep canonical stored values separate from display formatting. Confirm timezone and unit expectations; do not treat a language choice as a user's physical location.
5. Check long translations, zoom, narrow screens, focus order and relevant assistive-technology output. Switch languages during forms and error states; preserve entered data, selected controls and meaningful focus. Check both RTL and LTR after changes.

Deliver a locale-by-flow checklist, reproducible defects, approved fixes and unresolved linguistic questions. Include screenshots or DOM evidence for layout and direction. Automated string coverage cannot establish translation quality or complete accessibility conformance.
