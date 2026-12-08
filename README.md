# Butter Lite (experimental)

Privacy-focused adaptation of [SimianW/butter v0.1.0-alpha.23](https://github.com/SimianW/butter/tree/v0.1.0-alpha.23), upstream throttle blob de2f827b78e0365a1d20b486d08f23c8528fceea. MIT license retained. This development branch replaces the inherited application tree; upstream history remains available.

## Install locally

Load the extension/ directory via chrome://extensions > Developer mode > Load unpacked. Disable other ChatGPT rendering extensions, then reload ChatGPT. Native (off) is the default. Try Balanced (250 ms), then 500 ms if needed. Disable the extension and reload to fully remove the hook.

## Design

A MAIN-world script wraps requestAnimationFrame and cancelAnimationFrame, targeting only the exact known streaming callback signature. Other callbacks pass through. The setting bridge stores only a numeric preference in chrome.storage.local. No network interception, account identification, conversation storage, telemetry, runtime dependencies or CSS containment. Unknown signatures bypass optimization. Native mode still installs the wrapper; disabling and refreshing removes it. A page script can modify the numeric attribute; it is not a security boundary.

## Local diagnostics

In DevTools console:
```js
document.addEventListener('butter-lite-status-response', e => console.log(JSON.parse(e.detail)), { once: true });
document.dispatchEvent(new Event('butter-lite-status-request'));
```

If matched stays zero during streaming with optimization enabled, compatibility may have changed. Revert to Native. Pending callbacks may take up to the old interval to resume after changing mode. Multiple matching callbacks share the interval and may introduce latency.

## Tests

```sh
node --test tests/*.test.mjs
python -m pip install playwright==1.57.0
python -m playwright install chromium
python tests/browser.py --output smoke.json
python tests/browser.py --benchmark --output benchmark.json
python scripts/package.py
```

CI runs static/unit checks, synthetic Chromium integration, comparative benchmarks and packaging. Tests use synthetic loopback fixtures, never an authenticated ChatGPT account. Benchmark results are not a live site benchmark or proof of CPU gains on a Lenovo laptop. Check live behavior manually (stream completion, stop button, scrolling, response contents and diagnostic counters). Static checks are defense in depth, not a security audit. Do not upload chat data or credentials to CI.

## Release policy

CI publishes test and package artifacts, not Web Store releases. ZIP includes only allowlisted files and the MIT license. Workflows use read-only repository permissions and do not persist checkout credentials. Review and pin Action revisions before trusted releases. Experimental; do not install in a sensitive primary profile until live compatibility has been verified.
