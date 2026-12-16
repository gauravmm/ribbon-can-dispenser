PYTHON ?= $(if $(wildcard sim/.venv312/bin/python),sim/.venv312/bin/python,python3)
.PHONY: test
test:
	$(PYTHON) -m unittest discover -s sim -v
	$(PYTHON) -m unittest revision15.test_square_steps revision16.test_close_faces revision16.test_entrance revision16.test_screw_gauges -v

.PHONY: acceptance evals
EVAL_DIR ?= $(shell mktemp -d /tmp/ribbon-eval.XXXXXXXX)
evals:
	@set -e; out="$(EVAL_DIR)"; echo "Saving runs in $$out"; \
	OPENBLAS_NUM_THREADS=1 $(PYTHON) sim/campaign17.py "$$out"; \
	OPENBLAS_NUM_THREADS=1 $(PYTHON) sim/witnesses.py "$$out/history"
acceptance: test evals

.PHONY: site
site:
	python3 studies/history.py --site _site
	python3 studies/check_site.py _site

.PHONY: replay
replay:
	@set -e; out="$(EVAL_DIR)"; echo "Saving diagnostic runs in $$out"; \
	OPENBLAS_NUM_THREADS=1 $(PYTHON) sim/replay17.py "$$out"; \
	OPENBLAS_NUM_THREADS=1 $(PYTHON) sim/witnesses.py "$$out/history"
