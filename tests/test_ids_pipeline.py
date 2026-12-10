import os
import joblib
import numpy as np
import pandas as pd
import torch

from models import CNNIDS, LSTMIDS, TransformerIDS
from utils import preprocess_data

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_checkpoints_load_safely_with_weights_only() -> None:
    device = torch.device("cpu")
    csv_path = os.path.join(BASE_DIR, "data", "Testing_csv.csv")
    df = pd.read_csv(csv_path).head(25)
    df_proc = preprocess_data(df)
    X = (df_proc.drop("label", axis=1) if "label" in df_proc.columns else df_proc).values.astype(np.float32)
    tensor_x = torch.tensor(X)

    for model_name in ("CNN", "LSTM", "Transformer"):
        ckpt_path = os.path.join(BASE_DIR, "saved_models", f"saved_model_{model_name}.pt")
        ckpt = torch.load(ckpt_path, map_location=device, weights_only=True)
        input_dim = ckpt["input_dim"]
        num_classes = ckpt["num_classes"]

        if model_name == "CNN":
            model = CNNIDS(input_dim, num_classes)
        elif model_name == "LSTM":
            model = LSTMIDS(input_dim, 64, num_classes)
        else:
            model = TransformerIDS(input_dim, num_classes)

        model.load_state_dict(ckpt["model_state_dict"])
        model.eval()

        with torch.no_grad():
            outputs = model(tensor_x)
        assert outputs.shape == (len(df), num_classes)

        le_path = os.path.join(BASE_DIR, "saved_models", f"label_encoder_{model_name}.pkl")
        le = joblib.load(le_path)
        preds = le.inverse_transform(torch.argmax(outputs, dim=1).numpy())
        assert len(preds) == len(df)
