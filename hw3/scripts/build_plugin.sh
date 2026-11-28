#!/usr/bin/env bash
# Build your plugin (every plugin/src/*.cpp) into plugin/build/libstudent_ext.so. Run inside the container from hw3/.
set -euo pipefail
cd "$(dirname "$0")/.."
cmake -S plugin -B plugin/build -DCMAKE_BUILD_TYPE=Release > /dev/null
cmake --build plugin/build -j4
