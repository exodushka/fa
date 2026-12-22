import argparse
import sys
import json
import csv
from simulation import Simulator

def main():
    parser = argparse.ArgumentParser(description="Симулятор лифтов")
    parser.add_argument("config_path")
    parser.add_argument("passengers_path")
    parser.add_argument("log_path")
    parser.add_argument("stats_path")
    parser.add_argument("--debug", action="store_true", help="объяснять решения в stderr")
    args = parser.parse_args()

    config_path = args.config_path
    passengers_path = args.passengers_path
    log_path = args.log_path
    stats_path = args.stats_path

    with open(config_path, 'r', encoding='utf-8') as f:
        config_data = json.load(f)
    
    floors = int(config_data['floors'])
    num_elevators = int(config_data['elevators'])
    capacity = int(config_data['capacity'])
    move_time = int(config_data['move_time'])
    door_time = int(config_data['door_time'])

    passengers = []
    with open(passengers_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            p = {
                'id': row['id'],
                'time': int(row['time']),
                'from': int(row['from']),
                'to': int(row['to'])
            }
            passengers.append(p)

    def explain(message):
        print(message, file=sys.stderr, flush=True)

    sim = Simulator(
        floors, num_elevators, capacity, move_time, door_time, passengers,
        trace=explain if args.debug else None,
    )
    log_lines, stats = sim.run()

    with open(log_path, 'w', encoding='utf-8') as f:
        for line in log_lines:
            f.write(line + '\n')

    with open(stats_path, 'w', encoding='utf-8') as f:
        f.write(f"passengers {stats['passengers']}\n")
        f.write(f"avg_wait {stats['avg_wait']:.2f}\n")
        f.write(f"max_wait {stats['max_wait']}\n")
        f.write(f"avg_travel {stats['avg_travel']:.2f}\n")
        f.write(f"floors_moved {stats['floors_moved']}\n")

if __name__ == "__main__":
    main()