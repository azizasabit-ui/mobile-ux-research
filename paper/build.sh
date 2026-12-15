#!/bin/sh
pdflatex -interaction=nonstopmode main.tex >/dev/null && bibtex main >/dev/null; pdflatex -interaction=nonstopmode main.tex >/dev/null; pdflatex -interaction=nonstopmode main.tex | tail -3
