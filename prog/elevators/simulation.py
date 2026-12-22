from enum import Enum
from dataclasses import dataclass, field
from typing import Callable, List, Dict, Optional, Tuple
import math

class Direction(Enum):
    UP = "UP"
    DOWN = "DOWN"
    NONE = "NONE"

class ElevatorState(Enum):
    IDLE = "IDLE"
    MOVING = "MOVING"
    OPENING = "OPENING"
    OPEN = "OPEN"
    CLOSING = "CLOSING"

@dataclass
class Call:
    floor: int
    direction: Direction
    time_created: int
    assigned_to: Optional[str] = None
    active: bool = True

@dataclass
class Passenger:
    id: str
    appear_time: int
    from_floor: int
    to_floor: int
    state: str = "NOT_ARRIVED"
    entry_time: int = -1
    exit_time: int = -1
    
    @property
    def desired_direction(self) -> Direction:
        return Direction.UP if self.to_floor > self.from_floor else Direction.DOWN

@dataclass
class Elevator:
    name: str
    capacity: int
    move_time: int
    door_time: int
    floors_count: int
    
    state: ElevatorState = ElevatorState.IDLE
    floor: int = 1
    direction: Direction = Direction.NONE
    
    action_end_time: int = 0
    current_target_floor: int = -1
    current_door_dir: Direction = Direction.NONE
    
    passengers: List[Passenger] = field(default_factory=list)
    assigned_calls: List[Call] = field(default_factory=list)
    
    last_move_from: int = -1
    last_move_to: int = -1

    def get_targets(self) -> set:
        targets = set()
        for p in self.passengers:
            targets.add(p.to_floor)
        for c in self.assigned_calls:
            if c.active:
                targets.add(c.floor)
        return targets

    def has_targets_ahead(self) -> bool:
        targets = self.get_targets()
        if self.direction == Direction.UP:
            return any(t > self.floor for t in targets)
        elif self.direction == Direction.DOWN:
            return any(t < self.floor for t in targets)
        return False

    def next_stop_in_direction(self) -> Optional[int]:
        targets = self.get_targets()
        if self.direction == Direction.UP:
            candidates = [t for t in targets if t > self.floor]
            return min(candidates) if candidates else None
        elif self.direction == Direction.DOWN:
            candidates = [t for t in targets if t < self.floor]
            return max(candidates) if candidates else None
        return None

