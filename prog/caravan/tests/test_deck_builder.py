"""Конфигурация, пользовательская колода и редактор."""
import json
import random
import tempfile
import unittest
from pathlib import Path

from test_game import card
from deck_builder import load_available, parse_card, validate_deck
from game import Game
import test_ui


class DeckBuilderTests(unittest.TestCase):
    def test_config(self):
        available = load_available()
        self.assertEqual(len(available), 52)
        self.assertEqual(parse_card('AS'), card(1))
        self.assertEqual(parse_card('10H'), card(10, '♥'))
        for code in ('1S', '11S', 'AX', None):
            with self.assertRaises(ValueError):
                parse_card(code)

    def test_invalid_config(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'cards.json'
            for data in ({}, {'available_cards': ['AS']},
                         {'available_cards': ['AS'] * 30}, {'available_cards': ['XX']}):
                path.write_text(json.dumps(data), encoding='utf-8')
                with self.assertRaises(ValueError):
                    load_available(path)

    def test_validation(self):
        available = load_available()
        self.assertEqual(len(validate_deck(available[:30], available)), 30)
        for selection in (available[:29], available + [available[0]]):
            with self.assertRaises(ValueError):
                validate_deck(selection)
        with self.assertRaises(ValueError):
            validate_deck(available, available[:30])

    def test_custom_game(self):
        selected = load_available()[:30]
        game = Game(random.Random(1), player_cards=selected)
        player = game.players[0]
        self.assertEqual(len(player.deck), 22)
        self.assertEqual(set(player.hand + player.deck.cards), set(selected))
        self.assertEqual(len(game.players[1].deck), 44)
        with self.assertRaises(ValueError):
            Game(player_cards=selected[:20])


class EditorTests(unittest.TestCase):
    setUp = test_ui.InterfaceTests.setUp
    tearDown = test_ui.InterfaceTests.tearDown
    def test_editor_starts_selected_deck(self):
        self.table.open_builder()
        editor = self.table.editor
        editor.clear()
        self.assertEqual(str(editor.start_button.cget('state')), 'disabled')
        editor.randomize()
        self.assertEqual(len(editor.selected), 30)
        editor.start_button.invoke()
        self.assertFalse(editor.window.winfo_exists())
        self.assertEqual(len(self.table.deck_selection), 30)
        self.assertEqual(len(self.table.game.players[0].deck), 22)
        self.table.open_builder()
        self.assertEqual(len(self.table.editor.selected), 30)

    def test_deck_button_replaces(self):
        for player in self.table.game.players:
            player.started = 3
            player.hand = player.hand[:5]
        self.table.draw()
        self.table.choose(0)
        before = len(self.table.game.players[0].deck)
        self.table.deck_widget.invoke()
        self.assertEqual(len(self.table.game.players[0].deck), before - 1)
        self.assertEqual(len(self.table.game.players[0].hand), 5)
