import os

# Keep BLAS/thread pools small to avoid OpenBLAS allocation failures on Windows.
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "1")
os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import inspect

import pandas as pd
import torch
import torch.nn.functional as F
from sklearn.model_selection import train_test_split
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    DataCollatorWithPadding,
    Trainer,
    TrainerCallback,
    TrainingArguments,
)


def _setup_cuda_runtime():
    # Helps reduce CUDA memory fragmentation on small VRAM GPUs.
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
    if torch.cuda.is_available():
        torch.backends.cuda.matmul.allow_tf32 = True
        torch.backends.cudnn.allow_tf32 = True
    # Uses faster matmul kernels when available.
    if hasattr(torch, "set_float32_matmul_precision"):
        torch.set_float32_matmul_precision("high")
    # Prevent large CPU thread pools from multiplying per worker process.
    if hasattr(torch, "set_num_threads"):
        torch.set_num_threads(1)
    if hasattr(torch, "set_num_interop_threads"):
        torch.set_num_interop_threads(1)


def _get_training_hardware_config():
    default_workers = 0 if os.name == "nt" else 2
    cpu_workers = int(os.getenv("EDAI_DATALOADER_WORKERS", str(default_workers)))
    cpu_workers = max(0, min(2, cpu_workers))
    use_cuda = torch.cuda.is_available()
    if not use_cuda:
        return {
            "device": "cpu",
            "fp16": False,
            "batch_size": 8,
            "grad_accum": 1,
            "eval_batch_size": 8,
            "dataloader_pin_memory": False,
            "dataloader_num_workers": cpu_workers,
            "gradient_checkpointing": False,
        }

    gpu_name = torch.cuda.get_device_name(0)
    total_vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)

    # RTX 3050 4GB-friendly defaults.
    if total_vram_gb <= 4.5:
        return {
            "device": f"cuda:0 ({gpu_name}, {total_vram_gb:.1f} GB)",
            "fp16": True,
            "batch_size": 4,
            "grad_accum": 2,
            "eval_batch_size": 4,
            "dataloader_pin_memory": True,
            "dataloader_num_workers": cpu_workers,
            "gradient_checkpointing": True,
        }

    return {
        "device": f"cuda:0 ({gpu_name}, {total_vram_gb:.1f} GB)",
        "fp16": True,
        "batch_size": 8,
        "grad_accum": 1,
        "eval_batch_size": 8,
        "dataloader_pin_memory": True,
        "dataloader_num_workers": cpu_workers,
        "gradient_checkpointing": False,
    }


class NewsDataset(torch.utils.data.Dataset):
    def __init__(self, encodings, labels):
        self.encodings = encodings
        self.labels = labels

    def __getitem__(self, idx):
        item = {k: torch.tensor(v[idx]) for k, v in self.encodings.items()}
        item["labels"] = torch.tensor(int(self.labels[idx]))
        return item

    def __len__(self):
        return len(self.labels)


class ProgressPrinterCallback(TrainerCallback):
    def __init__(self, language_name, every_n_steps=100):
        self.language_name = language_name
        self.every_n_steps = every_n_steps

    def on_step_end(self, args, state, control, **kwargs):
        if state.global_step > 0 and state.global_step % self.every_n_steps == 0:
            print(
                f"[{self.language_name}] step {state.global_step}/{state.max_steps}",
                flush=True,
            )

    def on_log(self, args, state, control, logs=None, **kwargs):
        if not logs:
            return
        loss = logs.get("loss")
        lr = logs.get("learning_rate")
        epoch = logs.get("epoch")
        if loss is not None:
            print(
                f"[{self.language_name}] epoch={epoch} loss={loss:.4f} lr={lr}",
                flush=True,
            )


def _resolve_text_column(df):
    for col in ("text", "title", "content", "news"):
        if col in df.columns:
            return col
    raise ValueError(
        f"Could not find text column. Available columns: {list(df.columns)}"
    )


def load_labeled_dataset(true_csv, false_csv):
    true_df = pd.read_csv(true_csv)
    false_df = pd.read_csv(false_csv)

    true_col = _resolve_text_column(true_df)
    false_col = _resolve_text_column(false_df)

    true_df = true_df.rename(columns={true_col: "text"})[["text"]].copy()
    false_df = false_df.rename(columns={false_col: "text"})[["text"]].copy()

    true_df["label"] = 1
    false_df["label"] = 0

    df = pd.concat([true_df, false_df], ignore_index=True)
    df["text"] = df["text"].astype(str).fillna("")
    df = df[df["text"].str.strip() != ""]
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)
    return df


