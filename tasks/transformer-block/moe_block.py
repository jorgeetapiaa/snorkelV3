"""Skeleton for a Mixture-of-Experts Transformer block.

Tests expect you to implement a prenorm-style Transformer block whose feed-forward
sub-layer is a top-2 Mixture-of-Experts router. The router must respect per-expert
capacity, drop overflowing assignments, expose routing statistics, and return a
load-balancing auxiliary loss.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import torch
from torch import nn


@dataclass
class MoETransformerConfig:
    """Hyper-parameters for the block."""

    model_dim: int = 64
    num_heads: int = 4
    ff_hidden_dim: int = 128
    num_experts: int = 4
    expert_capacity: int = 8
    router_noise_std: float = 0.0
    dropout: float = 0.0

    def __post_init__(self) -> None:
        if self.model_dim % self.num_heads != 0:
            msg = (
                "model_dim must be divisible by num_heads for multi-head attention. "
                f"Got model_dim={self.model_dim}, num_heads={self.num_heads}."
            )
            raise ValueError(msg)


@dataclass
class RouterStats:
    """Container returned by the router so tests can inspect utilization."""

    tokens_per_expert: torch.Tensor
    dropped_assignments: torch.Tensor
    top_indices: torch.Tensor
    top_gates: torch.Tensor
    capacity: int


@dataclass
class MoETransformerOutput:
    """Structured output of the transformer block."""

    hidden_states: torch.Tensor
    aux_loss: torch.Tensor
    router_stats: RouterStats


class MoETransformerBlock(nn.Module):
    """Placeholder implementation that must be replaced by the agent."""

    def __init__(self, config: MoETransformerConfig) -> None:
        super().__init__()
        self.config = config
        raise NotImplementedError("Implement the attention layers and MoE router.")

    def forward(
        self,
        hidden_states: torch.Tensor,
        attention_mask: Optional[torch.Tensor] = None,
    ) -> MoETransformerOutput:
        raise NotImplementedError("Return MoETransformerOutput once implemented.")

