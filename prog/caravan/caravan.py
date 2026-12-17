"""Караван — карточная игра для Python 3.9+."""
import sys
import os

try:
    from .game import Game, Action
    from .bot import choose_action
except ImportError:
    from game import Game, Action
    from bot import choose_action

PORTS = [(f'Караван {i}', 21, 26) for i in range(1, 4)]



RULES = '''Цель каждого каравана — 21–26. Когда во всех трёх парах
есть лидер, побеждает игрок, выигравший минимум две пары.
Большая сумма в диапазоне побеждает меньшую; равенство
или две суммы вне диапазона не определяют лидера.

Начало: 8 карт. Выложите по одной числовой карте в каждый
свой караван без добора; затем в руке максимум 5 карт.
Неподходящую карту можно заменить, если колода не пуста.

Выберите карту, затем подсвеченную цель. A = 1.
Вторая карта задаёт направление. Соблюдайте его либо
совпадение активной масти. Равные соседние номиналы запрещены.

Фигуры действуют на обеих сторонах, но не на пустом ряду:
J — убрать карту вместе с усилениями.
K — удвоить стоимость; несколько королей дают ×2, ×4, ×8…
Q — на последнюю карту: сменить масть и развернуть направление.
На одиночной карте дама меняет масть, направление ещё не задано.

Снос своего каравана занимает ход. Все его карты возвращаются
в вашу колоду. Это полезно при переборе. Замена карты — тоже ход.
При пустой колоде добор прекращается. Два вынужденных пропуска
подряд — ничья. После вашего действия отвечает соперник.

Учебная версия: рука 8/3/5 и возврат после сноса заданы
преподавателем. Джокеров и редактора колод нет.'''


