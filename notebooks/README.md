# Colab runbooks

One **A100-SXM4-40GB** per runtime, ~90 GB host RAM, 12 vCPU, 236 GB disk.
Sessions are ephemeral: every job must be resumable and must checkpoint to Hugging Face every
500 steps.

## Session lifetime

Colab disconnects idle kernels. The training harness therefore:

1. pings the kernel **every 8 minutes** (`notebooks/keepalive.py`),
2. writes a heartbeat with GPU state to `/content/keepalive.json`,
3. checkpoints model, optimiser, step, tokens-seen and RNG seed to HF every 500 steps,
4. on reconnect, resumes from the newest checkpoint — a lost session costs at most 8 minutes.

## Commands (from WSL)

```bash
# one-shot smoke test; allocates and releases the VM
colab run --gpu A100 notebooks/00_bootstrap.py

# persistent session
colab new -s og-train --gpu A100
colab exec -s og-train -f notebooks/00_bootstrap.py
colab exec -s og-train -f notebooks/keepalive.py
colab status -s og-train
colab stop -s og-train          # always stop; idle VMs burn compute units

# account state
colab usage
```

## Rules

- Always pass `-s <name>`; unnamed sessions get a random hex id.
- Never leave a session idle; `colab stop` when finished.
- No secrets in notebooks. Read the HF token from the environment at runtime.
- Artifacts go to HF or Drive, never to `/content` alone.
- A run that cannot resume is not allowed to start.
