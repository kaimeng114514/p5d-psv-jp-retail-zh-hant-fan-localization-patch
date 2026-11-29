#!/bin/bash
export PATH=/mingw64/bin:/usr/bin:$PATH
cd /c/dev/tmp/psvfstools_build/build
ninja -j8 > build.log 2>&1
echo "build_exit=$?"
tail -30 build.log
ls -la psvpfsparser_cli.exe 2>&1