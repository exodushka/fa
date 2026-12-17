"""Окно подготовки колоды перед партией."""
import random
import tkinter as tk
from tkinter import messagebox

try:
    from .deck_builder import validate_deck
except ImportError:
    from deck_builder import validate_deck


class DeckEditor:
    def __init__(self, root, available, selected, on_start):
        self.available = available
        self.selected = set(selected) & set(available)
        self.on_start = on_start
        self.window = tk.Frame(root, bg='#101b21')
        self.window.pack(fill='both', expand=True)
        self.buttons = {}
        tk.Label(self.window, text='СОБЕРИТЕ СВОЮ КОЛОДУ', bg='#101b21', fg='#ffd58a',
                 font=('Segoe UI', 20, 'bold')).pack(padx=20, pady=(20, 8))
        tk.Label(self.window, text='От 30 до 52 карт из доступного набора. Нажмите карту, чтобы добавить или убрать её.',
                 bg='#101b21', fg='white').pack(padx=20)
        grid = tk.Frame(self.window, bg='#101b21')
        grid.pack(padx=20, pady=14)
        for suit_index, suit in enumerate('♠♥♦♣'):
            for rank_index, rank in enumerate((*range(1, 11), 'J', 'Q', 'K')):
                card = next((c for c in available if c.rank == rank and c.suit == suit), None)
                if card is None:
                    tk.Label(grid, text='—', width=4, bg='#101b21', fg='#60747b').grid(
                        row=suit_index, column=rank_index, padx=2, pady=3)
                    continue
                button = tk.Button(grid, text=str(card), width=4, pady=12, relief='flat',
                                   fg='#a53630' if suit in '♥♦' else '#101b21',
                                   command=lambda c=card: self.toggle(c))
                button.grid(row=suit_index, column=rank_index, padx=2, pady=3)
                self.buttons[card] = button
        self.status = tk.Label(self.window, bg='#101b21', fg='#8ce0c6')
        self.status.pack(pady=6)
        controls = tk.Frame(self.window, bg='#101b21')
        controls.pack(pady=(6, 20))
        for title, command in (('Все доступные', self.select_all), ('Очистить', self.clear),
                               ('Случайные 30', self.randomize)):
            tk.Button(controls, text=title, command=command).pack(side='left', padx=4)
        self.start_button = tk.Button(controls, text='Начать партию', bg='#ffd58a', command=self.start)
        self.start_button.pack(side='left', padx=10)
        self.refresh()

    def toggle(self, card):
        if card in self.selected:
            self.selected.remove(card)
        else:
            self.selected.add(card)
        self.refresh()

    def select_all(self):
        self.selected = set(self.available)
        self.refresh()

    def clear(self):
        self.selected.clear()
        self.refresh()

    def randomize(self):
        self.selected = set(random.sample(self.available, 30))
        self.refresh()

    def refresh(self):
        for card, button in self.buttons.items():
            button.configure(bg='#ffd58a' if card in self.selected else '#f5eedc')
        try:
            validate_deck(self.selected, self.available)
            message = f'Выбрано {len(self.selected)} карт. Колода готова.'
            state = 'normal'
        except ValueError as error:
            message, state = f'Выбрано {len(self.selected)}: {error}', 'disabled'
        self.status.configure(text=message)
        self.start_button.configure(state=state)

    def start(self):
        cards = [card for card in self.available if card in self.selected]
        try:
            validate_deck(cards, self.available)
            self.on_start(cards)
        except ValueError as error:
            messagebox.showerror('Колода', str(error), parent=self.window)
            return
        if self.window.winfo_exists():
            self.window.destroy()
