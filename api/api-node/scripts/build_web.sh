#!/usr/bin/env bash
set -e

(cd ../../web/app && npm install && npm run build)
cp -R ../../web/app/dist/ public/
