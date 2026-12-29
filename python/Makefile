build:
	@rm -rf dist
	@uv build

release: build
	@uvx twine upload dist/*

.PHONY: build release