def _build_training_args(output_dir, epochs, hw_cfg):
    kwargs = {
        "output_dir": f"./{output_dir}_results",
        "num_train_epochs": epochs,
        "per_device_train_batch_size": hw_cfg["batch_size"],
        "per_device_eval_batch_size": hw_cfg["eval_batch_size"],
        "gradient_accumulation_steps": hw_cfg["grad_accum"],
        "fp16": hw_cfg["fp16"],
        "dataloader_pin_memory": hw_cfg["dataloader_pin_memory"],
        "dataloader_num_workers": hw_cfg["dataloader_num_workers"],
        "logging_steps": 25,
        "save_strategy": "no",
        "report_to": "none",
    }

    signature = inspect.signature(TrainingArguments.__init__)
    params = signature.parameters

    # Keep training fast by evaluating after training with trainer.predict.
    if "evaluation_strategy" in params:
        kwargs["evaluation_strategy"] = "no"
    elif "eval_strategy" in params:
        kwargs["eval_strategy"] = "no"

    if "dataloader_persistent_workers" in params:
        kwargs["dataloader_persistent_workers"] = hw_cfg["dataloader_num_workers"] > 0

    if "group_by_length" in params:
        kwargs["group_by_length"] = True

    # Saves optimizer step time on newer PyTorch/CUDA stacks.
    if torch.cuda.is_available() and "optim" in params:
        kwargs["optim"] = "adamw_torch_fused"

    return TrainingArguments(**kwargs)


def train_one_language(
    language_name,
    base_model,
    true_csv,
    false_csv,
    output_dir,
    epochs=3,
):
    print(f"\nTraining {language_name} model...")
    hw_cfg = _get_training_hardware_config()
    print(f"[{language_name}] training device: {hw_cfg['device']}", flush=True)

    df = load_labeled_dataset(true_csv, false_csv)
    print(f"{language_name} rows after cleaning: {len(df)}", flush=True)

    train_texts, val_texts, train_labels, val_labels = train_test_split(
        df["text"].tolist(),
        df["label"].tolist(),
        test_size=0.2,
        random_state=42,
        stratify=df["label"].tolist(),
    )

    tokenizer = AutoTokenizer.from_pretrained(base_model)
    model = AutoModelForSequenceClassification.from_pretrained(base_model, num_labels=2, use_safetensors=True)
    # Only enable if supported
    if hw_cfg["gradient_checkpointing"] and hasattr(model, "gradient_checkpointing_enable"):
        try:
            model.gradient_checkpointing_enable()
        except:
            print("Gradient checkpointing not supported for this model, skipping.")

    train_encodings = tokenizer(
        train_texts,
        truncation=True,
        padding=False,
        max_length=192,
    )
    val_encodings = tokenizer(
        val_texts,
        truncation=True,
        padding=False,
        max_length=192,
    )

    train_dataset = NewsDataset(train_encodings, train_labels)
    val_dataset = NewsDataset(val_encodings, val_labels)

    args = _build_training_args(output_dir, epochs, hw_cfg)
    args.logging_strategy = "steps"
    args.logging_first_step = True
    args.disable_tqdm = False

    trainer = Trainer(
        model=model,
        args=args,
        train_dataset=train_dataset,
        eval_dataset=val_dataset,
        data_collator=DataCollatorWithPadding(tokenizer=tokenizer),
        callbacks=[ProgressPrinterCallback(language_name=language_name, every_n_steps=100)],
    )

    print(f"Starting training for {language_name}...", flush=True)
    trainer.train()

    # Validation-time probability outputs (regression-like score in [0, 1]).
    preds_output = trainer.predict(val_dataset)
    logits = torch.tensor(preds_output.predictions)
    probs = F.softmax(logits, dim=1)

    false_scores = probs[:, 0].tolist()
    true_scores = probs[:, 1].tolist()
    predicted_labels = torch.argmax(probs, dim=1).tolist()

    val_report = pd.DataFrame(
        {
            "text": val_texts,
            "actual_label": val_labels,
            "predicted_label": predicted_labels,
            "false_score": false_scores,
            "true_score": true_scores,
        }
    )
    report_path = f"{output_dir}_val_predictions.csv"
    val_report.to_csv(report_path, index=False, encoding="utf-8")

    model.save_pretrained(output_dir)
    tokenizer.save_pretrained(output_dir)

    print(f"Saved model to: {output_dir}")
    print(f"Saved validation scores to: {report_path}")
    print(
        "True score stats "
        f"(min/mean/max): {min(true_scores):.4f}/"
        f"{sum(true_scores)/len(true_scores):.4f}/"
        f"{max(true_scores):.4f}"
    )


def main():
    _setup_cuda_runtime()
    # train_one_language(
    #     language_name="English",
    #     base_model="bert-base-uncased",
    #     true_csv="english_true.csv",
    #     false_csv="english_false.csv",
    #     output_dir="english_model",
    #     epochs=3,
    # )

    train_one_language(
        language_name="Hindi",
        base_model="ai4bharat/indic-bert",
        true_csv="hindi_true.csv",
        false_csv="hindi_false.csv",
        output_dir="hindi_model",
        epochs=4,
    )

    print("\nAll models trained successfully.")


if __name__ == "__main__":
    main()
