# Brand Studio Reference: Design Policy & Byte Budgets

## Anti-Generic Guardrails
- Reference mark is always preserved as the source of truth.
- Pure vector SVGs must never embed `<image>` raster payloads.
- All XML/SVG text attributes and nodes are escaped via `html.escape(..., quote=True)`.
- Missing native encoders (such as Rive `.riv`, Adobe `.ai`/`.psd`, or `ffmpeg` `.mp4`/`.webm`) must be honestly disclosed rather than faked.

## Default Performance Budgets
- `svgSymbol`: 10,240 bytes (10 KiB)
- `svgHorizontalLogo`: 20,480 bytes (20 KiB)
- `svgFavicon`: 5,120 bytes (5 KiB)
- `heroBannerWebp`: 204,800 bytes (200 KiB)
- `mobileHeroBannerWebp`: 102,400 bytes (100 KiB)
- `dotLottie`: 30,720 bytes (30 KiB)
