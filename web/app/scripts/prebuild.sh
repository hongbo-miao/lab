#!/bin/sh
set -e

rm -r -f tmp
swc scripts --out-dir=tmp --extensions='.ts,.tsx'
node tmp/scripts/runBuildSitemap.js
rm -r -f tmp
