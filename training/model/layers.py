"""RMSNorm, RoPE, grouped-query attention and SwiGLU."""

from __future__ import annotations

import torch
from torch import Tensor, nn
from torch.nn import functional as F


class RMSNorm(nn.Module):
    def __init__(self, dim: int, eps: float = 1e-5) -> None:
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(dim))

    def forward(self, x: Tensor) -> Tensor:
        variance = x.pow(2).mean(dim=-1, keepdim=True)
        return self.weight * (x * torch.rsqrt(variance + self.eps))


def rope_tables(
    seq_len: int, head_dim: int, device: torch.device, base: float = 10_000.0
) -> tuple[Tensor, Tensor]:
    half = head_dim // 2
    frequencies = 1.0 / (base ** (torch.arange(0, half, device=device).float() / half))
    positions = torch.arange(seq_len, device=device).float()
    angles = torch.outer(positions, frequencies)
    cos = angles.cos().repeat_interleave(2, dim=-1)
    sin = angles.sin().repeat_interleave(2, dim=-1)
    return cos, sin


def apply_rope(x: Tensor, cos: Tensor, sin: Tensor, offset: int = 0) -> Tensor:
    """Rotate the last dimension in pairs; ``x`` is ``[B, H, S, D]``."""

    seq_len = x.shape[-2]
    cos = cos[offset : offset + seq_len].view(1, 1, seq_len, -1)
    sin = sin[offset : offset + seq_len].view(1, 1, seq_len, -1)
    even, odd = x[..., 0::2], x[..., 1::2]
    rotated = torch.stack((-odd, even), dim=-1).flatten(-2)
    return x * cos + rotated * sin


class GroupedQueryAttention(nn.Module):
    def __init__(self, dim: int, query_heads: int, kv_heads: int, head_dim: int) -> None:
        super().__init__()
        if query_heads * head_dim != dim:
            raise ValueError("query head geometry does not match d_model")
        if query_heads % kv_heads:
            raise ValueError("query heads must be divisible by kv heads")
        self.query_heads = query_heads
        self.kv_heads = kv_heads
        self.head_dim = head_dim
        self.q_proj = nn.Linear(dim, dim, bias=False)
        self.k_proj = nn.Linear(dim, kv_heads * head_dim, bias=False)
        self.v_proj = nn.Linear(dim, kv_heads * head_dim, bias=False)
        self.out_proj = nn.Linear(dim, dim, bias=False)

    def _split(self, tensor: Tensor, heads: int) -> Tensor:
        batch, seq, _ = tensor.shape
        return tensor.view(batch, seq, heads, self.head_dim).transpose(1, 2)

    def forward(
        self,
        x: Tensor,
        *,
        cos: Tensor,
        sin: Tensor,
        offset: int = 0,
        causal: bool = False,
        attention_mask: Tensor | None = None,
        cache: tuple[Tensor, Tensor] | None = None,
        cross: tuple[Tensor, Tensor] | None = None,
    ) -> tuple[Tensor, tuple[Tensor, Tensor] | None]:
        batch, seq, _ = x.shape
        q = self._split(self.q_proj(x), self.query_heads)
        if cross is None:
            k = self._split(self.k_proj(x), self.kv_heads)
            v = self._split(self.v_proj(x), self.kv_heads)
            k = apply_rope(k, cos, sin, offset)
            q = apply_rope(q, cos, sin, offset)
            if cache is not None:
                past_k, past_v = cache
                k = torch.cat((past_k, k), dim=2)
                v = torch.cat((past_v, v), dim=2)
            cache_k, cache_v = k, v
        else:
            k, v = cross
            cache_k, cache_v = k, v
        kv_len = k.shape[2]
        q_per_kv = self.query_heads // self.kv_heads
        k = k.repeat_interleave(q_per_kv, dim=1)
        v = v.repeat_interleave(q_per_kv, dim=1)
        scores = torch.matmul(q, k.transpose(-2, -1)) / (self.head_dim**0.5)
        if causal:
            query_positions = torch.arange(offset, offset + seq, device=x.device).view(-1, 1)
            key_positions = torch.arange(kv_len, device=x.device).view(1, -1)
            scores = scores.masked_fill(key_positions > query_positions, float("-inf"))
        if attention_mask is not None and not torch.onnx.is_in_onnx_export():
            mask = attention_mask.bool()
            scores = scores.masked_fill(~mask[:, None, None, :], float("-inf"))
        weights = F.softmax(scores, dim=-1)
        out = torch.matmul(weights, v).transpose(1, 2).reshape(batch, seq, -1)
        output = self.out_proj(out)
        new_cache = (cache_k, cache_v) if cross is None else None
        return output, new_cache


class SwiGLU(nn.Module):
    def __init__(self, dim: int, hidden: int) -> None:
        super().__init__()
        self.gate = nn.Linear(dim, hidden, bias=False)
        self.up = nn.Linear(dim, hidden, bias=False)
        self.down = nn.Linear(hidden, dim, bias=False)

    def forward(self, x: Tensor) -> Tensor:
        return self.down(F.silu(self.gate(x)) * self.up(x))
