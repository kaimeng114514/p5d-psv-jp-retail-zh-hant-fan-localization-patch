#!/bin/bash
export PATH=/mingw64/bin:/usr/bin:$PATH
cd /c/dev/tmp/psvfstools_build
rm -rf build
mkdir build
cd build
cmake -G Ninja -DCMAKE_BUILD_TYPE=Release .. > cmake.log 2>&1
echo "cmake_exit=$?"
tail -20 cmake.log