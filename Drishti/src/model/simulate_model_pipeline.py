import pandas as pd
import numpy as np
import os
import torch
import torch.nn as nn
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split

# SETTINGS
CSV_IN = "data/detections.csv"
CSV_OUT = "data/risk_predictions.csv"
ROLL_WINDOW = 10   # frames
PEOPLE_THRESH = 30 # threshold for synthetic 'risk' label
DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'
EPOCHS = 20
BS = 8

class SimpleLSTM(nn.Module):
    def __init__(self, input_size=3, hidden_size=32, num_layers=1):
        super().__init__()
        self.lstm = nn.LSTM(input_size, hidden_size, batch_first=True)
        self.fc = nn.Linear(hidden_size, 1)
    def forward(self, x):
        out, _ = self.lstm(x)
        pred = torch.sigmoid(self.fc(out[:,-1,:]))
        return pred.squeeze(-1)

def make_features(df):
    df = df.copy()
    df['delta_person'] = df['person_count'].diff().fillna(0)
    df['roll_mean'] = df['person_count'].rolling(ROLL_WINDOW).mean().fillna(method='bfill')
    df['roll_std'] = df['person_count'].rolling(ROLL_WINDOW).std().fillna(0)
    return df

def main():
    df = pd.read_csv(CSV_IN)
    df = make_features(df)
    # Simulate a "risk" label: 1 if person_count > threshold for 3+ consecutive frames
    risk = (df['person_count'] > PEOPLE_THRESH).rolling(3).sum() >= 3
    df['risk_label'] = risk.astype(int)
    # Feature selection
    feats = ['person_count','delta_person','roll_mean','roll_std']
    scaler = StandardScaler()
    X = scaler.fit_transform(df[feats])
    y = df['risk_label'].values
    # Convert to rolling window sequences for LSTM
    Xs, ys = [], []
    for i in range(ROLL_WINDOW, len(X)):
        Xs.append(X[i-ROLL_WINDOW:i])
        ys.append(y[i])
    Xs, ys = np.array(Xs), np.array(ys)
    X_train, X_test, y_train, y_test = train_test_split(Xs, ys, test_size=0.2, shuffle=False)
    X_train = torch.tensor(X_train, dtype=torch.float32).to(DEVICE)
    y_train = torch.tensor(y_train, dtype=torch.float32).to(DEVICE)
    X_test = torch.tensor(X_test, dtype=torch.float32).to(DEVICE)
    y_test = torch.tensor(y_test, dtype=torch.float32).to(DEVICE)

    # Model
    model = SimpleLSTM(input_size=X.shape[1]).to(DEVICE)
    loss_fn = nn.BCELoss()
    optim = torch.optim.Adam(model.parameters(), lr=0.01)

    # Training
    model.train()
    for epoch in range(EPOCHS):
        for i in range(0, len(X_train), BS):
            xb = X_train[i:i+BS]
            yb = y_train[i:i+BS]
            y_pred = model(xb)
            loss = loss_fn(y_pred, yb)
            optim.zero_grad()
            loss.backward()
            optim.step()
        if epoch%5==0:
            print(f"Epoch {epoch}: Loss {loss.item():.4f}")

    # Predict
    model.eval()
    with torch.no_grad():
        preds = model(X_test).cpu().numpy()
    y_pred = (preds > 0.5).astype(int)

    # Output CSV
    start = len(df) - len(y_test)
    df.loc[start:, 'risk_pred'] = preds
    df.to_csv(CSV_OUT, index=False)
    print(f"Output written to {CSV_OUT}")

    # Plot
    plt.figure(figsize=(12,5))
    plt.plot(df['risk_label'][start:].values, label='True Risk')
    plt.plot(df['risk_pred'][start:].values, label='Predicted Risk')
    plt.plot(df['person_count'][start:].values/df['person_count'][start:].max(), label='Normalized Count', alpha=0.5)
    plt.legend()
    plt.title('Risk Prediction Demo')
    plt.show()

if __name__ == "__main__":
    main()