class Table:
    """Представление; все решения о допустимости принимает Game."""

    def __init__(self, root):
        global tk, messagebox
        import tkinter as tk
        from tkinter import messagebox
        self.root = root
        self.bot_job = None
        root.title('Караван')
        root.geometry('1040x780')
        root.minsize(900, 680)
        root.configure(bg='#10232b')
        self.reset()

    def reset(self):
        if self.bot_job is not None:
            self.root.after_cancel(self.bot_job)
            self.bot_job = None
        self.game = Game()
        self.selected = None
        self.draw()

    def result(self):
        return 'Ничья' if self.game.draw else 'Победа!' if self.game.winner == 0 else 'Поражение'

    def bot_step(self):
        self.bot_job = None
        if not self.game.finished and self.game.current == 1:
            self.game.apply(choose_action(self.game))
            self.draw()
            if self.game.finished:
                messagebox.showinfo('Партия завершена', self.result())
            self.schedule_bot()

    def schedule_bot(self):
        if not self.game.finished and self.game.current == 1 and self.bot_job is None:
            self.bot_job = self.root.after(350, self.bot_step)

    def choose(self, index):
        if self.game.finished or self.game.current != 0:
            return
        self.selected = None if index == self.selected else index
        self.draw()

    def submit(self, action):
        if self.game.finished or self.game.current != 0:
            return
        try:
            self.game.apply(action)
        except ValueError as error:
            messagebox.showwarning('Недопустимый ход', str(error))
            return
        self.selected = None
        self.draw()
        if self.game.finished:
            messagebox.showinfo('Партия завершена', self.result())
        self.schedule_bot()

    def draw(self):
        g = self.game
        old_view = getattr(self, 'view', None)
        bg, panel, gold, mint = '#10232b', '#1b3941', '#ffd58a', '#8ce0c6'
        view = tk.Frame(self.root, bg=bg)
        view.place(relx=0, rely=0, relwidth=1, relheight=1)
        canvas = tk.Canvas(view, bg=bg, highlightthickness=0)
        scroll = tk.Scrollbar(view, orient='vertical', command=canvas.yview)
        scroll.pack(side='right', fill='y')
        canvas.pack(side='left', fill='both', expand=True)
        canvas.configure(yscrollcommand=scroll.set)
        root = tk.Frame(canvas, bg=bg)
        content = canvas.create_window((0, 0), window=root, anchor='nw')
        root.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>', lambda e: canvas.itemconfigure(content, width=e.width))
        self.view = view

        def text(parent, title, size=13, color='white', **kw):
            return tk.Label(parent, text=title, fg=color, bg=parent['bg'],
                            font=('Helvetica', size, 'bold'), **kw)

        def button(parent, title, command, active=False):
            return tk.Button(parent, text=title, command=command, padx=8, pady=6,
                             bg=gold if active else '#315461',
                             fg=bg if active else 'white', font=('Helvetica', 13, 'bold'))

        top = tk.Frame(root, bg=bg)
        top.pack(fill='x', padx=16, pady=10)
        text(top, 'КАРАВАН', 19, gold).pack(side='left')
        button(top, 'Новая партия', self.reset).pack(side='right', padx=4)
        button(top, 'Правила', lambda: messagebox.showinfo('Правила', RULES)).pack(side='right')
        if g.finished:
            title = self.result()
        else:
            phase = 'Формирование караванов' if g.setup else 'Основная игра'
            title = f'{phase} • Ход {g.turn} • {g.players[g.current].name}'
        text(root, title, 16, mint).pack()
        text(root, '\n'.join(g.log[-3:]), 11, wraplength=850).pack(pady=5)
        leaders = g.leaders()
        hand = g.players[0].hand
        actions = g.legal_actions() if g.current == 0 else []
        targets = {(a.owner, a.port, a.target): a for a in actions
                   if a.kind == 'play' and a.index == self.selected}
        field = tk.Frame(root, bg=bg)
        field.pack(fill='x', padx=16, pady=5)
        for port, (name, low, high) in enumerate(PORTS):
            box = tk.Frame(field, bg=panel, padx=5, pady=6)
            box.grid(row=0, column=port, padx=4, sticky='nsew')
            field.columnconfigure(port, weight=1, uniform='ports')
            text(box, f'{name} • цель {low}–{high}', 15, gold).pack()
            result = {0: 'Вы лидируете', 1: 'Соперник лидирует', None: 'Нет лидера'}[leaders[port]]
            text(box, result, 13, mint).pack()
            for side in (1, 0):
                caravan = g.players[side].caravans[port]
                row = caravan.loads
                value = caravan.total()
                arrow = {0: '·', 1: '↑', -1: '↓'}[caravan.direction]
                color = mint if leaders[port] == side else '#ff9782' if value > high else 'white'
                note = (f'не хватает {low-value}' if value < low else
                        f'перебор на {value-high}' if value > high else 'в пределах цели')
                text(box, f'{g.players[side].name}: {value}  {arrow} {caravan.suit}', 14, color).pack(pady=3)
                text(box, note, 12, color).pack()
                strip = tk.Frame(box, bg=panel)
                strip.pack(fill='x', pady=3)
                for index, item in enumerate(row):
                    target = (side, port, index)
                    # Вертикальная раскладка не обрезает длинные ряды.
                    if target in targets:
                        widget = button(strip, str(item), lambda a=targets[target]: self.submit(a), True)
                    else:
                        widget = text(strip, str(item), 13, wraplength=230)
                    widget.pack(fill='x', pady=2)
                target = (side, port, len(row))
                if target in targets:
                    button(strip, '+', lambda a=targets[target]: self.submit(a), True).pack(fill='x')
                elif not row:
                    text(strip, '—', 14).pack()
                dismantle = Action('dismantle', owner=side, port=port)
                if dismantle in actions:
                    button(box, 'Снести свой караван', lambda a=dismantle: self.submit(a)).pack(pady=4)
        if g.finished:
            text(root, 'Партия завершена. Начните новую партию.', 14, gold).pack(pady=10)
        elif g.current == 1:
            text(root, 'Соперник выбирает ход…', 14, gold).pack(pady=10)
        else:
            hint = 'Выберите карту из руки'
            if self.selected is not None:
                hint = 'Нажмите «+» или выделенную карту' if targets else 'Нет целей. Выберите другую карту или замените эту.'
            text(root, hint, 13, gold, wraplength=850).pack(pady=4)
            rack = tk.Frame(root, bg=bg)
            rack.pack(pady=10)
            for index, card in enumerate(hand):
                widget = button(rack, str(card), lambda i=index: self.choose(i), index == self.selected)
                widget.config(font=('Helvetica', 18, 'bold'), width=3, pady=20,
                              bg=gold if index == self.selected else '#f5eedc',
                              fg='#a53630' if card.suit in '♥♦' else bg)
                widget.pack(side='left', padx=4)
            replace = Action('replace', self.selected if self.selected is not None else -1)
            if replace in actions:
                button(root, 'Заменить выбранную карту', lambda: self.submit(replace)).pack(pady=4)
            if Action('pass') in actions:
                button(root, 'Нет действий — пропустить', lambda: self.submit(Action('pass'))).pack()
        text(root, 'J убрать • Q развернуть • K удвоить | В колоде: ' + str(len(g.players[0].deck)), 12, mint).pack(pady=8)
        root.update_idletasks()
        view.lift()
        if old_view is not None:
            old_view.destroy()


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
