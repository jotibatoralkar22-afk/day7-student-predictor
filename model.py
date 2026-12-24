"""Train the model on synthetic data and save it as model.pkl."""
import pickle
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

# 1. Generate 3000 synthetic students (fixed seed = same data every run)
rng = np.random.default_rng(42)
n = 3000
att = rng.uniform(30, 100, n)        # attendance %
internal = rng.uniform(20, 100, n)   # internal marks
assign = rng.uniform(20, 100, n)     # assignment completion %
hours = rng.uniform(0, 10, n)        # study hours per day
prev = rng.uniform(20, 100, n)       # previous semester marks
X = np.column_stack([att, internal, assign, hours, prev])

# 2. Labelling rules: weighted score plus a little random noise
score = (0.20 * att + 0.30 * internal + 0.15 * assign
         + 0.10 * np.minimum(hours, 8) / 8 * 100 + 0.25 * prev
         + rng.normal(0, 3, n))
# Fail: score < 50 or attendance < 50
# Needs Improvement: score < 68 or attendance < 75
# Pass: everyone else
y = np.where((score < 50) | (att < 50), "Fail",
             np.where((score < 68) | (att < 75), "Needs Improvement", "Pass"))

# 3. Train on 80% of the data, test on the other 20%
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y)
model = RandomForestClassifier(n_estimators=150, random_state=42)
model.fit(X_train, y_train)
print(f"Test accuracy: {model.score(X_test, y_test):.2%}")

# 4. Save the trained model
with open("model.pkl", "wb") as f:
    pickle.dump(model, f)