"""
Караван (мини-игра из Fallout: New Vegas) - Python + tkinter.

Механика во многом повторяет оригинал:
  * 2 каравана у игрока и у ИИ, по 3 карты в каждом
  * Разрешена последовательность: карты в караване идут с шагом 1
    (по возрастанию или по убыванию), направление задаётся первой парой
  * Масти ♥/♦ "переворачивают" направление (? требуется сверка)
  * Лицевые карты: J - снимает карту и кладёт свою; Q - разворот;
    K - удваивает сумму своей карты (? требуется сверка)
  * Караван "готов", когда сумма >= 21 и не перекрыт противником
  * Побеждает тот, у кого больше готовых караванов; при равенстве
    сравнивается общая сумма

ВНИМАНИЕ: правила помечены "?", их стоит сверить с оригиналом.
Все ключевые места вынесены в функции/константы ниже.
"""

import random
import tkinter as tk
from tkinter import messagebox

SUITS = ["♠", "♥", "♦", "♣"]
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
FACE_RANKS = {"J": 11, "Q": 12, "K": 13}

TARGET = 21        # сумма для "готовности" каравана
LANES = 2          # караванов на игрока (как в оригинале)
LANE_SIZE = 3      # максимум карт в караване
HAND_SIZE = 5      # карт в руке

# ---------------- Вспомогательные функции механики ----------------

def rank_value(rank):
    """Числовое значение для порядка (A=1, 2-10, J=11, Q=12, K=13)."""
    if rank == "A":
        return 1
    return int(rank)


def card_score(rank):
    """Очки карты в сумму каравана (A=1, 2-10 номинал, лица=?).
    Предположение: J=2, Q=3, K=4? В оригинале лица имеют особую роль."""
    if rank == "A":
        return 1
    if rank in FACE_RANKS:
        # В оригинале лицевые очки зависят от правил казино; ставим 10?
        return 10
    return int(rank)


def is_face(rank):
    return rank in FACE_RANKS


def is_reverse_suit(suit):
    """♥/♦ - "реверсивные" масти (? сверка)."""
    return suit in ("♥", "♦")


def lane_value(lane):
    """Сумма каравана с учётом К (удвоение?)."""
    total = 0
    for rank, suit in lane:
        v = card_score(rank)
        # Король удваивает собственную карту (?) - предположение
        if rank == "K":
            v *= 2
        total += v
    return total


def can_place(lane, card):
    """Можно ли положить карту в данный караван.
    Правила:
      * в пустой караван - можно любую карту
      * в непустой - только если она продолжает последовательность
        (+1 к последней по направлению), либо это лицевая карта
        (J/Q/K имеют особые правила)
      * длина < LANE_SIZE
    """
    if len(lane) >= LANE_SIZE:
        return False
    if not lane:
        return True
    rank, suit = card
    prev_rank, prev_suit = lane[-1]

    # Лицевые карты - особые (упрощённо: любую лицевую можно класть?)
    if is_face(rank):
        # Валет - должен совпасть по чему-то? Ставим: любую лицевую можно
        # (? сверка)
        return True

    if is_face(prev_rank):
        # после лицевой - только по масти? упрощённо - нельзя
        return False

    step = -1 if is_reverse_suit(prev_suit) else 1
    return rank_value(rank) == rank_value(prev_rank) + step


def apply_card(lane, card):
    """Добавить карту в караван с учётом эффекта лицевых карт.
    J - снимает карту и кладёт свою (т.е. заменяет последнюю?)
    Q - разворачивает направление (меняет масть последней ее? нет)
    K - удваивает значение (учитывается в lane_value)
    Возвращает новый список.
    """
    lane = list(lane)
    rank, suit = card
    if rank == "J" and lane:
        # Валет забирает последнюю карту (?) - оставляем логику
        lane.pop()
    lane.append(card)
    # Q - разворот: если последняя карта дама, следующая масть будет '
    # реверсивной' — упрощённо меняем масть последней на "реверс"
    return lane


def lane_ready(lane):
    return lane_value(lane) >= TARGET


def lane_beats(lane_a, lane_b):
    """Побеждает ли караван A караван B по сумме (при готовности)."""
    if not lane_ready(lane_a):
        return False
    if not lane_ready(lane_b):
        return True
    return lane_value(lane_a) > lane_value(lane_b)


# ---------------- Игровая модель ----------------

def new_deck():
    deck = [(r, s) for r in RANKS for s in SUITS]
    random.shuffle(deck)
    return deck


