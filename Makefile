.PHONY: test validate lint image-lock
test:
	bash scripts/run-tests.sh
validate:
	python3 scripts/validate_repo.py
lint:
	for f in scripts/*.sh; do bash -n $$f || exit 1; done
image-lock:
	bash scripts/resolve-base.sh
