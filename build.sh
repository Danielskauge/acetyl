#!/bin/zsh
set -eu
cd "${0:A:h}"
export CLANG_MODULE_CACHE_PATH="$PWD/.build/modules"
app=Acetyl.app/Contents
if [[ "${1:-}" == "--release" ]]; then
  app=.build/release/Acetyl.app/Contents
fi
mkdir -p .build "$app/MacOS" "$app/Resources"
swiftc Sources/Session.swift Tests/main.swift -o .build/tests
.build/tests
if [[ "${1:-}" == "--release" ]]; then
  for arch in arm64 x86_64; do
    swiftc -O -target "$arch-apple-macosx14.0" Sources/*.swift -o ".build/Acetyl-$arch"
  done
  lipo -create .build/Acetyl-{arm64,x86_64} -output "$app/MacOS/Acetyl"
else
  swiftc Sources/*.swift -o "$app/MacOS/Acetyl"
fi
cp Audio/*.wav "$app/Resources/"
cp Info.plist "$app/"
"$app/MacOS/Acetyl" --icon
iconutil -c icns .build/Acetyl.iconset -o "$app/Resources/Acetyl.icns"
codesign --force --sign - "${app:h}"
if [[ "${1:-}" == "--release" ]]; then
  codesign --verify --strict "${app:h}"
  ditto -c -k --keepParent "${app:h}" .build/Acetyl.zip
fi
