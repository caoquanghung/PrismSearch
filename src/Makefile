STUDENT_ID ?= 24125010
PYTHON ?= .venv/bin/python
UV ?= uv

.PHONY: help setup setup-ml seed dataset-local index index-mock eval backend frontend test package clean

help:
	@echo "PrismSearch — Developer Commands"
	@echo "  make setup         Create Python 3.12 .venv (core + Qdrant + OpenCV + dev) & install npm packages"
	@echo "  make setup-ml      Install PyTorch + OpenCLIP for local MPS/CPU SigLIP semantic retrieval"
	@echo "  make seed          Generate 12 synthetic offline demo images"
	@echo "  make dataset-local Download ~160 real labeled multi-topic photos via Openverse API"
	@echo "  make index-mock    Build Embedded Qdrant index using lightweight mock encoder"
	@echo "  make index         Build Embedded Qdrant multi-vector index (photo + edge + bm25)"
	@echo "  make eval          Run quantitative IR ablation benchmark (R@K, mAP@10, latency)"
	@echo "  make backend       Run FastAPI server on http://127.0.0.1:8000"
	@echo "  make frontend      Run Vite React UI on http://127.0.0.1:5173"
	@echo "  make test          Run backend pytest suite + frontend TypeScript typecheck"
	@echo "  make package       Create clean submission archive ../dist/$(STUDENT_ID).zip"

setup:
	$(UV) venv --python 3.12 .venv
	$(UV) pip install --python $(PYTHON) -e "backend[dev]"
	cd frontend && npm install

setup-ml:
	$(UV) pip install --python $(PYTHON) -e "backend[ml,dev]"

seed:
	$(PYTHON) scripts/seed_demo_data.py

dataset-local:
	$(PYTHON) scripts/download_dataset.py --openverse-per-topic 16

index-mock:
	PRISM_ENCODER_BACKEND=mock $(PYTHON) scripts/build_index.py

index:
	$(PYTHON) scripts/build_index.py

eval:
	$(PYTHON) scripts/evaluate_retrieval.py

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
	rm -rf ../dist/ frontend/dist/ backend/.pytest_cache/
