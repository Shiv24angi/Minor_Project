import pandas as pd
import matplotlib.pyplot as plt

# Load data
df = pd.read_csv("brightness_log.csv")

# ===============================
# GRAPH 1: Brightness vs Time
# ===============================
plt.figure()
plt.plot(df["time"], df["brightness"], label="AI Adaptive")
plt.plot(df["time"], [60]*len(df), label="Static Brightness")  # baseline

plt.xticks(rotation=45)
plt.title("Brightness vs Time Comparison")
plt.xlabel("Time")
plt.ylabel("Brightness")
plt.legend()
plt.tight_layout()
plt.show()


# ===============================
# GRAPH 2: Comfort vs Brightness
# ===============================
plt.figure()
plt.scatter(df["brightness"], df["comfort"])

plt.title("Comfort Score vs Brightness")
plt.xlabel("Brightness")
plt.ylabel("Comfort Score")
plt.show()


# ===============================
# GRAPH 3: Context vs Brightness
# ===============================
avg = df.groupby("context")["brightness"].mean()

plt.figure()
avg.plot(kind="bar")

plt.title("Average Brightness per Context")
plt.ylabel("Brightness")
plt.xticks(rotation=45)
plt.show()