"""Distilled entailment verifier (≤8 M parameters).

The P2 module is architecture only; P3 trains it. It scores whether the rewritten sentence entails
the original. The Rust solver also runs the deterministic invariance checks before this head.
"""

from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import Tensor, nn


@dataclass(frozen=True)
class VerifierConfig:
    vocab_size: int = 16_384
    d_model: int = 256
    layers: int = 2
    heads: int = 4
    ffn: int = 1_024
    max_positions: int = 512


class Verifier(nn.Module):
    def __init__(self, config: VerifierConfig | None = None) -> None:
        super().__init__()
        self.config = config or VerifierConfig()
        c = self.config
        self.token = nn.Embedding(c.vocab_size, c.d_model)
        self.segment = nn.Embedding(2, c.d_model)
        self.position = nn.Embedding(c.max_positions, c.d_model)
        layer = nn.TransformerEncoderLayer(
            d_model=c.d_model,
            nhead=c.heads,
            dim_feedforward=c.ffn,
            dropout=0.0,
            activation="gelu",
            batch_first=True,
            norm_first=True,
        )
        self.encoder = nn.TransformerEncoder(layer, num_layers=c.layers)
        self.norm = nn.LayerNorm(c.d_model)
        self.classifier = nn.Linear(c.d_model, 2)

    def forward(self, input_ids: Tensor, attention_mask: Tensor) -> Tensor:
        batch, seq = input_ids.shape
        positions = torch.arange(seq, device=input_ids.device).unsqueeze(0).expand(batch, -1)
        segments = torch.zeros_like(input_ids)
        segments[:, seq // 2 :] = 1
        x = self.token(input_ids) + self.segment(segments) + self.position(positions)
        hidden = self.encoder(x, src_key_padding_mask=~attention_mask.bool())
        pooled = (hidden * attention_mask.unsqueeze(-1)).sum(1) / attention_mask.sum(
            1, keepdim=True
        )
        return self.classifier(self.norm(pooled))

    def count_parameters(self) -> int:
        return sum(parameter.numel() for parameter in self.parameters() if parameter.requires_grad)
