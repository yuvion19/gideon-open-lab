# Verified download page / Проверяемая страница скачивания

For an already reviewed release archive, build a self-contained download page without any third-party Python packages:

```sh
python tools/release.py verify ../GIDEON-Open-Lab.zip
python tools/release_page.py ../GIDEON-Open-Lab.zip ../download.html
```

The generator checks the archive manifest, reads the release version, embeds the exact ZIP bytes and displays their SHA-256. It rejects an invalid archive or version, oversized inputs and an existing destination. It never executes, extracts or publishes the archive. Open the page in a secure browser context (HTTPS or a supported local context). Download is enabled only after browser-side SHA-256 and length checks succeed. The page makes no network requests automatically. The checksum is not a signature, and an attacker who replaces both the archive and checksum could still pass integrity checks. Review provenance and security independently.

## На русском

Команда создаёт автономный HTML из уже проверенного и разрешённого к распространению ZIP. Номер версии берётся из файла VERSION внутри архива. Существующая страница не перезаписывается; публикация выполняется отдельно. Браузер сверяет длину и SHA-256 до включения кнопки скачивания. Если Web Crypto недоступен, скачивание отключено. Совпадение хеша не гарантирует безопасность кода или подлинность издателя.

## Verification scope

Six standard-library regression tests cover exact embedded bytes, deterministic rendering, a mismatched manifest, malformed version, output overwrite protection, filename extension and symlink input (the symlink test skips on systems that disallow creating links). In the development environment the full 131-test suite passed. Chromium offline content loading confirmed responsive layout, RU/EN switching and a disabled download when Web Crypto was unavailable. Navigation to a local HTTP origin was blocked by the test environment. A separate Node.js Web Crypto test with DOM test doubles verified exact downloaded bytes and rejected corrupted or unverifiable data. Successful download in a secure Chromium/Safari browsing context is still to be verified.
