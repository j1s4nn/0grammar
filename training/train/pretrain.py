"""Resumable MLM + denoising pre-training for 0grammar-nano."""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import torch
from torch.nn import functional as F

from ..model.model import ZeroGrammarModel
from ..tokenizer.runtime import DEFAULT_ARTIFACT, ZeroGrammarTokenizer
from .checkpoint import load, restore_milestone, save
from .config import TrainConfig, resolve_out, seed_everything
from .data import PretrainBatcher, move
from .keepalive import Keepalive


def lr_lambda(step: int, warmup: int, total: int) -> float:
    if step < warmup:
        return step / max(1, warmup)
    progress = (step - warmup) / max(1, total - warmup)
    return 0.5 * (1.0 + math.cos(math.pi * min(1.0, progress)))


def run(config: TrainConfig) -> dict[str, object]:
    seed_everything(config.seed)
    out = resolve_out(config)
    tokenizer = ZeroGrammarTokenizer.load(DEFAULT_ARTIFACT)
    model = ZeroGrammarModel().train()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=config.lr, weight_decay=config.weight_decay, betas=(0.9, 0.95)
    )
    scheduler = torch.optim.lr_scheduler.LambdaLR(
        optimizer, lambda step: lr_lambda(step, config.warmup_steps, config.max_steps)
    )
    if config.hf_repo and not (out / "latest.pt").exists():
        restored = restore_milestone(out, config.hf_repo, config.hf_token_env)
        if restored:
            print(json.dumps({"restored_from_hf": restored}), flush=True)
    resumed = load(out, model=model, optimizer=optimizer) if config.resume else {"step": 0}
    start_step = int(resumed.get("step", 0))
    batcher = PretrainBatcher(
        tokenizer,
        shards=config.wikipedia_shards,
        seq_len=config.seq_len,
        batch_size=config.batch_size,
        mask_probability=config.mask_probability,
        seed=config.seed + start_step,
        max_lines=config.max_lines,
    )
    keepalive = Keepalive(out / "heartbeat.json", interval=config.keepalive_seconds)
    keepalive.start()
    log_path = out / "train_log.jsonl"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    started = time.time()
    step = start_step
    last_loss = float("nan")
    optimizer.zero_grad(set_to_none=True)

    while step < config.max_steps and (time.time() - started) < config.max_hours * 3600:
        micro: list = []
        for _ in range(config.grad_accum):
            batch = batcher.batch()
            if batch is None:
                break
            micro.append(move(batch, device))
        if not micro:
            break
        total_loss = 0.0
        total_mlm = 0.0
        total_dec = 0.0
        for batch in micro:
            with torch.autocast(
                "cuda", dtype=torch.bfloat16, enabled=config.bf16 and device.type == "cuda"
            ):
                encoded = model.forward_encoder(
                    batch.input_ids, batch.attention_mask, batch.task_id
                )
                hidden = encoded["hidden"]
                masked = batch.input_ids == 3
                mlm_logits = model.lm_head(hidden[masked])
                mlm_labels = batch.original_ids[masked]
                mlm_loss = F.cross_entropy(mlm_logits, mlm_labels)
                cross_k, cross_v = model.decoder_prefill(hidden.float(), batch.attention_mask)
                logits = model.decoder_full(
                    batch.decoder_input_ids, cross_k, cross_v, batch.attention_mask
                )
                decoder_loss = F.cross_entropy(
                    logits.reshape(-1, logits.shape[-1]),
                    batch.labels.reshape(-1),
                    ignore_index=-100,
                )
                loss = (mlm_loss + decoder_loss) / len(micro)
            loss.backward()
            total_loss += float(loss.detach())
            total_mlm += float(mlm_loss.detach())
            total_dec += float(decoder_loss.detach())
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        scheduler.step()
        optimizer.zero_grad(set_to_none=True)
        step += 1
        last_loss = total_loss
        keepalive.update(
            step=step,
            loss=total_loss,
            mlm_loss=total_mlm,
            decoder_loss=total_dec,
            elapsed=time.time() - started,
        )
        if step % config.log_every == 0:
            record = {
                "step": step,
                "loss": round(last_loss, 6),
                "mlm_loss": round(total_mlm, 6),
                "decoder_loss": round(total_dec, 6),
                "lr": optimizer.param_groups[0]["lr"],
                "elapsed": round(time.time() - started, 1),
            }
            with log_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record) + "\n")
        if step % config.checkpoint_every == 0:
            save(
                out,
                step=step,
                model=model,
                optimizer=optimizer,
                config=config.save(),
                loss=last_loss,
                milestone_every=config.milestone_every,
                hf_repo=config.hf_repo,
                hf_token_env=config.hf_token_env,
            )
    save(
        out,
        step=step,
        model=model,
        optimizer=optimizer,
        config=config.save(),
        loss=last_loss,
        milestone_every=config.milestone_every,
        hf_repo=config.hf_repo,
        hf_token_env=config.hf_token_env,
    )
    keepalive.stop()
    result = {
        "step": step,
        "loss": last_loss,
        "seconds": round(time.time() - started, 1),
        "out": str(out),
    }
    (out / "last_run.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--grad-accum", type=int, default=4)
    parser.add_argument("--seq-len", type=int, default=256)
    parser.add_argument("--max-steps", type=int, default=200_000)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--out-dir", default="data/train")
    parser.add_argument("--wikipedia-shards", type=int, default=21)
    parser.add_argument("--max-lines", type=int, default=None)
    parser.add_argument("--hf-repo", default=None)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    config = TrainConfig(
        batch_size=2 if args.smoke else args.batch_size,
        grad_accum=1 if args.smoke else args.grad_accum,
        seq_len=64 if args.smoke else args.seq_len,
        max_steps=6 if args.smoke else args.max_steps,
        checkpoint_every=2 if args.smoke else 500,
        log_every=1 if args.smoke else 10,
        out_dir=args.out_dir if not args.smoke else str(Path(args.out_dir) / "smoke"),
        wikipedia_shards=args.wikipedia_shards,
        max_lines=args.max_lines,
        bf16=not args.smoke,
        hf_repo=args.hf_repo,
    )
    print(json.dumps(run(config), indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
