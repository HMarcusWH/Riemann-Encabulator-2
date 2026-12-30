"""Exact Python client for the standalone Encabulator proof verifier."""

from ._client import (
    ConditionalVerificationReceipt,
    ConditionalVerificationResult,
    ProofVerifier,
    VerificationReceipt,
    VerificationResult,
    VerificationStatus,
    VerifierError,
    VerifierInvocationError,
    VerifierProtocolError,
    VerifierTimeout,
)
from .solver import (
    SolverCapabilities,
    SolverReview,
    review_calculus,
    review_composition,
    solver_capabilities,
)
from .manifest import pack_manifest, replay_manifest
from ._wire import canonical_bytes, filter_bounds_goal, filter_goal, rational
from .source_interval import (
    SourceIntegralLimits,
    SourceIntegralResult,
    VerifiedSourceIntegral,
    verify_polynomial_source_integral,
)

__all__ = [
    "ConditionalVerificationReceipt",
    "ConditionalVerificationResult",
    "ProofVerifier",
    "SolverCapabilities",
    "SolverReview",
    "SourceIntegralLimits",
    "SourceIntegralResult",
    "VerificationReceipt",
    "VerificationResult",
    "VerificationStatus",
    "VerifiedSourceIntegral",
    "VerifierError",
    "VerifierInvocationError",
    "VerifierProtocolError",
    "VerifierTimeout",
    "canonical_bytes",
    "filter_bounds_goal",
    "filter_goal",
    "pack_manifest",
    "replay_manifest",
    "rational",
    "review_calculus",
    "review_composition",
    "solver_capabilities",
    "verify_polynomial_source_integral",
]
