#!/usr/bin/env bash
# Task 4: build your plugin (every plugin/src/*.cpp) into plugin/build/libstudent_ext.so. Inside the container, from hw4/.
# Only --mitigation PARAWeighted runs load this library, so a compile error here cannot break Tasks 1 to 3.
set -euo pipefail
cd "$(dirname "$0")/.."
cmake -S plugin -B plugin/build -DCMAKE_BUILD_TYPE=Release > /dev/null
cmake --build plugin/build -j4
