# Creative Studio / Творческая студия

Three original, dependency-free examples connect the existing design, motion and 3D workflow recipes to generated assets. These are small reusable examples, not integrations with Blender, Godot, Motion, or external design products.

```sh
python tools/lab.py creative list
python tools/lab.py creative build editorial-grid --output ../demo-design --theme mint --lang ru
python tools/lab.py creative build orbit-motion --output ../demo-motion --theme amber
python tools/lab.py creative build cube-glb --output ../demo-cube --size 2
python tools/lab.py creative verify ../demo-cube
python tools/lab.py glb ../demo-cube/model.glb
```

| Preset | Output |
| --- | --- |
| editorial-grid | Responsive editorial cards and original SVG illustrations |
| orbit-motion | CSS orbit, manual keyboard-accessible checkbox, paused initially, reduced-motion support |
| cube-glb | GLB 2.0 cube with 24 face-local vertices, flat normals, 36 indices, 12 triangles, a PBR material and a schematic HTML preview |

Choose mint or amber, English or Russian. Cube edge lengths are integers from one to four meters; other presets use size one. HTML is standalone, with no external assets, scripts or network dependencies. The cube diagram is not a renderer of the GLB. The bundled GLB inspector checks its structural subset, not full specification conformance or renderer fidelity.

Build creates a new directory only. Each package includes preview.html, the GLB where applicable, license and notice files, and a manifest with exact SHA-256 and sizes. Verify rebuilds expected bytes from the selected settings, rejects extra files or changes and does not authenticate a publisher. Keep outputs outside the source checkout. If writing fails, inspect the partial new directory; the tool never deletes or overwrites it.

## Русский

Три оригинальных пресета создают самостоятельные HTML-примеры и GLB-модель. Выбирайте тему и язык; для куба можно задать размер от одного до четырёх метров. Анимация запускается пользователем и учитывает системное ограничение движения. Пакеты сохраняются в новой папке и проверяются побайтно. Просмотр схемы куба не заменяет проверку импорта и рендера в целевом приложении. Никакие внешние инструменты не запускаются автоматически.