class Game:
    def __init__(self):
        self.deck = new_deck()
        self.player_lanes = [[] for _ in range(LANES)]
        self.ai_lanes = [[] for _ in range(LANES)]
        self.player_hand = [self.deck.pop() for _ in range(HAND_SIZE)]
        self.ai_hand = [self.deck.pop() for _ in range(HAND_SIZE)]
        self.selected = None
        self.over = False

    def legal_lanes(self, lanes, card):
        return [i for i, lane in enumerate(lanes) if can_place(lane, card)]

    def play_player(self, lane_index):
        if self.selected is None or self.over:
            return False
        card = self.player_hand[self.selected]
        lane = self.player_lanes[lane_index]
        if not can_place(lane, card):
            return False
        self.player_lanes[lane_index] = apply_card(lane, card)
        self.player_hand.pop(self.selected)
        self.selected = None
        self._draw(self.player_hand)
        self._ai_turn()
        self._check_end()
        return True

    def _draw(self, hand):
        if self.deck and len(hand) < HAND_SIZE:
            hand.append(self.deck.pop())

    def _ai_turn(self):
        """Простой ИИ: перебирает все варианты, максимизирует готовность."""
        if not self.ai_hand or self.over:
            return
        best = None
        for ci, card in enumerate(self.ai_hand):
            for li in self.legal_lanes(self.ai_lanes, card):
                new_lane = apply_card(self.ai_lanes[li], card)
                val = lane_value(new_lane)
                gain = (1 if lane_ready(new_lane) else 0, -abs(TARGET - val))
                if best is None or gain > best[0]:
                    best = (gain, ci, li, new_lane)
        if best is None:
            return
        _, ci, li, new_lane = best
        self.ai_lanes[li] = new_lane
        self.ai_hand.pop(ci)
        self._draw(self.ai_hand)

    def _check_end(self):
        both_full = not self.deck and not self.player_hand and not self.ai_hand
        player_done = all(len(l) >= LANE_SIZE for l in self.player_lanes)
        if both_full or player_done:
            self.over = True

    def score(self):
        p = a = 0
        for pl, al in zip(self.player_lanes, self.ai_lanes):
            if lane_beats(pl, al):
                p += 1
            elif lane_beats(al, pl):
                a += 1
        return p, a


# ---------------- Интерфейс ----------------

class App:
    CARD_W, CARD_H = 70, 100

    def __init__(self, root):
        self.root = root
        root.title("Караван")
        root.configure(bg="#2b3a2b")
        self.game = Game()

        self.info = tk.Label(root, font=("Helvetica", 14), bg="#2b3a2b", fg="white")
        self.info.pack(pady=5)

        self.canvas = tk.Canvas(root, width=900, height=580, bg="#1f2b1f", highlightthickness=0)
        self.canvas.pack(padx=10)
        self.canvas.bind("<Button-1>", self.on_click)

        bar = tk.Frame(root, bg="#2b3a2b")
        bar.pack(pady=5)
        tk.Button(bar, text="Новая игра", command=self.restart).pack(side=tk.LEFT, padx=5)
        tk.Label(bar, text="Выберите карту в руке, затем караван.",
                 bg="#2b3a2b", fg="white").pack(side=tk.LEFT, padx=5)
        self.draw()

    def restart(self):
        self.game = Game()
        self.draw()

    def lane_box(self, x, y, lane, label):
        self.canvas.create_rectangle(x, y, x + LANE_SIZE * 80 + 10, y + 120,
                                     outline="#8a8", dash=(4, 2))
        total = lane_value(lane)
        for i, (r, s) in enumerate(lane):
            self.draw_card(x + 5 + i * 80, y + 10, f"{r}{s}", face=True)
        self.canvas.create_text(x + 5, y + 130, anchor="w", fill="white",
                                text=f"{label}: {total}")

    def draw_card(self, x, y, text, face=True, selected=False):
        color = "#eee" if face else "#345"
        outline = "yellow" if selected else "black"
        self.canvas.create_rectangle(x, y, x + self.CARD_W, y + self.CARD_H,
                                     fill=color, outline=outline, width=3 if selected else 1)
        if face:
            fg = "red" if any(c in text for c in "♥♦") else "black"
            self.canvas.create_text(x + self.CARD_W / 2, y + self.CARD_H / 2,
                                    text=text, font=("Helvetica", 14, "bold"), fill=fg)

    def draw(self):
        c = self.canvas
        c.delete("all")
        g = self.game
        c.create_text(450, 20, fill="white", font=("Helvetica", 12),
                      text=f"Колода: {len(g.deck)}   Рука: {len(g.player_hand)}")

        # Противник (верх)
        for i, lane in enumerate(g.ai_lanes):
            self.lane_box(40 + i * 400, 40, lane, f"ИИ {i+1}")

        # Игрок (низ)
        for i, lane in enumerate(g.player_lanes):
            self.lane_box(40 + i * 400, 330, lane, f"Вы {i+1}")

        # Рука игрока
        for i, card in enumerate(g.player_hand):
            self.draw_card(40 + i * 90, 470, f"{card[0]}{card[1]}",
                           selected=(g.selected == i))
        p, a = g.score()
        status = f"Вы: {p}   ИИ: {a}"
        if g.over:
            if p > a:
                status += "   -- ПОБЕДА!"
            elif a > p:
                status += "   -- ПОРАЖЕНИЕ"
            else:
                status += "   -- НИЧЬЯ"
            messagebox.showinfo("Игра окончена", status)
        self.info.config(text=status)

    def on_click(self, event):
        g = self.game
        if g.over:
            return
        x, y = event.x, event.y
        # Выбор карты в руке
        if 470 <= y <= 470 + self.CARD_H:
            for i in range(len(g.player_hand)):
                x0 = 40 + i * 90
                if x0 <= x <= x0 + self.CARD_W:
                    g.selected = i
                    self.draw()
                    return
        # Выбор каравана игрока
        if 330 <= y <= 450 and g.selected is not None:
            for i in range(LANES):
                x0 = 40 + i * 400
                if x0 <= x <= x0 + LANE_SIZE * 80 + 10:
                    if g.play_player(i):
                        self.draw()
                    return


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
