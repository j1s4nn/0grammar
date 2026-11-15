# Colab runbooks

The GPU is a **single A100-SXM4-40GB** per runtime, with ~90 GB host RAM and 12 vCPU.
Colab sessions are ephemeral: every long run must be resumable and must checkpoint to
Hugging Face (`j1s4nn/0grammar`) every N steps.

## Commands (from WSL)

```bash
# one-shot smoke test, allocates and releases the VM
colab run --gpu A100 notebooks/00_bootstrap.py

# persistent session
colab new -s og-train --gpu A100
colab exec -s og-train -f notebooks/00_bootstrap.py
colab status -s og-train
colab stop -s og-train          # always stop: idle VMs burn compute units

# auth sanity
colab usage
```

## Rules

- Always pass `-s <name>`; unnamed sessions get a random hex id.
- Never leave a session idle; `colab stop` when done.
- No secrets in notebooks. The HF token is read from the environment at runtime.
- Checkpoints and ONNX artifacts go to HF, not to the ephemeral `/content` disk.
