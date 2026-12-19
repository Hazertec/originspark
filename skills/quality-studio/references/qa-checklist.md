# Quality Studio Verification Checklist

1. Every emitted file passes magic-byte signature verification matching its extension.
2. No SVG embeds `<image>`, `<script>`, `<foreignObject>`, `<iframe>`, `on*`, or external HTTP/script URIs.
3. All `.lottie` archives contain `manifest.json` + valid `animations/*.json` Lottie payloads.
4. All raster images decode via Pillow without errors and have positive dimensions.
5. `colours.json` light and dark text/surface pairs meet WCAG 2.2 AA (>= 4.5:1).
6. All assets satisfy `config/defaults.json` byte budgets.
