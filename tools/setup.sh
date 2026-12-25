#!/bin/sh
# Installs the voice engine and downloads the voice model once. Checksums guard against a broken download.
set -e
cd "$(dirname "$0")/.."
pip install -q --break-system-packages -r requirements.txt
command -v ffmpeg >/dev/null || { echo "ffmpeg is missing"; exit 1; }
mkdir -p models work
git config core.hooksPath tools/hooks
B=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
for f in kokoro-v1.0.onnx voices-v1.0.bin; do [ -s models/$f ] || curl -fsSL --retry 3 -o models/$f $B/$f; done
(cd models && sha256sum -c ../tools/models.sha256)
cat tools/sources.txt
