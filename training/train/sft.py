"""Multi-task SFT for FIX / VIBE / LEARN / EMOJI with tone-head supervision."""

from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

import torch
from torch.nn import functional as F

from ..model.model import ZeroGrammarModel
from ..tokenizer.runtime import DEFAULT_ARTIFACT, ZeroGrammarTokenizer
from ..tokenizer.spec import control_id
from .checkpoint import load, save
from .config import TrainConfig, resolve_out, seed_everything
from .keepalive import Keepalive

PAD = control_id("<pad>") or 0
BOS = control_id("<bos>") or 1
IGNORE = -100


def load_rows(directory: Path) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for path in sorted(directory.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line:
                row = json.loads(line)
                row["_source"] = path.stem
                rows.append(row)
    return rows


def task_example(row: dict[str, object]) -> tuple[str, str, int, int] | None:
    source = str(row["_source"])
    if source == "synthetic_gec":
        return str(row["input"]), str(row["output"]), 0, IGNORE
    if source == "vibe":
        return str(row["input"]), str(row["output"]), 1, IGNORE
    if source == "tone":
        tone = int(row["tone_id"]) - 24
        return str(row["input"]), str(row["output"]), 1, tone if 0 <= tone < 20 else IGNORE
    if source == "learn":
        return str(row["input"]), str(row["target"]), 2, IGNORE
    if source == "emoji" and row.get("label") == "appropriate":
        return str(row["input"]), f"{row['input']} {row['emoji']}", 1, IGNORE
    return None


class SFTBatcher:
    def __init__(
        self,
        tokenizer: ZeroGrammarTokenizer,
        rows: list[dict[str, object]],
        batch_size: int,
        seq_len: int,
        seed: int,
    ) -> None:
        self.tokenizer = tokenizer
        self.rows = rows
        self.batch_size = batch_size
        self.seq_len = seq_len
        self.rng = random.Random(seed)
        self.position = 0

    def batch(self):
        batch_rows: list[tuple[str, str, int, int]] = []
        while len(batch_rows) < self.batch_size:
            if self.position >= len(self.rows):
                self.rng.shuffle(self.rows)
                self.position = 0
            row = self.rows[self.position]
            self.position += 1
            example = task_example(row)
            if example is not None:
                batch_rows.append(example)
        sources = [self.tokenizer.prepare(item[0])[: self.seq_len] for item in batch_rows]
        targets = [self.tokenizer.prepare(item[1])[: self.seq_len] for item in batch_rows]
        src = self.tokenizer.raw.encode_batch(sources, add_special_tokens=False)
        tgt = self.tokenizer.raw.encode_batch(targets, add_special_tokens=False)
        src_ids = [encoding.ids for encoding in src]
        tgt_ids = [encoding.ids for encoding in tgt]
        width_in = max(1, max(len(ids) for ids in src_ids))
        width_out = max(1, max(len(ids) for ids in tgt_ids))
        input_ids = torch.full((len(batch_rows), width_in), PAD, dtype=torch.long)
        attention = torch.zeros((len(batch_rows), width_in), dtype=torch.long)
        labels = torch.full((len(batch_rows), width_out), IGNORE, dtype=torch.long)
        decoder_input = torch.full((len(batch_rows), width_out), PAD, dtype=torch.long)
        for index, (source_ids, target_ids) in enumerate(zip(src_ids, tgt_ids, strict=True)):
            input_ids[index, : len(source_ids)] = torch.tensor(source_ids)
            attention[index, : len(source_ids)] = 1
            labels[index, : len(target_ids)] = torch.tensor(target_ids)
            decoder_input[index, 0] = BOS
            if len(target_ids) > 1:
                decoder_input[index, 1 : len(target_ids)] = torch.tensor(target_ids[:-1])
        return {
            "input_ids": input_ids,
            "attention_mask": attention,
            "decoder_input_ids": decoder_input,
            "labels": labels,
            "task_id": torch.tensor([item[2] for item in batch_rows], dtype=torch.long),
            "tone_labels": torch.tensor([item[3] for item in batch_rows], dtype=torch.long),
        }


def run(config: TrainConfig, data_dir: Path) -> dict[str, object]:
    seed_everything(config.seed)
    out = resolve_out(config)
    tokenizer = ZeroGrammarTokenizer.load(DEFAULT_ARTIFACT)
    rows = load_rows(data_dir)
    if not rows:
        raise SystemExit(f"no SFT rows under {data_dir}")
    model = ZeroGrammarModel().train()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=config.lr, weight_decay=config.weight_decay
    )
    resumed = load(out, model=model, optimizer=optimizer) if config.resume else {"step": 0}
    step = int(resumed.get("step", 0))
    batcher = SFTBatcher(tokenizer, rows, config.batch_size, config.seq_len, config.seed + step)
    keepalive = Keepalive(out / "heartbeat.json", interval=config.keepalive_seconds)
    keepalive.start()
    log_path = out / "sft_log.jsonl"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    started = time.time()
    last = float("nan")
    while step < config.max_steps:
        batch = {key: value.to(device) for key, value in batcher.batch().items()}
        with torch.autocast(
            "cuda", dtype=torch.bfloat16, enabled=config.bf16 and device.type == "cuda"
        ):
            encoded = model.forward_encoder(
                batch["input_ids"], batch["attention_mask"], batch["task_id"]
            )
            hidden = encoded["hidden"].float()
            cross_k, cross_v = model.decoder_prefill(hidden, batch["attention_mask"])
            logits = model.decoder_full(
                batch["decoder_input_ids"], cross_k, cross_v, batch["attention_mask"]
            )
            lm_loss = F.cross_entropy(
                logits.reshape(-1, logits.shape[-1]),
                batch["labels"].reshape(-1),
                ignore_index=IGNORE,
            )
            tone_mask = batch["tone_labels"] != IGNORE
            tone_loss = torch.zeros((), device=device)
            if tone_mask.any():
                tone_loss = F.cross_entropy(
                    encoded["tone_logits"][tone_mask], batch["tone_labels"][tone_mask]
                )
            loss = lm_loss + 0.2 * tone_loss
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        optimizer.zero_grad(set_to_none=True)
        step += 1
        last = float(loss.detach())
        keepalive.update(step=step, loss=last, elapsed=time.time() - started)
        if step % config.log_every == 0:
            with log_path.open("a", encoding="utf-8") as handle:
                handle.write(
                    json.dumps(
                        {
                            "step": step,
                            "loss": round(last, 6),
                            "lm_loss": round(float(lm_loss.detach()), 6),
                            "tone_loss": round(float(tone_loss.detach()), 6),
                            "elapsed": round(time.time() - started, 1),
                        }
                    )
                    + "\n"
                )
        if step % config.checkpoint_every == 0:
            save(
                out,
                step=step,
                model=model,
                optimizer=optimizer,
                config=config.save(),
                loss=last,
                milestone_every=config.milestone_every,
            )
    save(
        out,
        step=step,
        model=model,
        optimizer=optimizer,
        config=config.save(),
        loss=last,
        milestone_every=config.milestone_every,
    )
    keepalive.stop()
    result = {"step": step, "loss": last, "rows": len(rows), "out": str(out)}
    (out / "sft_last.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default="data/synthetic")
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--seq-len", type=int, default=128)
    parser.add_argument("--max-steps", type=int, default=60_000)
    parser.add_argument("--out-dir", default="data/train/sft")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    config = TrainConfig(
        batch_size=2 if args.smoke else args.batch_size,
        grad_accum=1,
        seq_len=64 if args.smoke else args.seq_len,
        max_steps=4 if args.smoke else args.max_steps,
        checkpoint_every=2 if args.smoke else 500,
        log_every=1 if args.smoke else 10,
        out_dir=args.out_dir if not args.smoke else str(Path(args.out_dir) / "smoke"),
        bf16=not args.smoke,
    )
    print(json.dumps(run(config, Path(args.data_dir)), indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
