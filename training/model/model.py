"""0grammar-nano encoder-decoder and contract heads."""

from __future__ import annotations

import math

import torch
from torch import Tensor, nn

from .config import ModelConfig
from .layers import GroupedQueryAttention, RMSNorm, SwiGLU, rope_tables


class EncoderLayer(nn.Module):
    def __init__(self, config: ModelConfig) -> None:
        super().__init__()
        self.norm1 = RMSNorm(config.d_model)
        self.attention = GroupedQueryAttention(
            config.d_model, config.query_heads, config.kv_heads, config.head_dim
        )
        self.norm2 = RMSNorm(config.d_model)
        self.ffn = SwiGLU(config.d_model, config.ffn_hidden)

    def forward(self, x: Tensor, cos: Tensor, sin: Tensor, mask: Tensor | None) -> Tensor:
        attended, _ = self.attention(self.norm1(x), cos=cos, sin=sin, attention_mask=mask)
        x = x + attended
        return x + self.ffn(self.norm2(x))


class DecoderLayer(nn.Module):
    def __init__(self, config: ModelConfig) -> None:
        super().__init__()
        self.norm1 = RMSNorm(config.d_model)
        self.self_attention = GroupedQueryAttention(
            config.d_model, config.query_heads, config.kv_heads, config.head_dim
        )
        self.norm2 = RMSNorm(config.d_model)
        self.cross_attention = GroupedQueryAttention(
            config.d_model, config.query_heads, config.kv_heads, config.head_dim
        )
        self.norm3 = RMSNorm(config.d_model)
        self.ffn = SwiGLU(config.d_model, config.ffn_hidden)

    def forward(
        self,
        x: Tensor,
        *,
        cos: Tensor,
        sin: Tensor,
        offset: int = 0,
        self_cache: tuple[Tensor, Tensor] | None = None,
        cross: tuple[Tensor, Tensor] | None = None,
        encoder_mask: Tensor | None = None,
    ) -> tuple[Tensor, tuple[Tensor, Tensor]]:
        attended, new_cache = self.self_attention(
            self.norm1(x),
            cos=cos,
            sin=sin,
            offset=offset,
            causal=True,
            cache=self_cache,
        )
        assert new_cache is not None
        x = x + attended
        crossed, _ = self.cross_attention(
            self.norm2(x), cos=cos, sin=sin, cross=cross, attention_mask=encoder_mask
        )
        x = x + crossed
        return x + self.ffn(self.norm3(x)), new_cache


