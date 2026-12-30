"""Pure Python inference from fitted, bounded BKT transition and emission parameters."""
import json
import math
from copy import deepcopy
from pathlib import Path

with Path(__file__).with_name('parameters.json').open(encoding='utf-8') as _f:
    _MODEL=json.load(_f)
if _MODEL['schema']!=1:
    raise RuntimeError('Unsupported knowledge-tracing artifact')


def _params(skill_id):
    # A new topic is eligible for aggregate priors until trained on its own data.
    return _MODEL['topics'].get(skill_id,_MODEL['pooled'])


def _prob(value):
    if not isinstance(value,(float,int)) or isinstance(value,bool) or not math.isfinite(value) or not 0<=value<=1:
        raise ValueError('mastery must be a finite probability between 0 and 1')
    return float(value)


def initial_mastery(skill_id: str) -> float:
    return _params(skill_id)['initial']


def predict_correct(mastery: float, skill_id: str) -> float:
    """Forecast the answer before seeing it. Not the same quantity as mastery."""
    m=_prob(mastery); p=_params(skill_id)
    return m*(1-p['slip'])+(1-m)*p['guess']


def update_mastery(mastery: float, correct: bool, skill_id: str) -> float:
    """Condition on this single answer, then allow unmastered -> mastered learning."""
    if type(correct) is not bool:
        raise ValueError('correct must be a boolean')
    m=_prob(mastery); p=_params(skill_id); q=predict_correct(m,skill_id)
    posterior=m*(1-p['slip'])/q if correct else m*p['slip']/(1-q)
    return max(0.0,min(1.0,posterior+(1-posterior)*p['learn']))


def model_info() -> dict:
    """Artifact metadata and held-out estimates. No learner records or identifiers."""
    return deepcopy(_MODEL['metadata'])
