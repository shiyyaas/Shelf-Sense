# Training

Official training runs go through Kaggle, not this machine and not the owner's laptop.

- `kaggle/train.py` — script kernel that wraps the pinned Apache-2.0 YOLOX trainer with checkpoint resume and experiment logging. See [docs/research/13-training-infrastructure.md](../docs/research/13-training-infrastructure.md) for why Kaggle and why not Colab.
- `kaggle/kernel-metadata.json` — kernel specification. Replace `OWNER` with the Kaggle account that will run it.

## Running

```bash
# once, with the owner's credentials in the environment
pip install kaggle
kaggle datasets create -p <dir with instances_train.json and instances_val.json> --dir-mode zip
kaggle kernels push -p training/kaggle
kaggle kernels status OWNER/shelfsense-yolox-training
kaggle kernels output OWNER/shelfsense-yolox-training -p out/
```

A session that hits the 12-hour cap is resumed by pushing the same kernel again: the script detects `last_epoch_ckpt.pth` and passes `--resume`.

## Rules

- Do not train on non-commercial data and call the weights deployable: SKU-110K and RPC are research-only (decision D04).
- Do not run training locally; AGENTS.md requires remote execution, and this container has no GPU.
- Every run must leave an `experiments.csv` row. A run with no record is treated as not having happened.
