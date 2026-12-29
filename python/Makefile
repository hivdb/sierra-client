requirements.txt: Pipfile Pipfile.lock
	@pipenv requirements > requirements.txt

release:
	@pipenv run python setup.py sdist bdist_wheel
	@pipenv run twine upload dist/*

.PHONY: release
