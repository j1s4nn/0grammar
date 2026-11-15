"""Frozen architecture constants for 0grammar-nano."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelConfig:
    vocab_size: int = 16_384
    d_model: int = 512
    encoder_layers: int = 8
    decoder_layers: int = 2
    query_heads: int = 8
    kv_heads: int = 4
    head_dim: int = 64
    ffn_hidden: int = 2_048
    max_positions: int = 2_048
    tasks: int = 4
    edit_classes: int = 8
    vibe_classes: int = 6
    topic_classes: int = 12
    tone_classes: int = 20
    dropout: float = 0.0

    def __post_init__(self) -> None:
        if self.query_heads * self.head_dim != self.d_model:
            raise ValueError("query_heads * head_dim must equal d_model")
        if self.query_heads % self.kv_heads:
            raise ValueError("query_heads must be a multiple of kv_heads")
        if self.vocab_size != 16_384:
            raise ValueError("the vocabulary is frozen at 16,384")

    @property
    def kv_dim(self) -> int:
        return self.kv_heads * self.head_dim
