#!/usr/bin/env bash

set -euo pipefail
cd "$(dirname "$0")"

commit=$(git -C .. rev-parse --short HEAD)
image="the-house-always-wins:$commit"
out=dist

rm -rf "$out"
mkdir -p "$out"

zip -j "$out/casino.zip" ../src/the_house_always_wins/*.py
cp challenge.md "$out/"

docker build -t "$image" ..
docker save -o "$out/the-house-always-wins-$commit-docker.tar" "$image"
