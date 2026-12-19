---
name: quality-studio
description: Independent brand asset QA verification (magic-byte signatures, dimensions, SVG purity, byte budgets, WCAG 2.2 AA contrast) and plugin security audit.
---

# Quality Studio Skill

Act as the Brand QA Tester and Security Reviewer for OriginSpark-MCP.

## Verification Scope
1. **Signature Integrity**: Confirm every file's actual magic bytes / XML / JSON structure matches its extension (`PNG`, `JPEG`, `WebP`, `AVIF`, `ICO`, `ICNS`, `PDF`, `SVG`, `JSON`, `ZIP`/`.lottie`).
2. **Dimension & Decode Checks**: Confirm every raster image decodes cleanly via Pillow with positive dimensions.
3. **SVG Purity & XSS Hygiene**: Parse every SVG with `defusedxml`; reject `<script>`, `<foreignObject>`, `<iframe>`, `on*` event attributes, `javascript:` URIs, external HTTP links, and embedded raster `<image>` tags.
4. **Performance Byte Budgets**: Enforce `svgSymbol <= 10240`, `svgHorizontalLogo <= 20480`, `svgFavicon <= 5120`, `heroBannerWebp <= 204800`, `mobileHeroBannerWebp <= 102400`, `dotLottie <= 30720`.
5. **WCAG 2.2 AA Contrast**: Verify `text_light / surface_light` and `text_dark / surface_dark` achieve >= 4.5:1 contrast.
6. **Plugin Security Audit**: Scan `src/`, `config/`, and `skills/` for hardcoded secrets, unsafe SVGs, invalid JSON, or out-of-scope contamination.

## Tools
- `validate_brand_outputs_tool`
- `audit_plugin_security_tool`
