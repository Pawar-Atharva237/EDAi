import pandas as pd
import torch
from sklearn.model_selection import train_test_split
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    Trainer,
    TrainingArguments,
)


def _get_hw_config():
    if not torch.cuda.is_available():
        return {"fp16": False, "batch": 8, "grad_accum": 1}
    return {"fp16": True, "batch": 4, "grad_accum": 2}


class Dataset(torch.utils.data.Dataset):
    def __init__(self, encodings, labels):
        self.encodings = encodings
        self.labels = list(labels)

    def __getitem__(self, idx):
        item = {k: torch.tensor(v[idx]) for k, v in self.encodings.items()}
        item["labels"] = torch.tensor(self.labels[idx])
        return item

    def __len__(self):
        return len(self.labels)


hin_false = pd.read_csv("hindi_false.csv")
hin_true = pd.read_csv("hindi_true.csv")

hin_false["label"] = 0
hin_true["label"] = 1

df_hin = pd.concat([hin_false, hin_true]).sample(frac=1, random_state=42)

train_texts, val_texts, train_labels, val_labels = train_test_split(
    df_hin["text"], df_hin["label"], test_size=0.2, random_state=42
)

tokenizer_hin = AutoTokenizer.from_pretrained("ai4bharat/indic-bert")
model_hin = AutoModelForSequenceClassification.from_pretrained(
    "ai4bharat/indic-bert",
    num_labels=2,
)
model_hin.gradient_checkpointing_enable()

hw_cfg = _get_hw_config()
if torch.cuda.is_available():
    print(f"Using GPU: {torch.cuda.get_device_name(0)}")
else:
    print("CUDA not available, using CPU")

train_encodings = tokenizer_hin(list(train_texts), truncation=True, padding=True)
val_encodings = tokenizer_hin(list(val_texts), truncation=True, padding=True)

train_dataset = Dataset(train_encodings, train_labels)
val_dataset = Dataset(val_encodings, val_labels)

trainer = Trainer(
    model=model_hin,
    args=TrainingArguments(
        output_dir="./hin_results",
        num_train_epochs=4,
        per_device_train_batch_size=hw_cfg["batch"],
        per_device_eval_batch_size=hw_cfg["batch"],
        gradient_accumulation_steps=hw_cfg["grad_accum"],
        fp16=hw_cfg["fp16"],
        report_to="none",
    ),
    train_dataset=train_dataset,
    eval_dataset=val_dataset,
)

trainer.train()

model_hin.save_pretrained("hindi_model")
tokenizer_hin.save_pretrained("hindi_model")
