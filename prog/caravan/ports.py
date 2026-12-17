"""Караван — карточная игра для Python 3.9+."""
import random
import sys
import os
from dataclasses import dataclass, replace

PORTS = [('Караван 1', 18, 23), ('Караван 2', 21, 26), ('Караван 3', 24, 29)]
SPECIAL = ['J', 'Q', 'K']


def deal():
    cards = [(r, s) for s in '♠♥♦♣' for r in [*range(1, 11), *SPECIAL]]
    random.shuffle(cards)
    return cards


def label(card):
    r, s = card
    return ('A' if r == 1 else str(r)) + s


@dataclass(frozen=True)
class Cargo:
    card: tuple
    factor: int = 1
    queen: str = ''

    @property
    def value(self):
        return self.card[0] * self.factor

    def text(self):
        return label(self.card) + (f'×{self.factor}' if self.factor > 1 else '') + self.queen


def heading(row):
    if len(row) < 2:
        return 0
    d = 1 if row[-1].card[0] > row[-2].card[0] else -1
    return -d if row[-1].queen else d


def total(row):
    return sum(item.value for item in row)


def destinations(board, side, card):
    rank, suit = card
    for owner, rows in enumerate(board):
        for port, row in enumerate(rows):
            if isinstance(rank, int):
                if owner != side:
                    continue
                if row:
                    last = row[-1]
                    delta = rank - last.card[0]
                    if not delta or (delta * heading(row) < 0 and suit != (last.queen or last.card[1])):
                        continue
                yield owner, port, len(row)
            else:
                for i, item in enumerate(row):
                    if rank == 'Q' and (i != len(row)-1 or item.queen or len(row) < 2):
                        continue
                    if rank == 'K' and item.factor >= 4:
                        continue
                    yield owner, port, i


def changed(row, card, i):
    row = row.copy()
    rank, suit = card
    if rank == 'J':
        row.pop(i)
    elif rank == 'Q':
        row[i] = replace(row[i], queen=suit)
    elif rank == 'K':
        row[i] = replace(row[i], factor=row[i].factor * 2)
    else:
        row.append(Cargo(card))
    return row


def winner(port, a, b):
    _, low, high = PORTS[port]
    a, b = [x if low <= x <= high else 0 for x in (a, b)]
    return None if a == b else int(b > a)


class Match:
    def __init__(self):
        self.board = [[[] for _ in PORTS] for _ in range(2)]
        self.decks = [deal(), deal()]
        self.hands = [[deck.pop() for _ in range(7)] for deck in self.decks]
        self.points = [0, 0]
        self.turn = 1
        self.paused = False
        self.log = 'Наберите больше соперника, не выходя за указанный диапазон.\nПосле четырёх ходов каждого игрока подводятся итоги этапа.'

    def leaders(self):
        return [winner(p, total(a), total(b)) for p, (a, b) in enumerate(zip(*self.board))]

    def move(self, side, index, target):
        card = self.hands[side][index]
        actor = 'Соперник' if side else 'Вы'
        description = 'сброс карты'
        if target is not None:
            if target not in destinations(self.board, side, card):
                raise ValueError('Недопустимый ход')
            owner, p, i = target
            row = self.board[owner][p]
            updated = changed(row, card, i)
            action = 'добавление карты'
            if i < len(row):
                effect = {'J': 'удаление', 'K': 'удвоение', 'Q': 'смена направления на карте'}[card[0]]
                action = f'{effect} {row[i].text()}'
            where = 'ваш ряд' if owner == 0 else 'ряд соперника'
            description = f'{PORTS[p][0]}, {where} — {action}. Сумма: {total(row)} → {total(updated)}'
            self.board[owner][p] = updated
        self.hands[side][index] = self.decks[side].pop()
        return f'{actor} ({label(card)}): {description}'

    def bot(self):
        options = []
        for idx, card in enumerate(self.hands[1]):
            options.append((-1 if isinstance(card[0], int) else -3, idx, None))
            for target in destinations(self.board, 1, card):
                owner, p, i = target
                row = self.board[owner][p]
                sums = [total(rows[p]) for rows in self.board]
                _, low, high = PORTS[p]

                def utility():
                    def worth(x):
                        return x + (25 if x >= low else 0) if x <= high else -8
                    lead = winner(p, *sums)
                    bonus = 90 if self.turn % 4 == 0 else 28
                    return worth(sums[1]) - worth(sums[0]) + {None: 0, 0: -bonus, 1: bonus}[lead]

                before = utility()
                sums[owner] = total(changed(row, card, i))
                gain = utility() - before
                if card[0] == 'Q':
                    gain = -2
                options.append((gain, idx, target))
        _, idx, target = max(options, key=lambda opt: opt[0] + random.random())
        return self.move(1, idx, target)

    def next_stage(self):
        if self.paused and self.turn <= 12:
            self.board = [[[] for _ in PORTS] for _ in range(2)]
            self.paused = False
            self.log = 'Новый этап. Стол очищен, карты в руке и очки сохранены.\nУ каждого игрока четыре хода.'

    def play(self, index, target):
        if self.paused or self.turn > 12:
            return
        self.log = self.move(0, index, target) + '\n' + self.bot()
        if self.turn % 4 == 0:
            leaders = self.leaders()
            for side in (0, 1):
                self.points[side] += leaders.count(side)
            self.paused = True
        self.turn += 1


