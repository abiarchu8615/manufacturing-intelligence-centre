"""Stage 9F.2: role selection only; no model calls."""
from dataclasses import dataclass
from types import MappingProxyType
from enum import Enum
class Mode(str, Enum):
    ORIGINAL = 'original_c02'
    EXPERT = 'enhanced_expert'
@dataclass(frozen=True)
class Role:
    label: str
    instruction: str
ROLES = MappingProxyType({
    'qa': Role('QA Expert', 'Focus on documented inspection requirements, acceptance criteria, quality records and non-conformance procedures.'),
    'maintenance': Role('Maintenance Technician', 'Focus on documented maintenance, troubleshooting, preventive maintenance and safety requirements.'),
    'sop': Role('SOP / Process Expert', 'Focus on documented procedure sequences, operating requirements and responsibilities.'),
    'general': Role('General Manufacturing Knowledge', 'Explain manufacturing information supported by the retrieved documentation.')})
GROUNDING = 'Use retrieved evidence only. Do not invent specifications. State when evidence is insufficient. Identify supporting evidence. Verify safety-critical information against approved documents.'
@dataclass(frozen=True)
class Selection:
    mode: Mode
    role: str | None = None
    def __post_init__(self):
        if not isinstance(self.mode, Mode): raise ValueError('Invalid mode')
        if self.mode is Mode.ORIGINAL and self.role is not None: raise ValueError('Original mode cannot carry a role')
        if self.mode is Mode.EXPERT and self.role not in ROLES: raise ValueError('Select a valid expert role')
    def metadata(self):
        return {'mode': self.mode.value, 'role': self.role, 'generation_enabled': self.mode is Mode.ORIGINAL}
def dispatch(backend, question, selection):
    if not isinstance(selection, Selection): raise ValueError('Invalid selection')
    if not isinstance(question, str) or not question.strip(): raise ValueError('Empty question')
    if selection.mode is Mode.EXPERT:
        return {'status':'ENHANCED_GENERATION_GATED', **selection.metadata()}
    return backend.ask(question)
