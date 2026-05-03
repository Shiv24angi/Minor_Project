import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error

# Load raw CSV
df = pd.read_csv("../data/synthetic_visual_comfort_dataset_rich_contexts.csv")

# One-hot encode context
df = pd.get_dummies(df, columns=["context"])

X = df.drop(columns=["comfort_score", "timestamp", "user_id"])
y = df["comfort_score"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, shuffle=False
)

models = {
    "Linear Regression": LinearRegression(),
    "Random Forest": RandomForestRegressor(n_estimators=100)
}

for name, model in models.items():
    model.fit(X_train, y_train)
    preds = model.predict(X_test)
    mae = mean_absolute_error(y_test, preds)
    print(f"{name} MAE: {mae:.3f}")
