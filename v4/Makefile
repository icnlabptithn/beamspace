PYTHON ?= python3
VENV := .venv
VENV_PYTHON := $(VENV)/bin/python
SOURCE_DIR := Beamspace_V4

.PHONY: setup check-env run analytic smoke clean-runs

setup:
	$(PYTHON) -m venv $(VENV)
	$(VENV_PYTHON) -m pip install --upgrade pip
	$(VENV_PYTHON) -m pip install -e .

check-env:
	$(VENV_PYTHON) -c "import cvxpy, clarabel, numpy, scipy; print('Python environment is ready'); print('CVXPY solvers:', cvxpy.installed_solvers())"

run: analytic

analytic:
	cd $(SOURCE_DIR) && ../$(VENV_PYTHON) code/analytic_v2.py

smoke:
	cd $(SOURCE_DIR) && ../$(VENV_PYTHON) code/extended.py --stage pilot --backend scipy --method cuts --seeds 1 --limit 30 --out runs/smoke

clean-runs:
	@echo "Không tự động xóa checkpoint. Hãy xóa thư mục cụ thể trong Beamspace_V4/runs khi chắc chắn không cần khôi phục."
