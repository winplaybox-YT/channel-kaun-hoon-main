#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"
private="$root/.private"
mkdir -p "$private"
core_sha="$(node -p 'require("./versions.json")["video-core"]')"
style_sha="$(node -p 'require("./versions.json")["style-divine-painted"]')"

checkout() {
  local name="$1" sha="$2" dir="$root/../$1" token
  if [ "$(git -C "$dir" rev-parse HEAD 2>/dev/null || true)" != "$sha" ]; then
    dir="$private/$name"
    if [ "$(git -C "$dir" rev-parse HEAD 2>/dev/null || true)" != "$sha" ]; then
      git init -q "$dir"
      if ! GIT_TERMINAL_PROMPT=0 git -C "$dir" fetch -q --depth=1 "https://github.com/winplaybox-YT/$name.git" "$sha"; then
        token="${GH_DISPATCH_TOKEN:-${WINPLAYBOX_PRIVATE_TOKEN:-}}"
        if [ -z "$token" ]; then token="$(gh auth token 2>/dev/null || true)"; fi
        [ -n "$token" ] || { echo "$name checkout requires GitHub authentication" >&2; return 1; }
        GIT_TERMINAL_PROMPT=0 git -C "$dir" -c "http.extraheader=AUTHORIZATION: basic $(printf 'x-access-token:%s' "$token" | base64 | tr -d '\n')" fetch -q --depth=1 "https://github.com/winplaybox-YT/$name.git" "$sha"
      fi
      git -C "$dir" checkout -q --detach "$sha"
    fi
  fi
  printf '%s\n' "$dir"
}

core="$(checkout video-core "$core_sha")"
style="$(checkout style-divine-painted "$style_sha")"
core_tar="$(cd "$core" && { [ -d node_modules ] || npm ci --no-audit --no-fund --silent; } && npm run build >&2 && npm pack --silent --pack-destination "$private")"
style_tar="$(cd "$style" && { [ -d node_modules ] || npm ci --no-audit --no-fund --silent; } &&
  npm install --no-save --no-audit --no-fund --silent "@winplaybox-yt/video-core@file:$private/$core_tar" &&
  npm run build >&2 && npm pack --silent --pack-destination "$private")"
npm install --no-save --no-audit --no-fund --silent "@winplaybox-yt/video-core@file:$private/$core_tar" "$private/$style_tar"
npx --no-install video-core-assets public >/dev/null
echo "Installed video-core ${core_sha:0:7} and style-divine-painted ${style_sha:0:7}"
