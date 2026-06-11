import pandas as pd
from transformers import BertTokenizer, BertForSequenceClassification, Trainer, TrainingArguments
import torch


def _get_hw_config():
    if not torch.cuda.is_available():
        return {"fp16": False, "batch": 8, "grad_accum": 1}
    return {"fp16": True, "batch": 4, "grad_accum": 2}

# Load English datasets
eng_false = pd.read_csv("english_false.csv")
eng_true = pd.read_csv("english_true.csv")

eng_false['label'] = 0
eng_true['label'] = 1

df_eng = pd.concat([eng_false, eng_true]).sample(frac=1)

# Split
from sklearn.model_selection import train_test_split
train_texts, val_texts, train_labels, val_labels = train_test_split(
    df_eng['text'], df_eng['label'], test_size=0.2
)

# Tokenizer
tokenizer_eng = BertTokenizer.from_pretrained('bert-base-uncased')

train_encodings = tokenizer_eng(list(train_texts), truncation=True, padding=True)
val_encodings = tokenizer_eng(list(val_texts), truncation=True, padding=True)

class Dataset(torch.utils.data.Dataset):
    def __init__(self, encodings, labels):
        self.encodings = encodings
        self.labels = list(labels)

    def __getitem__(self, idx):
        item = {k: torch.tensor(v[idx]) for k, v in self.encodings.items()}
        item['labels'] = torch.tensor(self.labels[idx])
        return item

    def __len__(self):
        return len(self.labels)

train_dataset = Dataset(train_encodings, train_labels)
val_dataset = Dataset(val_encodings, val_labels)

model_eng = BertForSequenceClassification.from_pretrained('bert-base-uncased', num_labels=2)
model_eng.gradient_checkpointing_enable()

hw_cfg = _get_hw_config()
if torch.cuda.is_available():
    print(f"Using GPU: {torch.cuda.get_device_name(0)}")
else:
    print("CUDA not available, using CPU")

training_args = TrainingArguments(
    output_dir='./eng_results',
    num_train_epochs=3,
    per_device_train_batch_size=hw_cfg["batch"],
    per_device_eval_batch_size=hw_cfg["batch"],
    gradient_accumulation_steps=hw_cfg["grad_accum"],
    fp16=hw_cfg["fp16"],
    report_to='none'
)

trainer = Trainer(
    model=model_eng,
    args=training_args,
    train_dataset=train_dataset,
    eval_dataset=val_dataset
)

trainer.train()

model_eng.save_pretrained("english_model")
tokenizer_eng.save_pretrained("english_model")