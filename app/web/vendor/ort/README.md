# onnxruntime-web 1.17.3 (vendored)

Runs the leaf-disease model (`app/web/models/leaf.onnx`) inside the app, used by `app/web/js/ai.js`.

- Source: npm package `onnxruntime-web@1.17.3` (https://www.npmjs.com/package/onnxruntime-web), files from `dist/`.
- Licence: MIT, Copyright (c) Microsoft Corporation (see `LICENSE`).
- `ort.wasm-core.min.js`: the small WebAssembly-only, single-thread build (a classic script, defines the global `ort`).
  The `//# sourceMappingURL` line was removed because the .map file is not shipped.
- `ort-wasm-simd.wasm`: the matching SIMD WebAssembly engine (Chrome / Android WebView 91+, Firefox 89+, Safari 16.4+).

Why 1.17.3 and not the newest: from 1.19 on, onnxruntime-web loads its engine with a JavaScript module `import()`
and only ships a multi-thread build. 1.17.3 is one plain script + one .wasm, which works in the Android WebView,
from a normal web server and in the one-file builds of `tools/bundle.py` with no tricks.