class Simulator:
    def __init__(self, floors, num_elevators, capacity, move_time, door_time, passenger_data,
                 trace: Optional[Callable[[str], None]] = None):
        self.trace = trace
        self.floors = floors
        self.num_elevators = num_elevators
        self.capacity = capacity
        self.move_time = move_time
        self.door_time = door_time
        
        self.elevators: List[Elevator] = []
        for i in range(num_elevators):
            name = f"E{i+1}"
            self.elevators.append(Elevator(name, capacity, move_time, door_time, floors))
        
        self.passengers: List[Passenger] = []
        for p in passenger_data:
            self.passengers.append(Passenger(p['id'], p['time'], p['from'], p['to']))
            
        self.calls: List[Call] = []
        self.active_unassigned_calls: List[Call] = []
        
        self.log: List[str] = []
        self.time = 0
        self.floors_moved = 0
        
        self.appeared_indices = 0 

    def explain(self, message: str):
        if self.trace is not None:
            self.trace(f"[{self.time} с] {message}")

    def add_log(self, event_str: str):
        self.log.append(f"{self.time} {event_str}")
        self.explain(f"Событие: {event_str}")

    def run(self):
        while True:
            self.process_second()
            
            if all(p.state == "EXITED" for p in self.passengers):
                break
            
            self.time += 1

            if (all(e.state == ElevatorState.IDLE for e in self.elevators)
                    and not any(p.state == "WAITING" for p in self.passengers)
                    and self.appeared_indices < len(self.passengers)):
                self.time = max(
                    self.time,
                    self.passengers[self.appeared_indices].appear_time,
                )

        stats = self.calculate_stats()
        self.explain(f"Все пассажиры доставлены: {stats['passengers']}; "
                     f"среднее ожидание {stats['avg_wait']:.2f} с.")
        return self.log, stats

    def process_second(self):
        t = self.time
        
        self.handle_appearances(t)
        
        self.handle_buttons(t)
        
        self.handle_dispatcher(t)
        
        for elev in self.elevators:
            self.step_elevator(elev, t)

    def handle_appearances(self, t):
        
        while self.appeared_indices < len(self.passengers):
            p = self.passengers[self.appeared_indices]
            if p.appear_time == t:
                p.state = "WAITING"
                self.explain(f"Появился {p.id}: этаж {p.from_floor} → {p.to_floor}.")
                self.appeared_indices += 1
            elif p.appear_time > t:
                break
            else:
                self.appeared_indices += 1

    def handle_buttons(self, t):
        for f in range(1, self.floors + 1):
            self.check_button_press(f, Direction.UP, t)
            self.check_button_press(f, Direction.DOWN, t)

    def check_button_press(self, f, dir, t):
        waiting_people = [p for p in self.passengers if p.state == "WAITING" and p.from_floor == f and p.desired_direction == dir]
        if not waiting_people:
            return

        existing_call = next((c for c in self.calls if c.floor == f and c.direction == dir and c.active), None)
        if existing_call:
            return

        
        for elev in self.elevators:
            if elev.floor == f and elev.state in [ElevatorState.OPENING, ElevatorState.OPEN]:
                if elev.current_door_dir == dir:
                    return

        call = Call(floor=f, direction=dir, time_created=t, active=True, assigned_to=None)
        self.calls.append(call)
        self.active_unassigned_calls.append(call)
        self.explain(f"Кнопка {f} {dir.value}: есть ожидающие, кнопка не горит "
                     "и нет открытого/открывающегося лифта в этом направлении.")
        self.add_log(f"- CALL {f} {dir.value}")

    def handle_dispatcher(self, t):
        calls_to_process = list(self.active_unassigned_calls)
        
        for call in calls_to_process:
            if not call.active:
                continue
                
            best_elev = None
            min_cost = float('inf')
            
            for elev in self.elevators:
                if len(elev.passengers) >= elev.capacity:
                    self.explain(f"Вызов {call.floor} {call.direction.value}: "
                                 f"{elev.name} не рассматривается — лифт полон.")
                    continue
                    
                cost = self.calculate_cost(elev, call, t)
                if cost < min_cost:
                    min_cost = cost
                    best_elev = elev
                elif cost == min_cost:
                    self.explain(f"Стоимость равна ({cost}): остаётся {best_elev.name}, "
                                 f"его номер меньше, чем у {elev.name}.")

            if best_elev:
                self.explain(f"Вызов {call.floor} {call.direction.value} получает "
                             f"{best_elev.name}: минимальная стоимость {min_cost} "
                             "(при равенстве — меньший номер).")
                call.assigned_to = best_elev.name
                best_elev.assigned_calls.append(call)
                if call in self.active_unassigned_calls:
                    self.active_unassigned_calls.remove(call)
                
                self.add_log(f"- ASSIGN {call.floor} {call.direction.value} {best_elev.name}")
            else:
                self.explain(f"Вызов {call.floor} {call.direction.value} ждёт: "
                             "все лифты полны, повторим назначение в следующую секунду.")

    def calculate_cost(self, elev: Elevator, call: Call, current_time: int) -> int:
        if elev.state == ElevatorState.MOVING:
            p = elev.last_move_to 
        else:
            p = elev.floor
            
        d = elev.direction
        f = call.floor
        c = call.direction
        
        dist = 0
        
        if d == Direction.NONE:
            dist = abs(p - f)
            reason = "направления нет — прямое расстояние"
        else:
            on_way = False
            if d == Direction.UP and c == Direction.UP and f >= p:
                on_way = True
            elif d == Direction.DOWN and c == Direction.DOWN and f <= p:
                on_way = True
                
            if on_way:
                dist = abs(f - p)
                reason = "вызов по пути в том же направлении"
            else:
                targets = elev.get_targets()
                targets.add(p)
                if d == Direction.UP:
                    m = max(targets)
                else:
                    m = min(targets)
                
                dist = abs(m - p) + abs(m - f)
                reason = f"вызов не по пути — через крайнюю цель {m}"
        
        
        current_targets = elev.get_targets()
        n = len(current_targets)
            
        self.explain(f"Вызов {f} {c.value}, {elev.name}: p={p}, "
                     f"направление={d.value}, цели={sorted(current_targets)}; "
                     f"{reason}; стоимость = {dist} + {n} = {dist + n}.")
        return dist + n

    def step_elevator(self, elev: Elevator, t: int):
        
        if elev.state == ElevatorState.IDLE:
            self.make_decision(elev, arrived=False, doors_closed=False)
            return

        if t < elev.action_end_time:
            return

        prev_state = elev.state
        
        if prev_state == ElevatorState.MOVING:
            elev.floor = elev.last_move_to
            self.make_decision(elev, arrived=True, doors_closed=False)
            
        elif prev_state == ElevatorState.OPENING:
            elev.state = ElevatorState.OPEN
            self.perform_boarding_step(elev, t)
            
        elif prev_state == ElevatorState.OPEN:
            self.perform_boarding_step(elev, t)
            
        elif prev_state == ElevatorState.CLOSING:
            self.make_decision(elev, arrived=False, doors_closed=True)

    def perform_boarding_step(self, elev: Elevator, t: int):
        
        f = elev.floor
        s = elev.current_door_dir
        
        exiting_passenger = None
        for p in elev.passengers:
            if p.to_floor == f:
                exiting_passenger = p
                break
        
        if exiting_passenger:
            self.explain(f"{elev.name}: {exiting_passenger.id} выходит на своём этаже {f}; "
                         "выход имеет приоритет перед входом (правило 4.6.1).")
            elev.passengers.remove(exiting_passenger)
            exiting_passenger.state = "EXITED"
            exiting_passenger.exit_time = t
            self.add_log(f"{elev.name} EXIT {exiting_passenger.id}")
            elev.action_end_time = t + 1
            return

        if len(elev.passengers) < elev.capacity:
            waiting = [p for p in self.passengers if p.state == "WAITING" and p.from_floor == f and p.desired_direction == s]
            if waiting:
                entering_passenger = waiting[0]
                self.explain(f"{elev.name}: входит {entering_passenger.id} — первый в очереди "
                             f"в направлении {s.value}; есть место, выходящих нет (4.6.2).")
                elev.passengers.append(entering_passenger)
                entering_passenger.state = "IN_ELEVATOR"
                entering_passenger.entry_time = t
                self.add_log(f"{elev.name} ENTER {entering_passenger.id}")
                elev.action_end_time = t + 1
                return

        reason = "лифт полон" if len(elev.passengers) >= elev.capacity else "нет ожидающих в этом направлении"
        self.explain(f"{elev.name}: закрываем двери — выходящих нет, {reason} (4.6.3).")
        self.start_closing_doors(elev, t)

    def start_opening_doors(self, elev: Elevator, t: int, dir: Direction):
        elev.state = ElevatorState.OPENING
        elev.direction = dir
        elev.current_door_dir = dir
        elev.action_end_time = t + elev.door_time
        self.add_log(f"{elev.name} OPEN {elev.floor} {dir.value}")
        
        for call in self.calls:
            if call.active and call.floor == elev.floor and call.direction == dir:
                self.explain(f"Вызов {call.floor} {dir.value} погашен при открытии дверей "
                             f"{elev.name}; снят с {call.assigned_to or 'очереди назначения'}.")
                call.active = False
                for owner in self.elevators:
                    if call in owner.assigned_calls:
                        owner.assigned_calls.remove(call)
                call.assigned_to = None
                if call in self.active_unassigned_calls:
                    self.active_unassigned_calls.remove(call)
                break

    def start_closing_doors(self, elev: Elevator, t: int):
        elev.state = ElevatorState.CLOSING
        elev.action_end_time = t + elev.door_time
        self.add_log(f"{elev.name} CLOSE {elev.floor}")

    def start_moving(self, elev: Elevator, t: int, target_floor: int):
        if target_floor > elev.floor:
            dest = elev.floor + 1
            elev.direction = Direction.UP
        elif target_floor < elev.floor:
            dest = elev.floor - 1
            elev.direction = Direction.DOWN
        else:
            return

        elev.state = ElevatorState.MOVING
        elev.last_move_from = elev.floor
        elev.last_move_to = dest
        elev.action_end_time = t + elev.move_time
        self.add_log(f"{elev.name} MOVE {elev.last_move_from} {dest}")
        self.floors_moved += 1

    def get_stop_direction_for_rule_4(self, current_d, calls):
        has_up = any(c.direction == Direction.UP for c in calls)
        has_down = any(c.direction == Direction.DOWN for c in calls)
        
        if current_d == Direction.UP:
            if has_up:
                return Direction.UP
            if has_down:
                return Direction.DOWN
        elif current_d == Direction.DOWN:
            if has_down:
                return Direction.DOWN
            if has_up:
                return Direction.UP
        
        if has_up:
            return Direction.UP
        if has_down:
            return Direction.DOWN
        
        return Direction.UP

    def make_decision(self, elev: Elevator, arrived: bool, doors_closed: bool):
        
        f = elev.floor
        d = elev.direction
        
        def should_stop():
            if any(p.to_floor == f for p in elev.passengers):
                return True
            
            
            assigned_calls_here = [c for c in elev.assigned_calls if c.active and c.floor == f]
            
            if not assigned_calls_here:
                return False
                
            if len(elev.passengers) >= elev.capacity:
                return False
                return False

            has_up = any(c.direction == Direction.UP for c in assigned_calls_here)
            has_down = any(c.direction == Direction.DOWN for c in assigned_calls_here)
            
            if d == Direction.UP:
                if has_up: return True
                if has_down and not elev.has_targets_ahead(): return True
            elif d == Direction.DOWN:
                if has_down: return True
                if has_up and not elev.has_targets_ahead(): return True
            else:
                pass
                
            return False

        def get_stop_direction():
            not_full = len(elev.passengers) < elev.capacity
            assigned_here = {
                c.direction for c in elev.assigned_calls
                if c.active and c.floor == f
            }
            if (not_full and d in assigned_here) or elev.has_targets_ahead():
                return d
            opposite = Direction.DOWN if d == Direction.UP else Direction.UP
            if not_full and opposite in assigned_here:
                return opposite
            return d


        if arrived and should_stop():
            s = get_stop_direction()
            if any(p.to_floor == f for p in elev.passengers):
                reason = "пассажиру нужно выйти на этом этаже"
            elif any(c.active and c.floor == f and c.direction == d for c in elev.assigned_calls):
                reason = "есть назначенный вызов по направлению движения и свободное место"
            else:
                reason = "есть обратный вызов и свободное место, впереди целей нет"
            self.explain(f"{elev.name}: правило 4.7.1 — остановка после прибытия: {reason}; "
                         f"направление дверей {s.value}.")
            self.start_opening_doors(elev, self.time, s)
            return

        if doors_closed:
            if len(elev.passengers) < elev.capacity:
                match = next((c for c in elev.assigned_calls if c.active and c.floor == f and c.direction == d), None)
                if match:
                    self.explain(f"{elev.name}: правило 4.7.2 — после закрытия появился "
                                 "назначенный вызов на этом этаже в том же направлении; открываем снова.")
                    self.start_opening_doors(elev, self.time, d)
                    return

        if d != Direction.NONE and elev.has_targets_ahead():
            next_f = elev.next_stop_in_direction()
            if next_f is not None:
                self.explain(f"{elev.name}: правило 4.7.3 — впереди есть цель {next_f}; "
                             f"продолжаем движение {d.value}.")
                self.start_moving(elev, self.time, next_f)
                return

        if len(elev.passengers) < elev.capacity:
            assigned_calls_here = [c for c in elev.assigned_calls if c.active and c.floor == f]
            if assigned_calls_here:
                s = self.get_stop_direction_for_rule_4(d, assigned_calls_here)
                self.explain(f"{elev.name}: правило 4.7.4 — назначенный вызов на текущем "
                             f"этаже и есть место; открываем в направлении {s.value}.")
                self.start_opening_doors(elev, self.time, s)
                return

        targets = elev.get_targets()
        other_targets = [t for t in targets if t != f]
        
        if other_targets:
            other_targets.sort(key=lambda x: (abs(x - f), -x))
            next_f = other_targets[0]
            self.explain(f"{elev.name}: правило 4.7.5 — выбираем ближайшую цель {next_f} "
                         f"из {sorted(other_targets)} (при равенстве — верхнюю).")
            self.start_moving(elev, self.time, next_f)
            return

        if elev.state != ElevatorState.IDLE:
            self.explain(f"{elev.name}: правило 4.7.6 — целей больше нет, лифт свободен.")
            self.add_log(f"{elev.name} IDLE {f}")
            elev.state = ElevatorState.IDLE
            elev.direction = Direction.NONE
            elev.current_door_dir = Direction.NONE
            
    def get_stop_direction_for_rule_4(self, current_d, calls):
        has_up = any(c.direction == Direction.UP for c in calls)
        has_down = any(c.direction == Direction.DOWN for c in calls)
        
        if current_d == Direction.UP:
            if has_up: return Direction.UP
            if has_down: return Direction.DOWN
        elif current_d == Direction.DOWN:
            if has_down: return Direction.DOWN
            if has_up: return Direction.UP
            
        if has_up: return Direction.UP
        if has_down: return Direction.DOWN
        
        return Direction.UP

    def calculate_stats(self):
        total_wait = 0
        max_wait = 0
        total_travel = 0
        count = 0
        
        for p in self.passengers:
            if p.state == "EXITED":
                wait = p.entry_time - p.appear_time
                travel = p.exit_time - p.appear_time
                
                total_wait += wait
                if wait > max_wait:
                    max_wait = wait
                total_travel += travel
                count += 1
        
        avg_wait = total_wait / count if count > 0 else 0.0
        avg_travel = total_travel / count if count > 0 else 0.0
        
        return {
            "passengers": count,
            "avg_wait": avg_wait,
            "max_wait": max_wait,
            "avg_travel": avg_travel,
            "floors_moved": self.floors_moved
        }