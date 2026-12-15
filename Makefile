PYTHON ?= $(if $(wildcard sim/.venv312/bin/python),sim/.venv312/bin/python,python3)
.PHONY: test
test:
	$(PYTHON) -m unittest discover -s sim -v
