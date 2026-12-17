import tkinter as tk

try:
    from .game import Action
except ImportError:
    from game import Action

BG, PANEL, GOLD, MINT = '#101b21', '#1b2e35', '#ffd58a', '#8ce0c6'


def label(parent, text='', size=11, color='white', **options):
    return tk.Label(parent, text=text, bg=parent['bg'], fg=color,
                    font=('Segoe UI', size, 'bold'), **options)


def button(parent, text, command):
    return tk.Button(parent, text=text, command=command, bg='#2b424a', fg='#e8e1d1',
                     activebackground=GOLD, activeforeground=BG, relief='flat', bd=1,
                     highlightthickness=0, disabledforeground='#8c9b9f',
                     padx=12, pady=8, wraplength=230, font=('Segoe UI', 11, 'bold'))


class TableView:
    def __init__(self, table):
        self.table = table
        self.frame = tk.Frame(table.root, bg=BG)
        self.frame.pack(fill='both', expand=True)
        self.journal_panel = tk.Frame(self.frame, bg='#15262c', width=260,
                                      padx=16, pady=22)
        self.journal_panel.pack(side='left', fill='y')
        self.journal_panel.pack_propagate(False)
        label(self.journal_panel, 'ЖУРНАЛ ХОДОВ', 13, GOLD).pack(anchor='w')
        label(self.journal_panel, 'Последние действия игроков', 9, '#8c9b9f').pack(
            anchor='w', pady=(6, 16))
        tk.Frame(self.journal_panel, bg='#36505a', height=1).pack(fill='x')
        self.journal = label(self.journal_panel, size=10, color='#bdc8ca',
                             wraplength=220, justify='left', anchor='nw')
        self.journal.pack(fill='x', pady=(16, 0))
        self.canvas = tk.Canvas(self.frame, bg=BG, highlightthickness=0)
        scroll = tk.Scrollbar(self.frame, orient='vertical', command=self.canvas.yview)
        scroll.pack(side='right', fill='y')
        self.canvas.pack(side='left', fill='both', expand=True)
        self.canvas.configure(yscrollcommand=scroll.set)
        root = tk.Frame(self.canvas, bg=BG)
        content = self.canvas.create_window((0, 0), window=root, anchor='nw')
        root.bind('<Configure>', lambda e: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.bind('<Configure>', lambda e: self.canvas.itemconfigure(content, width=e.width))
        # Колесо привязано к этому окну, а не ко всему приложению.
        table.root.bind('<MouseWheel>', self.wheel)
        table.root.bind('<Button-4>', lambda e: self.canvas.yview_scroll(-3, 'units'))
        table.root.bind('<Button-5>', lambda e: self.canvas.yview_scroll(3, 'units'))
        top = tk.Frame(root, bg=BG)
        top.pack(fill='x', padx=26, pady=(20, 14))
        label(top, 'КАРАВАН', 27, GOLD).pack(side='left')
        button(top, 'Новая партия', table.open_builder).pack(side='right', padx=5)
        button(top, 'Правила', table.show_rules).pack(side='right')
        self.title = label(root, size=14, color=MINT)
        self.title.pack(fill='x', padx=26, pady=12)
        field = tk.Frame(root, bg=BG)
        field.pack(fill='x', padx=22)
        self.leaders = []
        self.rows = {}
        self.dismantle = {}
        for port in range(3):
            box = tk.Frame(field, bg=PANEL, padx=12, pady=14,
                           highlightthickness=1, highlightbackground='#36505a')
            box.grid(row=0, column=port, padx=4, sticky='nsew')
            field.columnconfigure(port, weight=1, uniform='ports')
            label(box, f'КАРАВАН {port + 1}', 14, GOLD).pack(anchor='w')
            label(box, 'ЦЕЛЬ 21–26', 9, '#a7b5b9').pack(anchor='w', pady=(3, 8))
            leader = label(box, color=MINT)
            leader.pack(anchor='w')
            self.leaders.append(leader)
            for side in (1, 0):
                tk.Frame(box, bg='#36505a', height=1).pack(fill='x', pady=(12, 8))
                summary = label(box, size=16)
                summary.pack(fill='x')
                meter = tk.Canvas(box, width=220, height=7, bg=BG, highlightthickness=0)
                meter.pack(fill='x', pady=6)
                note = label(box, size=9)
                note.pack(anchor='w')
                strip = tk.Frame(box, bg=PANEL)
                strip.pack(fill='x', pady=4)
                # Кнопки карт переиспользуются; скрываем только лишние.
                self.rows[side, port] = {'summary': summary, 'meter': meter,
                                         'note': note, 'strip': strip, 'cards': [], 'value': 0,
                                         'color': 'white'}
                meter.bind('<Configure>', lambda e, key=(side, port): self.paint_meter(key))
                plus = button(strip, '+', lambda: None)
                plus.configure(state='disabled', bg='#15262c')
                plus.pack(fill='x', pady=2)
                self.rows[side, port]['plus'] = plus
            action = Action('dismantle', owner=0, port=port)
            destroy = button(box, 'Снести свой караван', lambda a=action: table.submit(a))
            destroy.pack(pady=4)
            self.dismantle[port] = destroy
        rack_panel = tk.Frame(root, bg=PANEL, padx=16, pady=14)
        rack_panel.pack(fill='x', padx=26, pady=16)
        label(rack_panel, 'ВАША РУКА', 10, '#a7b5b9').pack(anchor='w')
        table.hint_widget = label(rack_panel, size=11, color=GOLD, height=2, wraplength=850)
        table.hint_widget.pack(pady=4)
        self.rack = tk.Frame(rack_panel, bg=PANEL)
        self.rack.pack(pady=8)
        self.hand = []
        table.replace_widget = button(rack_panel, 'Заменить выбранную карту', lambda: None)
        table.replace_widget.pack(pady=4)
        table.deck_widget = button(rack_panel, '', lambda: None)
        table.deck_widget.configure(wraplength=500)
        table.deck_widget.pack(pady=4)
        label(rack_panel, 'Добор после розыгрыша автоматический. Замена занимает ход.',
              9, '#a7b5b9').pack()
        self.pass_button = button(rack_panel, 'Нет действий — пропустить',
                                  lambda: table.submit(Action('pass')))
        self.pass_button.pack(pady=4)
        self.footer = label(root, size=10, color=GOLD)
        self.footer.pack(pady=8)
        # Журнал закреплён слева и не входит в прокручиваемое поле.

    def wheel(self, event):
        if self.frame.winfo_ismapped():
            self.canvas.yview_scroll(-1 if event.delta > 0 else 1, 'units')

    def paint_meter(self, key):
        row = self.rows[key]
        meter = row['meter']
        width = meter.winfo_width()
        meter.delete('all')
        meter.create_rectangle(0, 0, width * min(row['value'] / 26, 1), 7,
                               fill=row['color'], outline='')
        meter.create_line(width * 21 / 26, 0, width * 21 / 26, 7, fill=GOLD)

    def update(self):
        table, game = self.table, self.table.game
        active = not game.finished and game.current == 0
        actions = game.legal_actions() if active else []
        leaders = game.leaders()
        title = table.result() if game.finished else (
            f'{"Формирование караванов" if game.setup else "Основная игра"}'
            f' • Ход {game.turn} • {game.players[game.current].name}')
        self.title.configure(text=title)
        table.target_widgets = {}
        for port, leader in enumerate(leaders):
            self.leaders[port].configure(text={0: 'Вы лидируете', 1: 'Соперник лидирует',
                                               None: 'Нет лидера'}[leader])
            self.dismantle[port].configure(state='normal' if Action(
                'dismantle', owner=0, port=port) in actions else 'disabled')
            for side in (1, 0):
                caravan = game.players[side].caravans[port]
                row = self.rows[side, port]
                value = caravan.total()
                color = MINT if leader == side else '#ff9782' if value > 26 else 'white'
                arrow = {0: '·', 1: '↑', -1: '↓'}[caravan.direction]
                row['summary'].configure(text=f'{game.players[side].name}: {value}  {arrow} {caravan.suit}', fg=color)
                note = f'не хватает {21-value}' if value < 21 else f'перебор на {value-26}' if value > 26 else 'в пределах цели'
                row['note'].configure(text=note, fg=color)
                row['value'], row['color'] = value, color
                self.paint_meter((side, port))
                for index, load in enumerate(caravan.loads):
                    if index == len(row['cards']):
                        widget = button(row['strip'], '', lambda: None)
                        widget.configure(disabledforeground='#e8e1d1')
                        row['cards'].append(widget)
                    widget = row['cards'][index]
                    widget.configure(text=str(load), state='disabled', bg='#263d43')
                    widget.pack(fill='x', pady=2, before=row['plus'])
                    table.target_widgets[side, port, index] = widget
                for widget in row['cards'][len(caravan.loads):]:
                    widget.configure(state='disabled')
                    widget.pack_forget()
                row['plus'].configure(state='disabled')
                table.target_widgets[side, port, len(caravan.loads)] = row['plus']
        table.hand_widgets = {}
        for index, card in enumerate(game.players[0].hand):
            if index == len(self.hand):
                widget = button(self.rack, '', lambda i=index: table.choose(i))
                widget.configure(font=('Segoe UI', 22, 'bold'), width=3, height=2,
                                 bg='#f5eedc', pady=12)
                self.hand.append(widget)
            widget = self.hand[index]
            widget.configure(text=str(card), state='normal' if active else 'disabled',
                             fg='#a53630' if card.suit in '♥♦' else BG,
                             disabledforeground='#a53630' if card.suit in '♥♦' else BG,
                             bg='#f5eedc')
            widget.pack(side='left', padx=4)
            table.hand_widgets[index] = widget
        for widget in self.hand[len(game.players[0].hand):]:
            widget.configure(state='disabled')
            widget.pack_forget()
        table.deck_widget.configure(text=f'КОЛОДА: {len(game.players[0].deck)} карт — взять взамен выбранной')
        self.pass_button.configure(state='normal' if Action('pass') in actions else 'disabled')
        self.footer.configure(text=f'J УДАЛИТЬ    Q РАЗВЕРНУТЬ    K УДВОИТЬ    |    В КОЛОДЕ: {len(game.players[0].deck)}')
        self.journal.configure(text='\n\n'.join(game.log[-4:]))
        table.refresh_selection()
        if not active:
            table.hint_widget.configure(text='Партия завершена. Начните новую партию.' if game.finished else 'Соперник выбирает ход…')
