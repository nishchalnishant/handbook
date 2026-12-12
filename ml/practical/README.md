---
module: "Practical"
topic: "README"
subtopic: "Runnable ML, DL, and LLM coding templates"
prerequisites: ["../03-classical-ml/README.md", "../05-deep-learning-core/README.md"]
difficulty: "intermediate"
tags: ["ml", "practical", "pytorch", "sklearn", "coding-interview"]
status: "unread"
---

# Practical ML, DL & LLM Coding Reference

Runnable end-to-end scripts, standard workflows, and rapid-recall cheat sheets for live ML coding rounds.

## Folder & File Map

| Resource | Covers | Entry Point |
|---|---|---|
| `ml/` | Regression, classification, imbalanced pipelines, FastAPI serving | [ml/01_regression_pipeline.py](ml/01_regression_pipeline.py) · [ml/imports_cheatsheet.py](ml/imports_cheatsheet.py) |
| `dl/` | PyTorch MLP/CNN/LSTM, detection, UNet, time series, AE, GAN, from-scratch fundamentals | [dl/01_cnn_image_classification.py](dl/01_cnn_image_classification.py) · [dl/11_from_scratch_fundamentals.py](dl/11_from_scratch_fundamentals.py) |
| `llm/` | Text classification, NER, summarization, RAG, LoRA, ReAct agents, tool calling, MCP, RAGAS, FastAPI serving | [llm/rag_standard_workflow.py](llm/rag_standard_workflow.py) · [llm/mcp_server_standard_workflow.py](llm/mcp_server_standard_workflow.py) |
| `files/` | EA SDE-2 Round 3 production moderation scenario + islands variants + tradeoffs | [files/README.md](files/README.md) |
| Standard Workflows | Single-file copy-paste interview skeletons | [sklearn_standard_workflow.py](sklearn_standard_workflow.py) · [pytorch_standard_workflow.py](pytorch_standard_workflow.py) |
| Cheat Sheets | Quick syntax & debugging checklists | [sklearn_cheatsheet.md](sklearn_cheatsheet.md) · [pytorch_cheatsheet.md](pytorch_cheatsheet.md) |
| Dependencies | Python environment packages | [requirements.txt](requirements.txt) |

## End-to-end flow (say this out loud in interviews)

1. **Problem framing** — regression vs classification? metric? business cost of FP vs FN?
2. **EDA** — missing values, leakage, class balance, feature types
3. **Train/val/test split** — stratify for classification; time-based split for temporal data
4. **Preprocessing inside Pipeline** — fit on train only
5. **Baseline model** — linear/logistic first, then boost trees / neural net
6. **Evaluate** — right metric (MAE, F1, PR-AUC for imbalance)
7. **Tune** — hyperparams + threshold (imbalanced)
8. **Serialize** — joblib / torch.save / save_pretrained
9. **Serve** — FastAPI, health check, batch inference, monitoring

## Model selection quick reference

| Scenario | First choice | Why |
|----------|-------------|-----|
| Tabular regression | XGBoost / LightGBM | SOTA on structured data |
| Tabular classification | XGBoost / Logistic | interpretable baseline → strong model |
| Imbalanced tabular | class_weight + PR-AUC | accuracy lies |
| Image classification | ResNet + transfer learning | needs less data |
| Text classification | DistilBERT fine-tune | fast, accurate, cheap inference |
| Text generation | Llama + LoRA | full fine-tune too expensive |
| High-throughput LLM | vLLM + quantization | production scale |

## Key imports to memorize

```python
# ML
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.metrics import f1_score, mean_absolute_error, average_precision_score
from imblearn.pipeline import Pipeline as ImbPipeline
from imblearn.over_sampling import SMOTE
import joblib

# DL
import torch, torch.nn as nn
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms, models

# LLM
from transformers import AutoTokenizer, AutoModelForSequenceClassification, Trainer, TrainingArguments
from peft import LoraConfig, get_peft_model
from datasets import Dataset
```

## Install

```bash
pip install -r requirements.txt
```

## Related Layers

- [14-projects](../14-projects/README.md) — full multi-file project templates and interview smoke tests
- [15-interview-prep](../15-interview-prep/README.md) — coding patterns, drills, and system design prep
- [ai-engineering/labs](../../ai-engineering/labs/README.md) — pure-Python/NumPy LLM labs (BPE, GQA, LoRA, hybrid RAG, evals)
