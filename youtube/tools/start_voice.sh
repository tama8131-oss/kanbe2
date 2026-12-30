#!/bin/bash
# 読み上げソフト VOICEVOX Nemo を公式の配布元（Docker Hub）から取ってきて動かす。止めるときは表示された番号を kill する
# 使い方: bash youtube/tools/start_voice.sh [置き場所]
set -eu
DIR=${1:-/tmp/voicevox_nemo}; R=voicevox/voicevox_nemo_engine; TAG=cpu-ubuntu24.04-0.26.0
if [ ! -x "$DIR/opt/voicevox_engine/run" ]; then
  mkdir -p "$DIR"
  DIR="$DIR" R="$R" TAG="$TAG" python3 - <<'P'
import hashlib, json, os, subprocess
r, tag, out = os.environ['R'], os.environ['TAG'], os.environ['DIR']
def curl(*a): return subprocess.run(['curl', '-sSfL', '-m', '300', *a], check=True, capture_output=True).stdout
tok = json.loads(curl(f'https://auth.docker.io/token?service=registry.docker.io&scope=repository:{r}:pull'))['token']
A = 'Accept: application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.docker.distribution.manifest.v2+json, application/vnd.oci.image.manifest.v1+json'
get = lambda p, *x: curl('-H', f'Authorization: Bearer {tok}', '-H', A, *x, f'https://registry-1.docker.io/v2/{r}/{p}')
m = json.loads(get(f'manifests/{tag}'))
if 'manifests' in m:
    m = json.loads(get('manifests/' + next(x['digest'] for x in m['manifests'] if x['platform']['architecture'] == 'amd64')))
for l in m['layers'][1:]:
    f = out + '/layer.tgz'; get('blobs/' + l['digest'], '-o', f)
    assert 'sha256:' + hashlib.sha256(open(f, 'rb').read()).hexdigest() == l['digest'], '壊れたファイル'
    subprocess.run(['tar', 'xf', f, '-C', out], check=True); os.remove(f)
P
fi
cd "$DIR/opt/voicevox_engine"
nohup ./run --host 127.0.0.1 --port 50121 > "$DIR/engine.log" 2>&1 & PID=$!
for _ in $(seq 60); do curl -s -m 2 127.0.0.1:50121/version && { echo " 起動した（番号 $PID）"; exit 0; }; sleep 1; done
echo "起動しなかった"; tail "$DIR/engine.log"; exit 1
