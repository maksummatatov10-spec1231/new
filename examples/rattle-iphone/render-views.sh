#!/usr/bin/env bash
# Пересобрать модель и отрендерить 4 контрольных скриншота (софтверный растеризатор, только stdlib).
set -euo pipefail
cd "$(dirname "$0")"
../rattle-demo/build.sh model.rt model >/dev/null
./model
R="python3 ../../tools/render-glb.py iphone18.glb"
$R view-front.png  --yaw=24  --pitch=8   --dist=2.6 --w=700 --h=920 --ss=2
$R view-back.png   --yaw=205 --pitch=-8  --dist=2.6 --w=700 --h=920 --ss=2
$R view-side.png   --yaw=86  --pitch=3   --dist=2.6 --w=700 --h=920 --ss=2
$R view-bottom.png --yaw=18  --pitch=-88 --dist=2.0 --zoom=1.9 --w=700 --h=460 --ss=2
