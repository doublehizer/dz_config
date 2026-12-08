PYTHON ?= python3
INPUT ?= examples/server.conf

.PHONY: install test run

install:
	$(PYTHON) -m pip install -r requirements.txt

test:
	PYTHONPATH=src $(PYTHON) -m unittest discover -s tests -v

run:
	PYTHONPATH=src $(PYTHON) -m confconv --input $(INPUT)
