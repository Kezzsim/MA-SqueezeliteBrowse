#!/bin/sh
set -eu
cd "$(dirname "$0")"
case ${1:-ma} in
  ma) other=lms ;;
  lms) other=ma ;;
  *) exit 2 ;;
esac
docker compose --profile reference stop "$other"
docker compose up -d "${1:-ma}"
