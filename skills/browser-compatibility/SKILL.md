---
name: browser-compatibility
description: "Check critical web flows across an explicit browser and device matrix, with evidence for tested and unavailable environments."
license: Apache-2.0
---

# Browser compatibility

Use when a web feature must work across browsers, devices or browser security contexts. Start with the exact revision, supported environments, representative inputs and critical user flows.

1. Define a small risk-based matrix. Record browser name/version, engine, operating system, viewport, input method and headless/headed mode. Label emulation separately from physical-device testing; a phone-sized Chromium window does not verify Safari on an iPhone.
2. Reuse available test tools and isolated profiles. Exercise the intended serving context, such as HTTPS or a local file, where authorized. Mark blocked navigation or missing browser binaries explicitly; do not bypass environment restrictions or change user security settings.
3. Check navigation, forms, keyboard focus, touch targets, responsive layout and relevant downloads. For optional APIs such as clipboard or storage, check feature availability, denied permission and usable fallback. Prefer capability detection to assumptions based on browser names.
4. Repeat the same inputs and expected outcomes in each available environment. Capture reproducible failures, console errors and necessary network evidence. Redact private data from logs and screenshots.
5. Apply the smallest compatible fix, then rerun the failing case and adjacent critical flows. Preserve accessibility and required functionality; a hidden control is not a successful compatibility fix.

Deliver a matrix with passed, failed, blocked or untested status, exact versions, reproduction steps and evidence locations. State remaining coverage gaps. A test-runner project called “Mobile Safari” or a WebKit run alone is not proof of testing a physical Safari device.
