import csv

class Building:
    def __init__(self, name, kwh_data):
        self.name = name
        self.kwh_data = kwh_data

    def generate_report(self):
        total = sum(self.kwh_data)
        average = total / len(self.kwh_data)
        highest = max(self.kwh_data)
        lowest = min(self.kwh_data)

        report = (
            f"\n========== Energy Report ==========\n"
            f"Building Name : {self.name}\n"
            f"-----------------------------------\n"
            f"Total Energy  : {total} kWh\n"
            f"Average Usage : {average:.2f} kWh\n"
            f"Highest Usage : {highest} kWh\n"
            f"Lowest Usage  : {lowest} kWh\n"
            f"===================================\n"
        )
        return report


def load_csv(filename):
    buildings = []

    try:
        with open(filename, "r") as file:
            reader = csv.reader(file)
            next(reader)  # skip header

            for row in reader:
                name = row[0]
                values = [int(x) for x in row[1:]]
                buildings.append(Building(name, values))

        return buildings

    except FileNotFoundError:
        print("Error: CSV file not found!")
        return []


def main():
    print("Campus Energy Dashboard\n")
    filename = "energy_data.csv"

    buildings = load_csv(filename)

    if not buildings:
        print("No data loaded. Please check the CSV file.")
        return

    for b in buildings:
        print(b.generate_report())


if __name__ == "__main__":
    main()
