---
name: html-offline-app
description: Create or improve dependency-light browser apps that can run locally without paid APIs.
license: Apache-2.0
---

# Html Offline App

1. Define user flows and data schema. Choose semantic HTML, CSS and JavaScript; avoid external scripts unless justified.
2. Keep state explicit, validate inputs, use textContent for untrusted text and avoid eval or embedding secrets in client code.
3. Use local storage only for non-sensitive data; provide import/export validation and error handling. Do not imply local storage is a secure backup.
4. Check responsive layouts, keyboard navigation, empty states, corrupted imports and offline operation. Test in real browsers if available.
5. Deliver complete source and instructions. Do not claim a live deployment or cross-browser compatibility until verified.
