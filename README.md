# Butter Lite 0.2.0 — experimental

A privacy-focused adaptation of [SimianW/butter](https://github.com/SimianW/butter). Designed for older laptop CPUs and Chromium's main thread. MIT license retained. Upstream history remains available in the fork.

## Install

Download the CI package, extract its inner extension ZIP, open chrome://extensions in Chrome Stable, Beta or Dev, turn on Developer mode, and Load unpacked. Disable overlapping extensions, then reload ChatGPT. Native is the default. Start with Balanced (250 ms); try Smooth (100 ms) or Low-end CPU (500 ms) if necessary. Use the same folder in each browser; each channel has independent local preferences.

The popup's **Refresh** button reports page-local counts. A matching stream is required; zero matches after a full response may indicate ChatGPT changed its callback. Choose Native, disable the extension and reload if anything breaks. The 1,000 ms mode is experimental. Layout optimization is separately opt-in, not necessary for throttling, and can affect wide content.

## Design

- Exact upstream callback signature; unrelated frames pass through. Unknown signatures fail open.
- No per-frame settings DOM reads in native mode; weak callback classification cache; bounded queue (16), deadline (up to 1 s before browser frame scheduling), prompt mode-change release. Browser background throttling can extend wall-clock delay.
- One optional narrow CSS rule borrowed from upstream main; no offscreen hiding, per-node observers, forced layout passes, opacity veils, or global scroll anchoring changes.
- Only numeric interval and Boolean layout preferences persist; no account or chat data, network requests, runtime dependencies, background worker, or telemetry.
- Native mode still installs a lightweight wrapper; disable and reload for a true uninstrumented baseline.
- Popup status is not a trusted security signal: the page can supply spoofed numeric diagnostics or change the settings attributes.

## Test strategy

```sh
node --test tests/*.test.mjs
python -m pip install playwright==1.57.0
python -m playwright install chromium
python tests/browser.py --output smoke.json
python tests/browser.py --benchmark --output benchmark.json
python scripts/package.py
```

CI uses pinned Actions revisions, Ubuntu 24.04 and Windows runners, official Chrome for Testing channel builds and bundled Chromium for the CPU benchmark. The synthetic fixtures never log in or contact ChatGPT. Browser integration checks extension injection, preferences, popup, diagnostic bridge, cancellation, final content and optional layout behavior. CDP 4x/6x CPU slowdown is a simulation, not an i5-6300HQ emulator. Synthetic benchmark results do not prove live-site compatibility or performance. See docs/VALIDATION.md for local A/B testing.

## Upstream attribution

- throttle: v0.1.0-alpha.23, blob de2f827b78e0365a1d20b486d08f23c8528fceea
- optional size-container optimization and known regression analysis: upstream main 1ca72166927eb011f9dee60102268d3578e67707, extension/stream/containment.css and offscreen.js
- intentionally excluded: authenticated response hooks, storage/seek/rail, full content-visibility/veil system, and account/branch/bookmark functionality.

## Release policy

Experimental CI artifacts only. Review source, dependencies and build provenance. Static denylists and test fixtures are defense in depth, not an independent security audit. No credentials or private conversations in CI. The initial benchmark is a proof of mechanism, not proof of speedup.
