# Setup and execution

## A. Local checks (any Linux/macOS with Python >= 3.11)
```
make test
```

## B. Build the image in CI (recommended)
1. Push this repository to GitHub (public repos get KVM on `ubuntu-24.04` runners; private may fall back to slow TCG).
2. Actions -> "Build and boot-test OBSYDIAN OS image" -> Run workflow. First run also works on push.
3. Download artifacts: `obsydian-disk-qcow2` and `boot-test-report`.
The job order is validate -> build image -> build qcow2 -> boot test. Only a green boot-test job allows the statement "bootable".

## C. Build locally (Fedora/Ubuntu with podman, >= 16 GB RAM, 60 GB disk)
```
./scripts/resolve-base.sh                      # pins digest (needs skopeo)
sudo podman build -f build/image/Containerfile \
  --build-arg BASE_IMAGE=$(cat build/image/base-image.lock) \
  --build-arg SOURCE_DATE_EPOCH=$(git log -1 --pretty=%ct) \
  -t localhost/obsydian-os:dev .
python3 scripts/render_bib_config.py --pubkey ~/.ssh/id_ed25519.pub --out /tmp/config.toml
mkdir -p output && sudo podman run --rm -it --privileged --pull=newer \
  --security-opt label=type:unconfined_t \
  -v /tmp/config.toml:/config.toml:ro -v $PWD/output:/output \
  -v /var/lib/containers/storage:/var/lib/containers/storage \
  quay.io/centos-bootc/bootc-image-builder:latest \
  --type qcow2 --rootfs xfs --local localhost/obsydian-os:dev
./scripts/boot-test.sh output/qcow2/disk.qcow2 ~/.ssh/id_ed25519
```
Note: `bootc-image-builder:latest` is unpinned in Phase 1; pin its digest after the first successful run.
