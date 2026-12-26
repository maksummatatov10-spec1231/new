#!/usr/bin/env bash
# Пересобрать модель и отрендерить контрольные скриншоты (софтверный растеризатор, только stdlib).
set -euo pipefail
cd "$(dirname "$0")"
../rattle-demo/build.sh model.rt model >/dev/null
./model
R="python3 ../../tools/render-glb.py iphone18.glb"
$R view-front.png  --yaw=24  --pitch=8    --dist=2.6 --zoom=1.12 --w=760 --h=1000 --ss=2 --light=1
$R view-back.png   --yaw=205 --pitch=-8   --dist=2.6 --zoom=1.12 --w=760 --h=1000 --ss=2 --light=1
$R view-side.png   --yaw=86  --pitch=4    --dist=2.6 --zoom=1.25 --w=760 --h=1000 --ss=2 --light=1
$R view-bottom.png --yaw=18  --pitch=-88  --dist=2.0 --zoom=1.95 --w=760 --h=500 --ss=2 --light=1