RULES = '''В партии 3 этапа по 4 хода каждого игрока. Побеждает тот,
кто набрал больше очков. В конце этапа каждый караван даёт
1 очко за большую сумму в указанном диапазоне. При равенстве
или двух суммах вне диапазона очко не получает никто.
Стол очищается при переходе к следующему этапу. Рука остаётся.

Выберите карту, затем подсвеченную цель. Вместо хода
можно сбросить карту. После вашего хода отвечает соперник.

A = 1. Числа идут только в свой ряд. Вторая карта задаёт
направление. Дальше соблюдайте его или совпадение масти.
Соседние номиналы не могут быть равны. Смена направления
по масти задаёт новое направление.

Фигуры действуют на любом поле. Нажмите на саму карту:
J — убрать карту вместе с усилениями.
K — удвоить карту (до ×4).
Q — развернуть ряд из двух или более карт и сменить масть.
Только на крайнюю карту, не более одной дамы на карту.
Стрелка показывает направление, масть рядом — активную.'''


class Table:
    def __init__(self, root):
        self.root = root
        root.title('Караван')
        root.configure(bg='#10232b')
        self.reset()

    def reset(self):
        self.game = Match()
        self.selected = None
        self.draw()

    def next_stage(self):
        self.game.next_stage()
        self.draw()

    def choose(self, i):
        self.selected = None if i == self.selected else i
        self.draw()

    def submit(self, target):
        self.game.play(self.selected, target)
        self.selected = None
        self.draw()

    def draw(self):
        window, g = self.root, self.game
        old_view = getattr(self, 'view', None)
        root = tk.Frame(window, bg='#10232b')
        root.place(relx=0, rely=0, relwidth=1, relheight=1)
        root.lift()
        self.view = root

        def finish_draw():
            root.update_idletasks()
            root.lift()
            if old_view is not None:
                old_view.destroy()

        bg, panel, gold, mint = '#10232b', '#1b3941', '#ffd58a', '#8ce0c6'

        def text(parent, title, size=13, color='white', **kw):
            return tk.Label(parent, text=title, fg=color, bg=parent['bg'], font=('Helvetica', size, 'bold'), **kw)

        def button(parent, title, command, active=False):
            w = text(parent, title, 14, bg if active else 'white', padx=9, pady=8)
            w.config(bg=gold if active else '#315461', cursor='hand2', takefocus=True)
            w.bind('<Button-1>', lambda e: command())
            w.bind('<Return>', lambda e: command())
            return w

        def band():
            f = tk.Frame(root, bg=bg)
            f.pack(fill='x', padx=16, pady=5)
            return f

        top = band()
        text(top, 'КАРАВАН', 19, gold).pack(side='left')
        button(top, 'Новая партия', self.reset).pack(side='right', padx=4)
        button(top, 'Правила', lambda: messagebox.showinfo('Правила', RULES)).pack(side='right')
        a, b = g.points
        end = g.turn > 12
        if end:
            title = 'Победа' if a > b else 'Поражение' if b > a else 'Ничья'
        elif g.paused:
            title = f'Итоги этапа {g.turn // 4}'
        else:
            title = f'Этап {(g.turn-1)//4+1}/3   •   Ход {(g.turn-1)%4+1}/4'
        text(root, f'{title}       Вы  {a} : {b}  Соперник', 16, mint).pack()
        text(root, g.log, 12).pack(pady=5)
        leaders = g.leaders()
        hand = g.hands[0]
        targets = set() if self.selected is None else set(destinations(g.board, 0, hand[self.selected]))
        field = band()
        for p, (name, low, high) in enumerate(PORTS):
            box = tk.Frame(field, bg=panel, padx=5, pady=6)
            box.grid(row=0, column=p, padx=4, sticky='nsew')
            field.columnconfigure(p, weight=1, uniform='ports', minsize=268)
            text(box, f'{name}    •    цель {low}–{high}', 15, gold).pack()
            if g.paused:
                result = {0: '+1 вам', 1: '+1 сопернику', None: 'Без очков'}[leaders[p]]
            else:
                result = {0: 'Вы лидируете', 1: 'Соперник лидирует', None: 'Нет лидера'}[leaders[p]]
            text(box, result, 13, mint).pack()
            for side in (1, 0):
                row = g.board[side][p]
                value = total(row)
                status = ['Вы', 'Соперник'][side]
                arrow = {0: '·', 1: '↑', -1: '↓'}[heading(row)]
                suit = (row[-1].queen or row[-1].card[1]) if row else ''
                color = mint if leaders[p] == side else '#ff9782' if value > high else 'white'
                note = f'не хватает {low-value}' if value < low else f'перебор на {value-high}' if value > high else 'в пределах цели'
                text(box, f'{status}: {value}    {arrow} {suit}', 14, color).pack(pady=3)
                text(box, note, 12, color).pack()
                strip = tk.Frame(box, bg=panel, height=50, width=250)
                strip.pack()
                strip.pack_propagate(False)
                for i, item in enumerate(row):
                    t = side, p, i
                    if t in targets:
                        w = button(strip, item.text(), lambda t=t: self.submit(t), True)
                    else:
                        w = text(strip, item.text(), 13, padx=5)
                    w.pack(side='left', padx=1)
                t = side, p, len(row)
                if t in targets:
                    button(strip, '+', lambda t=t: self.submit(t), True).pack(side='left')
                elif not row:
                    text(strip, '—', 14).pack()
        if g.paused:
            text(root, f'Очки за этап: вы +{leaders.count(0)}, соперник +{leaders.count(1)}', 15, gold).pack(pady=6)
            if not end:
                text(root, 'При переходе стол очистится. Карты в руке и набранные очки останутся.').pack()
                button(root, 'Очистить стол и начать следующий этап', self.next_stage, True).pack(pady=10)
            finish_draw()
            return
        hint = 'Выберите карту из руки'
        if self.selected is not None:
            hint = 'Нажмите «+» или выделенную карту' if targets else 'Нет целей. Выберите другую карту или сбросьте эту.'
        text(root, hint, 13, gold).pack(pady=4)
        rack = tk.Frame(root, bg=bg)
        rack.pack(pady=10)
        for i, card in enumerate(hand):
            w = button(rack, label(card), lambda i=i: self.choose(i), i == self.selected)
            w.config(font=('Helvetica', 18, 'bold'), width=3, pady=20,
                     bg=gold if i == self.selected else '#f5eedc',
                     fg='#a53630' if card[1] in '♥♦' else bg)
            w.pack(side='left', padx=4)
        if self.selected is not None:
            button(rack, 'Сбросить', lambda: self.submit(None)).pack(side='left', padx=6)
        text(root, 'J  убрать     •     Q  развернуть     •     K  удвоить     |     В колоде: ' + str(len(g.decks[0])), 12, mint).pack(pady=8)
        finish_draw()


if __name__ == '__main__':
    try:
        import tkinter as tk
        from tkinter import messagebox
    except ModuleNotFoundError as error:
        system_python = '/usr/bin/python3'
        if (error.name in ('tkinter', '_tkinter') and sys.platform == 'darwin'
                and os.path.isfile(system_python) and not os.path.samefile(sys.executable, system_python)
                and not os.environ.get('PORTS_SYSTEM_PYTHON')):
            os.environ['PORTS_SYSTEM_PYTHON'] = '1'
            os.execv(system_python, [system_python, os.path.abspath(__file__)])
        raise SystemExit('Нужен Python с поддержкой tkinter.') from error
    root = tk.Tk()
    Table(root)
    root.mainloop()
