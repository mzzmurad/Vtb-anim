#!/bin/bash
# contact sheet of check frames: sheet.sh 0,60,120 out.jpg
rm -rf out/check; node render.mjs --frames $1 || exit 1; n=$(ls out/check | wc -l)
ffmpeg -y -loglevel error -pattern_type glob -i 'out/check/*.jpg' -vf "scale=360:-1,tile=${3:-5}x$(( (n+${3:-5}-1)/${3:-5} ))" -frames:v 1 $2
