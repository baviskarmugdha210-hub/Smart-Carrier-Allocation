
import pandas as pd
import numpy as np

# Load datasets
shipments = pd.read_csv("data/shipments.csv")
carriers = pd.read_csv("data/carriers.csv")
capacity = pd.read_csv("data/carrier_capacity.csv")

shipments["shipment_date"] = pd.to_datetime(shipments["shipment_date"])
shipments["month"] = shipments["shipment_date"].dt.to_period("M").astype(str)

# 1. Overall shipment overview
print("\n1. SHIPMENT OVERVIEW")

total_shipments = len(shipments)
total_carriers = carriers["carrier"].nunique()
total_freight = shipments["freight_cost"].sum()
late_shipments = shipments["late_delivery"].sum()

print("Total shipments:", total_shipments)
print("Total carriers:", total_carriers)
print("Total freight expenditure:", round(total_freight, 2))
print("Late shipments:", int(late_shipments))
print("On-time delivery:", round(
    (1 - late_shipments / total_shipments) * 100, 2
), "%")

# 2. Carrier-wise shipment distribution
print("\n2. CARRIER DISTRIBUTION")

carrier_distribution = shipments.groupby("current_carrier").agg(
    total_shipments=("shipment_id", "count"),
    freight_expenditure=("freight_cost", "sum")
).reset_index()

carrier_distribution["shipment_share"] = (
    carrier_distribution["total_shipments"] / total_shipments * 100
)

print(carrier_distribution.round(2).to_string(index=False))

# 3. Carrier delivery performance
print("\n3. CARRIER DELIVERY PERFORMANCE")

carrier_performance = shipments.groupby("current_carrier").agg(
    total_shipments=("shipment_id", "count"),
    late_shipments=("late_delivery", "sum"),
    average_delay=("delay_days", "mean"),
    average_freight_cost=("freight_cost", "mean")
).reset_index()

carrier_performance["late_rate"] = (
    carrier_performance["late_shipments"] /
    carrier_performance["total_shipments"] * 100
)

carrier_performance = carrier_performance.sort_values("late_rate")

print(carrier_performance.round(2).to_string(index=False))

# 4. Regional performance
print("\n4. REGIONAL PERFORMANCE")

regional_performance = shipments.groupby("region").agg(
    total_shipments=("shipment_id", "count"),
    late_shipments=("late_delivery", "sum"),
    average_freight_cost=("freight_cost", "mean"),
    average_delay=("delay_days", "mean")
).reset_index()

regional_performance["late_rate"] = (
    regional_performance["late_shipments"] /
    regional_performance["total_shipments"] * 100
)

print(regional_performance.round(2).to_string(index=False))

# 5. Monthly capacity utilization
print("\n5. MONTHLY CAPACITY UTILIZATION")

monthly_allocation = shipments.groupby(
    ["month", "current_carrier"]
).size().reset_index(name="allocated_shipments")

monthly_allocation = monthly_allocation.rename(
    columns={"current_carrier": "carrier"}
)

capacity_analysis = monthly_allocation.merge(
    capacity,
    on=["month", "carrier"],
    how="left"
)

capacity_analysis["utilization"] = (
    capacity_analysis["allocated_shipments"] /
    capacity_analysis["monthly_capacity"] * 100
)

print(capacity_analysis.round(2).to_string(index=False))

# Include carriers with zero allocations
all_capacity = capacity.merge(
    monthly_allocation,
    on=["month", "carrier"],
    how="left"
)

all_capacity["allocated_shipments"] = (
    all_capacity["allocated_shipments"].fillna(0)
)

all_capacity["utilization"] = (
    all_capacity["allocated_shipments"] /
    all_capacity["monthly_capacity"] * 100
)

# 6. Save analysis results
carrier_distribution.to_csv(
    "data/carrier_distribution.csv", index=False
)

carrier_performance.to_csv(
    "data/carrier_performance.csv", index=False
)

regional_performance.to_csv(
    "data/regional_performance.csv", index=False
)

all_capacity.to_csv(
    "data/capacity_analysis.csv", index=False
)

print("\nAnalysis completed successfully!")
print("Analysis reports saved in the data folder.")
