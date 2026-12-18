import csv

columns = ["Component", "Category", "Quantity", "Notes"]

rows = [
    {
        "Component": "Resistor",
        "Category": "Passive",
        "Quantity": 75,
        "Notes": "220 Ohm"
    },
    {
        "Component": "LED",
        "Category": "Diode",
        "Quantity": 20,
        "Notes": "Red"
    }
]

with open("inventory_test.csv", "w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(file, fieldnames=columns)
    writer.writeheader()
    writer.writerows(rows)