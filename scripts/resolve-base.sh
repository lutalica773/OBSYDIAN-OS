#!/usr/bin/env bash
# Pin the base image tag to an immutable digest. Fails loudly if the tag does not resolve.
set -euo pipefail
cd "$(dirname "$0")/.."
TAG_REF="${BASE_TAG_REF:-quay.io/fedora-ostree-desktops/kinoite:42}"
command -v skopeo >/dev/null || { echo "skopeo is required" >&2; exit 2; }
DIGEST="$(skopeo inspect --format '{{.Digest}}' "docker://${TAG_REF}")"
[[ "$DIGEST" =~ ^sha256:[0-9a-f]{64}$ ]] || { echo "unexpected digest: $DIGEST" >&2; exit 1; }
echo "${TAG_REF%:*}@${DIGEST}" > build/image/base-image.lock
echo "pinned: $(cat build/image/base-image.lock)"
