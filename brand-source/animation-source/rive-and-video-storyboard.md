# OriginSpark Motion Storyboard & Export Guide

Native `.riv` binary files require the Rive Editor CLI/runtime compiler, and `.webm`/`.mp4` video renders require `ffmpeg`, neither of which is installed in this execution environment. To uphold strict file integrity, no fake `.riv`, `.webm`, or `.mp4` files were emitted.

## Animation Specs
- **logo-reveal**: 1.5s @ 60fps (`cubic-bezier(0.22, 1, 0.36, 1)`), ring sweep + 4-point spark scale-in, playback once.
- **logo-loading**: 1.2s seamless loop, subtle 360-degree symbol rotation + 1.06x pulse.
- **Mascot**: Intentionally omitted per Anti-Generic Design Policy because the brand identity uses a typographic-symbol mark without a mascot.
