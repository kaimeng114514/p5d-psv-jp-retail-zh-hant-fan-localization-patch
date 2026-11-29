#!/bin/bash
export PATH=/mingw64/bin:/usr/bin:$PATH
cd /c/dev/tmp/psvfstools_build/build
rm -rf /c/dev/tmp/nps/extract102_dec
./psvpfsparser_cli.exe /c/dev/tmp/nps/extract102/patch/PCSG01030 /c/dev/tmp/nps/extract102_dec "KO5ifR1dQ+d7BYCshdhiCHQJyP4A16Bgfz9HUxeopfj8p2obfTv3/lrTW9l3395+NzVwNMYHNwAAArEVxAAA" > /c/dev/tmp/nps/dec102.log 2>&1
echo "exit=$?"
tail -25 /c/dev/tmp/nps/dec102.log
echo "=== output ==="
find /c/dev/tmp/nps/extract102_dec -type f | head -20
ls -la /c/dev/tmp/nps/extract102_dec/data/ 2>&1