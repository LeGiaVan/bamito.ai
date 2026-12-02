#!/bin/sh
set -e
DATA_ROOT="${HOME}/data"
mkdir -p "$DATA_ROOT/db" "$DATA_ROOT/recordings" "$DATA_ROOT/clips"
export MONGO_URI="${MONGO_URI:-mongodb://127.0.0.1:27017}"
export MONGO_DB="${MONGO_DB:-sportclip}"
export RECORDINGS_DIR="${RECORDINGS_DIR:-$DATA_ROOT/recordings}"
export CLIPS_DIR="${CLIPS_DIR:-$DATA_ROOT/clips}"
export MTX_INTERNAL_BASE="${MTX_INTERNAL_BASE:-http://127.0.0.1:8888}"
if [ -n "$SPACE_HOST" ]; then
  export PUBLIC_BASE="https://$SPACE_HOST"
fi

mongod --dbpath "$DATA_ROOT/db" --bind_ip 127.0.0.1 --port 27017 --fork --logpath /tmp/mongod.log
i=0
while [ "$i" -lt 40 ]; do
  python -c "from pymongo import MongoClient; MongoClient('mongodb://127.0.0.1:27017', serverSelectionTimeoutMS=400).admin.command('ping')" && break
  i=$((i + 1))
  sleep 1
done

cd /home/user/app
mediamtx /home/user/app/mediamtx.yml &
exec python -m uvicorn app.main:app --host 0.0.0.0 --port 7860
