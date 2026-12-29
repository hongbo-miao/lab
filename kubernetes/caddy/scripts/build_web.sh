#!/usr/bin/env bash
set -e

(cd ../../web/app && pnpm install && pnpm run build)
cp -R ../../web/app/dist/ public/
