"""
Módulo NLP — HU-CHECK UTS (Sprint 1+)

Expone:
  evaluate(texto)  → dict con score, banda, hallazgos y scores por dimensión
  HURuleSet        → conjunto de matchers spaCy reutilizables
"""

from app.nlp.evaluator import evaluate
from app.nlp.rules import HURuleSet

__all__ = ["evaluate", "HURuleSet"]
