SKILL := skills/micro-theory-slides-beamer
PY ?= python3

.PHONY: help test example package clean

help:
	@echo "make test      run the test suite"
	@echo "make example   build the template and check it against the example paper"
	@echo "make package   zip the skill into dist/micro-theory-slides-beamer.zip"
	@echo "make clean     remove build output"

test:
	$(PY) -m pytest

example:
	rm -rf work && mkdir -p work
	cp $(SKILL)/scripts/*.py work/ && cp $(SKILL)/assets/template.tex work/talk.tex && cp $(SKILL)/assets/latexmkrc work/
	cd work && $(PY) build.py talk.tex --minutes 20
	cd work && $(PY) inspect_pdf.py talk.pdf --tex talk.tex
	cd work && $(PY) paper_tools.py extract ../examples/lemons/paper.pdf paper/ > /dev/null
	cp examples/lemons/statements.json work/paper/
	cd work && $(PY) paper_tools.py check talk.tex paper/ && $(PY) paper_tools.py coverage talk.tex paper/
	cd work && $(PY) paper_tools.py literature talk.tex paper/
	cd work && $(PY) example_check.py

package:
	rm -rf dist && mkdir -p dist
	cd skills && zip -r -q ../dist/micro-theory-slides-beamer.zip micro-theory-slides-beamer -x '*/__pycache__/*'
	@echo "dist/micro-theory-slides-beamer.zip"

clean:
	rm -rf work dist .pytest_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
