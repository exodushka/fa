"""Караван — карточная игра для Python 3.9+."""
import sys
import os

try:
    from .game import Game, Action
    from .bot import choose_action
    from .deck_builder import load_available, validate_deck
except ImportError:
    from game import Game, Action
    from bot import choose_action
    from deck_builder import load_available, validate_deck

PORTS = [(f'Караван {i}', 21, 26) for i in range(1, 4)]






RULES = '''Цель каждого каравана — 21–26. Когда во всех трёх парах
есть лидер, побеждает игрок, выигравший минимум две пары.
Большая сумма в диапазоне побеждает меньшую; равенство
или две суммы вне диапазона не определяют лидера.

Начало: 8 карт. Выложите по одной числовой карте в каждый
свой караван без добора; затем в руке максимум 5 карт.
При подготовке замена запрещена. Раздача с менее чем тремя
числовыми картами повторяется до начала партии.
В основной игре карту можно заменить, если колода не пуста.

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
преподавателем. Джокеров нет.

Перед партией выберите от 30 до 52 доступных карт.
Список доступных карт задаётся в deck_config.json.
Во время партии состав колоды менять нельзя.
После розыгрыша добор автоматический. Чтобы взять другую карту
вместо выбранной, нажмите кнопку колоды: замена занимает ход.'''


class Table:
    """Представление; все решения о допустимости принимает Game."""

    def __init__(self, root):
        global tk, messagebox
        import tkinter as tk
        from tkinter import messagebox
        self.root = root
        self.bot_job = None
        self.deck_selection = None
        self.editor = None
        self.table_view = None
        self.game = None
        self.selected = None
        root.title('Караван')
        root.geometry('1360x840')
        root.minsize(1120, 680)
        root.configure(bg='#101b21')
        self.open_builder()

    def reset(self):
        if self.bot_job is not None:
            self.root.after_cancel(self.bot_job)
            self.bot_job = None
        self.game = Game(player_cards=self.deck_selection)
        self.selected = None
        if self.editor is not None and self.editor.window.winfo_exists():
            self.editor.window.destroy()
        self.editor = None
        self.draw()

    def open_builder(self):
        if self.editor is not None and self.editor.window.winfo_exists():
            self.editor.window.lift()
            return
        try:
            available = load_available()
        except ValueError as error:
            messagebox.showerror('Конфигурация колоды', str(error))
            return
        try:
            from .deck_editor import DeckEditor
        except ImportError:
            from deck_editor import DeckEditor
        if self.bot_job is not None:
            self.root.after_cancel(self.bot_job)
            self.bot_job = None

        def start(cards):
            validate_deck(cards, available)
            self.deck_selection = cards
            self.reset()

        if self.table_view is not None:
            self.table_view.frame.pack_forget()
        self.editor = DeckEditor(self.root, available,
                                 self.deck_selection if self.deck_selection is not None else available,
                                 start)
        self.view = self.editor.window
        if self.game is not None:
            def cancel():
                self.editor.window.destroy()
                self.editor = None
                self.draw()
                self.schedule_bot()
            tk.Button(self.editor.window, text='Вернуться к партии', command=cancel).pack(pady=8)

    def result(self):
        return 'Ничья' if self.game.draw else 'Победа!' if self.game.winner == 0 else 'Поражение'

    def bot_step(self):
        self.bot_job = None
        if self.game is not None and self.editor is None and not self.game.finished and self.game.current == 1:
            self.game.apply(choose_action(self.game))
            self.draw()
            if self.game.finished:
                messagebox.showinfo('Партия завершена', self.result())
            self.schedule_bot()

    def schedule_bot(self):
        if (self.game is not None and self.editor is None and not self.game.finished
                and self.game.current == 1 and self.bot_job is None):
            self.bot_job = self.root.after(350, self.bot_step)

    def choose(self, index):
        if self.game is None or self.editor is not None or self.game.finished or self.game.current != 0:
            return
        self.selected = None if index == self.selected else index
        self.refresh_selection()

    def refresh_selection(self):
        """Обновить выделение на существующих виджетах без перестройки поля."""
        active = not self.game.finished and self.game.current == 0
        actions = self.game.legal_actions() if active else []
        targets = {(a.owner, a.port, a.target): a for a in actions
                   if a.kind == 'play' and a.index == self.selected}
        for index, widget in self.hand_widgets.items():
            widget.configure(bg='#ffd58a' if index == self.selected else '#f5eedc',
                             relief='solid' if index == self.selected else 'flat')
        for target, widget in self.target_widgets.items():
            action = targets.get(target)
            widget.configure(
                state='normal' if action is not None else 'disabled',
                bg='#ffd58a' if action is not None else '#263d43',
                                activebackground='#ffe5b4',
                                fg='#10232b' if action is not None else '#e8e1d1',
                command=(lambda a=action: self.submit(a)) if action is not None else (lambda: None))
        hint = 'Выберите карту из руки'
        if self.selected is not None:
            hint = ('Нажмите «+» или выделенную карту' if targets else
                    'При подготовке выберите числовую карту.' if self.game.setup else
                    'Нет целей. Выберите другую карту или замените эту.')
        self.hint_widget.configure(text=hint)
        replace = Action('replace', self.selected if self.selected is not None else -1)
        self.replace_widget.configure(
            state='normal' if replace in actions else 'disabled',
            command=lambda: self.submit(replace))
        self.deck_widget.configure(state='normal' if replace in actions else 'disabled',
                                   command=lambda: self.submit(replace))


    def submit(self, action):
        if self.game is None or self.editor is not None or self.game.finished or self.game.current != 0:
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

    def show_rules(self):
        messagebox.showinfo('Правила', RULES)

    def draw(self):
        if self.game is None:
            return
        if self.table_view is None:
            try:
                from .table_view import TableView
            except ImportError:
                from table_view import TableView
            self.table_view = TableView(self)
        elif not self.table_view.frame.winfo_manager():
            self.table_view.frame.pack(fill='both', expand=True)
        self.view = self.table_view.frame
        self.table_view.update()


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
    table = Table(root)
    
    root.mainloop()
