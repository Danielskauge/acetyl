#!/bin/zsh
set -eu
cd "${0:A:h}"
export CLANG_MODULE_CACHE_PATH="$PWD/.build/modules"
app=Acetyl.app/Contents
mkdir -p .build "$app/MacOS" "$app/Resources"
swiftc Sources/Session.swift Tests/main.swift -o .build/tests
.build/tests
swiftc Sources/*.swift -o "$app/MacOS/Acetyl"
cp Audio/*.wav "$app/Resources/"
cp Info.plist "$app/"
"$app/MacOS/Acetyl" --icon
iconutil -c icns .build/Acetyl.iconset -o "$app/Resources/Acetyl.icns"
codesign --force --sign - Acetyl.app
