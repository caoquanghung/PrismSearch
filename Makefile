STUDENT_ID ?= 24125010
PYTHON ?= .venv/bin/python
UV ?= uv

.PHONY: help setup setup-ml seed index index-mock backend frontend test lint package clean

help:
	@echo "PrismSearch — Developer Commands"
	@echo "  make setup        Create Python 3.12 .venv (core + test deps) & install frontend npm packages"
	@echo "  make setup-ml     Install PyTorch + OpenCLIP for Apple Silicon MPS semantic retrieval"
	@echo "  make seed         Generate synthetic offline demo images + metadata in data/"
	@echo "  make index-mock   Build persistent vector index using lightweight mock encoder"
	@echo "  make index        Build persistent vector index using configured encoder (OpenCLIP/auto)"
	@echo "  make backend      Run FastAPI server on http://127.0.0.1:8000 (hot reload)"
	@echo "  make frontend     Run Vite React UI on http://127.0.0.1:5173"
	@echo "  make test         Run backend pytest suite + frontend TypeScript typecheck"
	@echo "  make package      Create clean submission archive dist/$(STUDENT_ID).zip"

setup:
	$(UV) venv --python 3.12 .venv
	$(UV) pip install --python $(PYTHON) -e "backend[dev]"
	cd frontend && npm install

setup-ml:
	$(UV) pip install --python $(PYTHON) -e "backend[ml,dev]"

seed:
	$(PYTHON) scripts/seed_demo_data.py

index-mock:
	PRISM_ENCODER_BACKEND=mock $(PYTHON) scripts/build_index.py

index:
	$(PYTHON) scripts/build_index.py

backend:
	PYTHONPATH=backend $(PYTHON) -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

frontend:
	cd frontend && npm run dev

test:
	PYTHONPATH=backend $(PYTHON) -m pytest backend/tests -v
	cd frontend && npm run typecheck

package:
	$(PYTHON) scripts/package_submission.py --student-id $(STUDENT_ID)

clean:
	rm -rf dist/ frontend/dist/ backend/.pytest_cache/
