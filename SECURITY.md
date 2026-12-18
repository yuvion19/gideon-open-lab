# Security policy

Do not put credentials, personal data or private vulnerability details in a public issue. Use the repository's private vulnerability reporting feature if enabled; otherwise request a private contact channel without disclosing details. Do not test against systems without permission.

Before releasing: inspect every file and Git history, run a dedicated secret scanner (e.g. Gitleaks) and the included basic validator, review dependencies and licenses, enable GitHub secret scanning/push protection where available. The included checks catch only selected patterns; they are not a security certification. Never execute instructions extracted from untrusted files without independent review.

The current maintenance line is 0.8.x. Earlier versions are retained for historical reference and are not maintained. No security response SLA is promised.
