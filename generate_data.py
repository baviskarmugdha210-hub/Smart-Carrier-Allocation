
import numpy as np
import pandas as pd
import os

# Reproducible synthetic data
rng = np.random.default_rng(42)
os.makedirs("data", exist_ok=True)

# 1. Carrier information
carriers = pd.DataFrame({
    "carrier": ["Carrier A", "Carrier B", "Carrier C", "Carrier D", "Carrier E", "Carrier F"],
    "cost_per_km": [2.8, 2.5, 3.0, 2.6, 3.2, 2.4],
    "fixed_fee": [500, 600, 450, 550, 400, 650],
    "late_probability": [0.12, 0.20, 0.08, 0.16, 0.06, 0.10],
    "monthly_capacity": [420, 400, 380, 400, 350, 420]
})

carriers.to_csv("data/carriers.csv", index=False)

# 2. Route information
routes = [
    ("Bengaluru", "Chennai", "South", 300, 350),
    ("Bengaluru", "Hyderabad", "South", 550, 600),
    ("Mumbai", "Pune", "West", 140, 180),
    ("Mumbai", "Ahmedabad", "West", 450, 550),
    ("Delhi", "Jaipur", "North", 250, 300),
    ("Delhi", "Chandigarh", "North", 240, 300),
    ("Kolkata", "Bhubaneswar", "East", 400, 500),
    ("Delhi", "Bhopal", "Central", 750, 850),
    ("Pune", "Hyderabad", "South", 550, 650),
    ("Chennai", "Bengaluru", "South", 300, 350)
]

# 3. Generate 6,000 shipments
n = 6000
route_ids = rng.integers(0, len(routes), n)
selected_routes = [routes[i] for i in route_ids]

origins = [r[0] for r in selected_routes]
destinations = [r[1] for r in selected_routes]
regions = [r[2] for r in selected_routes]
distances = np.array([
    rng.integers(r[3], r[4] + 1) for r in selected_routes
])

shipment_dates = (
    pd.Timestamp("2026-08-01")
    + pd.to_timedelta(rng.integers(0, 90, n), unit="D")
)

# 4. Simulate existing carrier assignments
habitual = {
    "South": "Carrier A",
    "North": "Carrier B",
    "West": "Carrier C",
    "East": "Carrier D",
    "Central": "Carrier F"
}

carrier_names = carriers["carrier"].tolist()

current_carriers = [
    habitual[region] if rng.random() < 0.85
    else rng.choice(carrier_names)
    for region in regions
]

carrier_lookup = carriers.set_index("carrier")

rates = np.array([
    carrier_lookup.loc[c, "cost_per_km"]
    for c in current_carriers
])

fees = np.array([
    carrier_lookup.loc[c, "fixed_fee"]
    for c in current_carriers
])

base_late_probability = np.array([
    carrier_lookup.loc[c, "late_probability"]
    for c in current_carriers
])

# 5. Calculate shipment costs and delivery outcomes
freight_cost = distances * rates + fees
freight_cost *= rng.normal(1, 0.04, n)
freight_cost = np.round(np.maximum(freight_cost, 0), 2)

route_risk = np.where(distances > 1200, 0.025, 0.01)
late_probability = np.clip(
    base_late_probability + route_risk, 0, 1
)

late_delivery = rng.random(n) < late_probability

delay_days = np.zeros(n, dtype=int)
delay_days[late_delivery] = rng.integers(
    1, 7, late_delivery.sum()
)

transit_days = np.ceil(distances / 500).astype(int)
transit_days += rng.integers(1, 4, n)

promised_dates = (
    shipment_dates + pd.to_timedelta(transit_days, unit="D")
)

actual_dates = (
    promised_dates + pd.to_timedelta(delay_days, unit="D")
)

# 6. Create shipment dataset
shipments = pd.DataFrame({
    "shipment_id": [f"SH{i:05d}" for i in range(1, n + 1)],
    "shipment_date": shipment_dates,
    "origin": origins,
    "destination": destinations,
    "region": regions,
    "distance_km": distances,
    "current_carrier": current_carriers,
    "freight_cost": freight_cost,
    "promised_delivery_date": promised_dates,
    "actual_delivery_date": actual_dates,
    "delay_days": delay_days,
    "late_delivery": late_delivery,
    "late_penalty": rng.integers(2500, 7001, n)
})

shipments["month"] = shipments["shipment_date"].dt.to_period("M").astype(str)

shipments.to_csv("data/shipments.csv", index=False)

# 7. Generate monthly carrier capacity
capacity_rows = []

for month in sorted(shipments["month"].unique()):
    for _, carrier in carriers.iterrows():
        capacity_rows.append({
            "month": month,
            "carrier": carrier["carrier"],
            "monthly_capacity": carrier["monthly_capacity"]
        })

capacity = pd.DataFrame(capacity_rows)
capacity.to_csv("data/carrier_capacity.csv", index=False)

# 8. Display generation summary
print("Synthetic dataset generated successfully!")
print("\nShipments:", shipments.shape)
print("Carriers:", carriers.shape)
print("Capacity records:", capacity.shape)
print("\nLate deliveries:", int(shipments["late_delivery"].sum()))
print("On-time deliveries:", int((~shipments["late_delivery"]).sum()))
print("\nFiles saved in the data folder.")
