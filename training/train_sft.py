"""
RQ4 trainer. LoRA-SFT a local model on the data from build_sft_data.py, then
merge the adapter and save full weights so vLLM can serve the result directly.

Usage (on the GPU pod):
    python3 train_sft.py --data sft_train_point.jsonl --out /workspace/models/gemma4-sft-point
    python3 train_sft.py --data sft_train_mix.jsonl   --out /workspace/models/gemma4-sft-mix

Requires: pip install --break-system-packages peft datasets accelerate
(torch + transformers are already present from the vLLM install).
Uses plain transformers Trainer (no TRL) to avoid library version drift.
"""
import argparse, json, os

import torch
from datasets import Dataset
from transformers import (AutoModelForCausalLM, AutoTokenizer,
                          DataCollatorForLanguageModeling, Trainer,
                          TrainingArguments)
from peft import LoraConfig, get_peft_model


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--base", default="google/gemma-4-31B-it")
    ap.add_argument("--epochs", type=float, default=2.0)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--max_len", type=int, default=1024)
    ap.add_argument("--rank", type=int, default=16,
                    help="LoRA rank; alpha is set to twice the rank, as in the paper (16/32)")
    ap.add_argument("--log_json", default="",
                    help="write hyperparameters and the loss curve here (kept after the "
                         "merged weights are deleted)")
    args = ap.parse_args()

    tok = AutoTokenizer.from_pretrained(args.base)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    def to_text(r):
        msgs = [{"role": "system", "content": r["system"]},
                {"role": "user", "content": r["user"]},
                {"role": "assistant", "content": r["assistant"]}]
        try:
            return tok.apply_chat_template(msgs, tokenize=False)
        except Exception:
            # some chat templates reject a system role; fold it into the user turn
            msgs = [{"role": "user", "content": r["system"] + "\n\n" + r["user"]},
                    {"role": "assistant", "content": r["assistant"]}]
            return tok.apply_chat_template(msgs, tokenize=False)

    rows = [json.loads(l) for l in open(args.data)]
    ds = Dataset.from_dict({"text": [to_text(r) for r in rows]})
    ds = ds.map(lambda b: tok(b["text"], truncation=True, max_length=args.max_len),
                batched=True, remove_columns=["text"])

    extra = {}
    if "gpt-oss" in args.base.lower():
        # gpt-oss ships in MXFP4; LoRA training needs the weights in bf16
        from transformers import Mxfp4Config
        extra["quantization_config"] = Mxfp4Config(dequantize=True)
    try:
        model = AutoModelForCausalLM.from_pretrained(
            args.base, torch_dtype=torch.bfloat16, attn_implementation="eager", **extra)
    except Exception as e:
        print(f"AutoModelForCausalLM failed ({e}); trying AutoModelForImageTextToText")
        from transformers import AutoModelForImageTextToText
        model = AutoModelForImageTextToText.from_pretrained(
            args.base, torch_dtype=torch.bfloat16, attn_implementation="eager")
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()

    # Target only real nn.Linear attention projections in the language model;
    # Gemma 4 is multimodal, and blind suffix-matching can hit vision modules
    # of unsupported types (the failure mode this replaces).
    import torch.nn as nn
    wanted = ("q_proj", "k_proj", "v_proj", "o_proj")
    targets = [n for n, m in model.named_modules()
               if isinstance(m, nn.Linear)
               and n.split(".")[-1] in wanted
               and "vision" not in n.lower()]
    if not targets:
        targets = "all-linear"
        print("no attention Linear layers matched; falling back to all-linear")
    else:
        print(f"LoRA targeting {len(targets)} Linear modules "
              f"(e.g. {targets[0]} ... {targets[-1]})")

    lora = LoraConfig(r=args.rank, lora_alpha=2 * args.rank, lora_dropout=0.05, bias="none",
                      task_type="CAUSAL_LM", target_modules=targets)
    model = get_peft_model(model, lora)
    model.print_trainable_parameters()

    targs = TrainingArguments(
        output_dir=args.out + "-ckpt",
        num_train_epochs=args.epochs,
        learning_rate=args.lr,
        per_device_train_batch_size=2,
        gradient_accumulation_steps=8,
        bf16=True,
        logging_steps=20,
        save_strategy="no",
        report_to=[],
        lr_scheduler_type="cosine",
        warmup_ratio=0.03,
    )
    trainer = Trainer(model=model, args=targs, train_dataset=ds,
                      data_collator=DataCollatorForLanguageModeling(tok, mlm=False))
    result = trainer.train()
    if args.log_json:
        trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
        json.dump({
            "base": args.base, "data": args.data, "examples": len(rows),
            "epochs": args.epochs, "learning_rate": args.lr, "max_len": args.max_len,
            "per_device_batch": 2, "grad_accum": 8, "effective_batch": 16,
            "scheduler": "cosine", "warmup_ratio": 0.03, "precision": "bf16",
            "lora": {"r": args.rank, "alpha": 2 * args.rank, "dropout": 0.05,
                     "targets": "attention q/k/v/o projections of the language model",
                     "trainable_params": trainable},
            "supervision": "completion is the FINAL line only; loss over the full "
                           "chat-formatted sequence (prompt and completion)",
            "train_runtime_s": result.metrics.get("train_runtime"),
            "final_train_loss": result.metrics.get("train_loss"),
            "log_history": trainer.state.log_history,
        }, open(args.log_json, "w"), indent=1)
        print(f"training log written to {args.log_json}")

    print("merging adapter into base weights ...")
    merged = model.merge_and_unload()
    os.makedirs(args.out, exist_ok=True)
    merged.save_pretrained(args.out, safe_serialization=True)
    tok.save_pretrained(args.out)
    if "gpt-oss" in args.base.lower():
        # the weights were saved in bf16; a leftover MXFP4 entry would make
        # vLLM try to read them as MXFP4
        cfg_path = os.path.join(args.out, "config.json")
        cfg = json.load(open(cfg_path))
        if cfg.pop("quantization_config", None) is not None:
            json.dump(cfg, open(cfg_path, "w"), indent=2)
    print(f"done: merged model at {args.out}")


if __name__ == "__main__":
    main()
