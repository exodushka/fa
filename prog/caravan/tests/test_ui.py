"""Интеграционные проверки tkinter; пропускаются, если Tk недоступен."""
import random
import unittest
from unittest.mock import patch

from test_game import normal_game, card, set_total
import caravan as ui
from game import Action, Game
from models import Load


class InterfaceTests(unittest.TestCase):
    def setUp(self):
        try:
            import tkinter as tk
            self.root = tk.Tk()
        except (ImportError, RuntimeError) as error:
            self.skipTest(str(error))
        except Exception as error:
            if type(error).__name__ == 'TclError':
                self.skipTest(str(error))
            raise
        self.root.withdraw()
        self.table = ui.Table(self.root)
        self.table.reset()
        self.root.update()

    def tearDown(self):
        if hasattr(self, 'root'):
            for job in self.root.tk.call('after', 'info'):
                self.root.after_cancel(job)
            self.root.destroy()

    def widgets(self):
        def walk(widget):
            yield widget
            for child in widget.winfo_children():
                yield from walk(child)
        return list(walk(self.table.view))

    def button(self, title):
        return next(w for w in self.widgets()
                    if w.winfo_class() == 'Button' and w.cget('text') == title
                    and str(w.cget('state')) == 'normal')

    def test_initial_screen_is_only_builder(self):
        self.table.view.destroy()
        self.table.table_view = None
        table = ui.Table(self.root)
        self.assertIsNone(table.game)
        self.assertIsNone(table.table_view)
        self.assertEqual(table.editor.window.winfo_class(), 'Frame')
        self.assertFalse(any(w.winfo_class() == 'Toplevel' for w in self.root.winfo_children()))
        table.editor.start_button.invoke()
        self.assertIsNone(table.editor)
        self.assertIsNotNone(table.game)

    def test_journal_is_fixed_outside_scroll(self):
        view = self.table.table_view
        self.assertIs(view.journal.master, view.journal_panel)
        self.assertIs(view.journal_panel.master, view.frame)
        self.assertEqual(view.journal_panel.pack_info()['side'], 'left')
        self.table.game.log = ['Первый ход', 'Второй ход']
        self.table.draw()
        self.assertEqual(view.journal.cget('text'), 'Первый ход\n\nВторой ход')
        position = view.journal_panel.winfo_y()
        view.canvas.yview_moveto(1)
        self.root.update()
        self.assertEqual(view.journal_panel.winfo_y(), position)

    def test_moves_preserve_screen(self):
        self.table.game = normal_game()
        self.table.draw()
        view = self.table.view
        canvas = self.table.table_view.canvas
        hand = self.table.hand_widgets[0]
        target = self.table.target_widgets[0, 0, 0]
        self.table.submit(Action('replace', 0))
        self.root.after_cancel(self.table.bot_job)
        self.table.bot_step()
        self.assertIs(self.table.view, view)
        self.assertIs(self.table.table_view.canvas, canvas)
        self.assertIs(self.table.hand_widgets[0], hand)
        self.assertIs(self.table.target_widgets[0, 0, 0], target)

    def test_choose_and_play_start(self):
        self.table.game = Game(random.Random(12))
        self.table.draw()
        action = next(a for a in self.table.game.legal_actions() if a.kind == 'play')
        self.table.choose(action.index)
        self.button('+').invoke()
        self.assertEqual(self.table.game.players[0].started, 1)
        self.assertIsNotNone(self.table.bot_job)
        self.table.reset()
        self.assertIsNone(self.table.bot_job)
        self.assertTrue(self.table.game.setup)

    def test_selection_preserves_widgets_and_scroll(self):
        self.table.game = normal_game()
        self.table.game.players[0].caravans[0].loads = [Load(card(5)) for _ in range(30)]
        self.table.draw()
        self.root.update()
        canvas = next(w for w in self.widgets() if w.winfo_class() == 'Canvas')
        canvas.yview_moveto(0.4)
        self.root.update()
        position = canvas.yview()
        view = self.table.view
        widgets = self.widgets()
        with patch.object(self.table, 'draw') as redraw:
            self.table.choose(3)
            self.root.update()
            redraw.assert_not_called()
            self.assertEqual(self.table.hand_widgets[3].cget('bg'), '#ffd58a')
            self.assertEqual(str(self.table.target_widgets[(1, 0, 0)].cget('state')), 'normal')
            self.table.choose(3)
            self.root.update()
            self.assertEqual(str(self.table.target_widgets[(1, 0, 0)].cget('state')), 'disabled')
        self.assertIs(self.table.view, view)
        self.assertEqual(self.widgets(), widgets)
        self.assertEqual(canvas.yview(), position)

    def test_exchange_and_dismantle_buttons(self):
        self.table.game = normal_game()
        self.table.draw()
        old = self.table.game.players[0].hand[0]
        self.table.choose(0)
        self.button('Заменить выбранную карту').invoke()
        self.assertIn(old, self.table.game.discard)
        self.table.reset()
        self.table.game = normal_game()
        self.table.draw()
        self.button('Снести свой караван').invoke()
        self.assertEqual(self.table.game.players[0].caravans[0].total(), 0)

    def test_result_dialog_and_blocked_actions(self):
        game = normal_game()
        for port in (0, 1):
            set_total(game.players[0].caravans[port], 21)
        game.players[0].caravans[2].loads = [Load(card(5)), Load(card(9))]
        game.players[0].hand[0] = card(10)
        self.table.game = game
        with patch.object(ui.messagebox, 'showinfo') as dialog:
            self.table.submit(Action('play', 0, 0, 2, 2))
            dialog.assert_called_once_with('Партия завершена', 'Победа!')
        self.assertEqual([w.cget('text') for w in self.widgets()
                          if w.winfo_class() == 'Button' and str(w.cget('state')) == 'normal'],
                         ['Новая партия', 'Правила'])
        before = game.turn
        self.table.submit(Action('replace', 0))
        self.assertEqual(game.turn, before)

    def test_bot_defeat_dialog(self):
        game = normal_game()
        game.current = 1
        for port in (0, 1):
            set_total(game.players[1].caravans[port], 21)
        game.players[1].caravans[2].loads = [Load(card(5)), Load(card(9))]
        game.players[1].hand[0] = card(10)
        self.table.game = game
        with patch.object(ui.messagebox, 'showinfo') as dialog:
            self.table.bot_step()
            dialog.assert_called_once_with('Партия завершена', 'Поражение')
        self.assertTrue(game.finished)
        self.assertIsNone(self.table.bot_job)

    def test_draw_dialog(self):
        game = normal_game()
        for player in game.players:
            player.hand.clear()
            player.deck.cards.clear()
            for caravan in player.caravans:
                caravan.dismantle()
        self.table.game = game
        with patch.object(ui.messagebox, 'showinfo') as dialog:
            self.table.submit(Action('pass'))
            self.root.after_cancel(self.table.bot_job)
            self.table.bot_step()
            dialog.assert_called_once_with('Партия завершена', 'Ничья')
        self.assertTrue(game.draw)

    def test_long_rows_and_bot_render(self):
        self.table.game = normal_game()
        for player in self.table.game.players:
            player.caravans[0].loads = [Load(card(n % 10 + 1)) for n in range(30)]
        self.table.draw()
        self.root.update()
        canvases = [w for w in self.widgets() if w.winfo_class() == 'Canvas']
        region = [float(n) for n in canvases[0].cget('scrollregion').split()]
        self.assertGreater(region[3], 780)
        self.table.game.current = 1
        self.table.draw()
        self.table.bot_step()
        self.root.update()
        self.assertTrue(self.table.game.current == 0 or self.table.game.finished)


if __name__ == '__main__':
    unittest.main()
