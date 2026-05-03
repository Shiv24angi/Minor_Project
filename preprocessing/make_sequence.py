import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder

SEQUENCE_LENGTH = 5

# Load data
df = pd.read_csv("../data/synthetic_visual_comfort_dataset_rich_contexts.csv")

# Sort properly
df = df.sort_values(by=["user_id", "timestamp"])

# Encode context (one-hot)
context_encoder = OneHotEncoder(sparse_output=False)

context_encoded = context_encoder.fit_transform(df[["context"]])

context_df = pd.DataFrame(
    context_encoded,
    columns=context_encoder.get_feature_names_out(["context"])
)

df = pd.concat([df.reset_index(drop=True), context_df], axis=1)
df.drop(columns=["context", "timestamp"], inplace=True)

# Normalize numeric features
scaler = MinMaxScaler()
num_cols = ["hour", "screen_brightness", "color_temperature", "ambient_light"]
df[num_cols] = scaler.fit_transform(df[num_cols])

# Build sequences per user
X, y = [], []

for user in df["user_id"].unique():
    user_df = df[df["user_id"] == user].drop(columns=["user_id"])
    values = user_df.values

    for i in range(len(values) - SEQUENCE_LENGTH):
        X.append(values[i:i+SEQUENCE_LENGTH, :-1])
        y.append(values[i+SEQUENCE_LENGTH, -1])

X = np.array(X)
y = np.array(y)

np.save("../data/X_sequences.npy", X)
np.save("../data/y_sequences.npy", y)

print("Saved:")
print("X shape:", X.shape)
print("y shape:", y.shape)
