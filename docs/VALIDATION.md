# Validation on older hardware and real ChatGPT

Target: i5-6300HQ (4 cores / 4 threads), Windows, Intel HD 530 and GTX 950M. The extension reduces main-thread work, not GPU rendering or model inference. GitHub-hosted hardware cannot reproduce this machine or its cooling limits.

## Manual channel matrix

Install the same reviewed extension build via Load unpacked in separate Stable, Beta and Dev profiles. Verify versions in chrome://version. Do not use any other rendering modifier. Prefer non-sensitive, synthetic prompts; no chat data is collected by this project.

For each channel:
1. Baseline: extension disabled, reload. Record Chrome Task Manager CPU and memory, and DevTools Performance main-thread/long-task metrics during a standardized long response. Save locally only.
2. Native: enable extension, reload, select Native and repeat; this measures wrapper overhead.
3. Balanced: 250 ms; repeat 3 times. Check popup matches, publishes, pending=0 after completion, and verify text completeness.
4. Low-end CPU: 500 ms; repeat. Test stop, regenerate, edit, scrolling, select/copy, navigation, background/foreground transitions, long code/table/math responses and accessibility.
5. Layout only and layout+Balanced: explicitly inspect wide widgets, tables, scrolling and resizing; disable if layout changes adversely.
6. Disable and reload; verify original behavior. Compare medians, not one-off peak CPU readings.

Control plugged-in status, cooling, GPU preference, Chrome version, window size, other tabs and extensions. Live model outputs vary: use repeated comparable workloads or replay sanitized synthetic text locally. A match count of zero is not success; it means no targeted callback was detected. No automatic claim of compatibility from the synthetic suite.

## CI interpretation

Chrome for Testing channel binaries are not identical to installed consumer Chrome profiles; automation verifies the extension mechanism on matching versions. CPU slowdown is relative to the runner. Compare task-duration, script/layout time, long-task count, frame-gap p95 and final-content checks, not just publish counts. No hard speedup gate until enough representative results exist; report regressions and noise.
