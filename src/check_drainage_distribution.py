
import pandas as pd

# Load original training dataset
df = pd.read_csv("data/data.csv")

column = "drainage_density_km_per_km2"

# Convert to numeric
df[column] = pd.to_numeric(df[column], errors="coerce")

# Remove missing values
values = df[column].dropna()

print("\n====== TRAINING DATA DRAINAGE DENSITY ======")

print("Total valid records:", len(values))
print("Minimum:", values.min())
print("Maximum:", values.max())
print("Mean:", values.mean())
print("Median:", values.median())

print("\nPercentiles:")
print(values.quantile([0.25, 0.50, 0.75, 0.90, 0.95]))

# Compare exploratory Whitefield value
whitefield_value = 0.8632

print("\n====== WHITEFIELD COMPARISON ======")
print("Whitefield exploratory density:", whitefield_value)

if values.min() <= whitefield_value <= values.max():
    print("Value falls within the training data range.")
else:
    print("WARNING: Value is outside the training data range.")

print("\nInspection completed!")
