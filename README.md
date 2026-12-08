# UC4 – Smart Carrier Allocation
Smart Carrier Allocation is a Python and Streamlit-based application that helps logistics teams identify suitable carriers for shipments. It evaluates freight costs, delivery reliability, and monthly carrier capacity to recommend cost-effective shipment allocations.

## Project Structure
Smart Carrier Allocation/
├── data/
│   ├── shipments.csv
│   ├── carriers.csv
│   └── carrier_capacity.csv
├── app.py
├── generate_data.py
├── requirements.txt
└── README.md

## Installation and Execution
Install the required libraries:
```bash
py -3.13 -m pip install -r requirements.txt
```
Generate the synthetic datasets:
```bash
py -3.13 generate_data.py
```
Run the Streamlit application:
```bash
py -3.13 -m streamlit run app.py
```
