#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
for experiment in 0{1..9}.py; do
  python -B "$experiment"
done
