"""PhysHorizon's versioned IR and evaluation interfaces."""

__version__ = "0.19.0"

from .ir import Artifact, ArtifactRef, Bundle
from .engine import evaluate, replay
from .acceptance import policy
from .migration import revise_bundle, with_acceptance
from .scenario import Formula, Vocabulary
from .calculus import ErrorTransformer

__all__ = ["Artifact", "ArtifactRef", "Bundle", "evaluate", "replay", "policy", "revise_bundle", "with_acceptance",
           "Formula", "Vocabulary", "ErrorTransformer", "__version__"]

# Reuse interfaces are deterministic tools for callers, not an agent runtime.
from .discovery import ResourceDescriptor, ResourceIndex, installed_index
from .provenance import StatementLedger
__all__ += ["ResourceDescriptor", "ResourceIndex", "installed_index", "StatementLedger"]