class ZeroGrammarModel(nn.Module):
    def __init__(self, config: ModelConfig | None = None) -> None:
        super().__init__()
        self.config = config or ModelConfig()
        c = self.config
        self.embedding = nn.Embedding(c.vocab_size, c.d_model)
        self.task_embedding = nn.Embedding(c.tasks, c.d_model)
        nn.init.normal_(self.embedding.weight, mean=0.0, std=0.02)
        nn.init.normal_(self.task_embedding.weight, mean=0.0, std=0.02)
        self.encoder = nn.ModuleList(EncoderLayer(c) for _ in range(c.encoder_layers))
        self.encoder_norm = RMSNorm(c.d_model)
        self.decoder = nn.ModuleList(DecoderLayer(c) for _ in range(c.decoder_layers))
        self.decoder_norm = RMSNorm(c.d_model)
        self.lm_head = nn.Linear(c.d_model, c.vocab_size, bias=False)
        self.lm_head.weight = self.embedding.weight

        self.pooled_proj = nn.Linear(c.d_model, c.d_model, bias=False)
        self.edit_head = nn.Linear(c.d_model, c.edit_classes, bias=True)
        self.error_head = nn.Linear(c.d_model, 1, bias=True)
        self.spell_head = nn.Linear(c.d_model, 2, bias=True)
        self.fullform_head = nn.Linear(c.d_model, 3, bias=True)
        self.namecase_head = nn.Linear(c.d_model, 2, bias=True)
        self.vibe_head = nn.Linear(c.d_model, c.vibe_classes, bias=True)
        self.topic_head = nn.Linear(c.d_model, c.topic_classes, bias=True)
        self.tense_head = nn.Linear(c.d_model, 3, bias=True)
        self.phrase_head = nn.Linear(c.d_model, 2, bias=True)
        self.tone_head = nn.Linear(c.d_model, c.tone_classes, bias=True)
        self._rope_cache: tuple[Tensor, Tensor] | None = None

    def _rope(self, device: torch.device) -> tuple[Tensor, Tensor]:
        if self._rope_cache is None or self._rope_cache[0].device != device:
            self._rope_cache = rope_tables(self.config.max_positions, self.config.head_dim, device)
        return self._rope_cache

    def forward_encoder(
        self, input_ids: Tensor, attention_mask: Tensor, task_id: Tensor
    ) -> dict[str, Tensor]:
        c = self.config
        cos, sin = self._rope(input_ids.device)
        x = self.embedding(input_ids) * math.sqrt(c.d_model)
        x = x + self.task_embedding(task_id).unsqueeze(1)
        x = x * attention_mask.unsqueeze(-1).float()
        for layer in self.encoder:
            x = layer(x, cos, sin, attention_mask)
        hidden = self.encoder_norm(x)
        mask = attention_mask.unsqueeze(-1).float()
        pooled = (hidden * mask).sum(1) / mask.sum(1).clamp_min(1.0)
        pooled = self.pooled_proj(pooled)
        return {
            "hidden": hidden,
            "pooled": pooled,
            "edit_logits": self.edit_head(hidden),
            "err_prob": torch.sigmoid(self.error_head(hidden)),
            "spell_logits": self.spell_head(hidden),
            "fullform_logits": self.fullform_head(hidden),
            "namecase_logits": self.namecase_head(hidden),
            "vibe_logits": self.vibe_head(pooled),
            "topic_logits": self.topic_head(pooled),
            "tense_logits": self.tense_head(hidden),
            "phrase_logits": self.phrase_head(hidden),
            "tone_logits": self.tone_head(pooled),
        }

    def decoder_prefill(
        self, encoder_hidden: Tensor, encoder_mask: Tensor
    ) -> tuple[Tensor, Tensor]:
        c = self.config
        encoder_hidden = encoder_hidden.float()
        cross_k: list[Tensor] = []
        cross_v: list[Tensor] = []
        for layer in self.decoder:
            attention = layer.cross_attention
            batch, seq, _ = encoder_hidden.shape
            k = (
                attention.k_proj(encoder_hidden)
                .view(batch, seq, c.kv_heads, c.head_dim)
                .transpose(1, 2)
            )
            v = (
                attention.v_proj(encoder_hidden)
                .view(batch, seq, c.kv_heads, c.head_dim)
                .transpose(1, 2)
            )
            mask = encoder_mask[:, None, :, None]
            cross_k.append((k * mask).half())
            cross_v.append((v * mask).half())
        return torch.stack(cross_k), torch.stack(cross_v)

    def _embed_step(self, input_ids: Tensor) -> Tensor:
        return self.embedding(input_ids) * math.sqrt(self.config.d_model)

    def decoder_full(
        self, input_ids: Tensor, cross_k: Tensor, cross_v: Tensor, encoder_mask: Tensor
    ) -> Tensor:
        cos, sin = self._rope(input_ids.device)
        x = self._embed_step(input_ids)
        for index, layer in enumerate(self.decoder):
            attended, _ = layer.self_attention(layer.norm1(x), cos=cos, sin=sin, causal=True)
            x = x + attended
            crossed, _ = layer.cross_attention(
                layer.norm2(x),
                cos=cos,
                sin=sin,
                cross=(cross_k[index].float(), cross_v[index].float()),
                attention_mask=encoder_mask,
            )
            x = x + crossed
            x = x + layer.ffn(layer.norm3(x))
        return self.lm_head(self.decoder_norm(x))

    def decoder_step(
        self,
        input_ids: Tensor,
        self_k: Tensor,
        self_v: Tensor,
        cross_k: Tensor,
        cross_v: Tensor,
        position: Tensor,
        encoder_mask: Tensor | None = None,
    ) -> tuple[Tensor, Tensor, Tensor]:
        cos, sin = self._rope(input_ids.device)
        offset = int(position[0, 0].item())
        x = self._embed_step(input_ids)
        next_k: list[Tensor] = []
        next_v: list[Tensor] = []
        for index, layer in enumerate(self.decoder):
            attended, cache = layer.self_attention(
                layer.norm1(x),
                cos=cos,
                sin=sin,
                offset=offset,
                causal=True,
                cache=(self_k[index].float(), self_v[index].float()),
            )
            assert cache is not None
            next_k.append(cache[0])
            next_v.append(cache[1])
            x = x + attended
            crossed, _ = layer.cross_attention(
                layer.norm2(x),
                cos=cos,
                sin=sin,
                cross=(cross_k[index].float(), cross_v[index].float()),
                attention_mask=encoder_mask,
            )
            x = x + crossed
            x = x + layer.ffn(layer.norm3(x))
        logits = self.lm_head(self.decoder_norm(x))
        return logits, torch.stack(next_k), torch.stack(next_v)

    def count_parameters(self) -> int:
        return sum(parameter.numel() for parameter in self.parameters() if parameter.requires_grad)
