#!/usr/bin/env bash
# Pin the base image to an immutable digest. Tries candidates in order; fails loudly with real tag lists.
set -euo pipefail
cd "$(dirname "$0")/.."
command -v skopeo >/dev/null || { echo "skopeo is required" >&2; exit 2; }
CANDIDATES=()
[ -n "${BASE_TAG_REF:-}" ] && CANDIDATES+=("$BASE_TAG_REF")
CANDIDATES+=(
  quay.io/fedora/fedora-kinoite:44
  quay.io/fedora/fedora-kinoite:43
  quay.io/fedora-ostree-desktops/kinoite:44
  quay.io/fedora-ostree-desktops/kinoite:43
)
for ref in "${CANDIDATES[@]}"; do
  if digest="$(skopeo inspect --format '{{.Digest}}' "docker://${ref}" 2>/dev/null)" \
     && [[ "$digest" =~ ^sha256:[0-9a-f]{64}$ ]]; then
    echo "${ref%:*}@${digest}" > build/image/base-image.lock
    echo "pinned ${ref} -> $(cat build/image/base-image.lock)"
    exit 0
  fi
  echo "not found: ${ref}" >&2
done
echo "No candidate resolved. Tags that actually exist:" >&2
for repo in quay.io/fedora/fedora-kinoite quay.io/fedora-ostree-desktops/kinoite; do
  echo "--- ${repo}" >&2
  skopeo list-tags "docker://${repo}" 2>&1 | head -c 1500 >&2 || true
done
exit 1
