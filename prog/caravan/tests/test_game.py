"""Проверки правил без графического окружения."""
import copy
import random
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cards import Card, Deck
from models import Caravan, Load
from game import Action, Game
from bot import choose_action


def card(rank, suit='♠'):
    return Card(rank, suit)


def normal_game():
    game = Game(random.Random(1))
    for player in game.players:
        player.started = 3
        player.hand = [card(4), card('J'), card('Q'), card('K'), card(7)]
        for caravan in player.caravans:
            caravan.add(card(5))
    return game


def set_total(caravan, value):
    # Только фикстура состояния: не обход проверки хода в самой игре.
    caravan.loads = [Load(card(10)), Load(card(9)), Load(card(value - 19))]


class CardsTests(unittest.TestCase):
    def test_deck(self):
        deck = Deck(rng=random.Random(1))
        self.assertEqual(len(deck), 52)
        self.assertEqual(len(set(deck.cards)), 52)
        for _ in range(52):
            self.assertIsInstance(deck.draw(), Card)
        self.assertIsNone(deck.draw())
        deck.put_back([card(1)])
        self.assertEqual(deck.draw(), card(1))

    def test_card(self):
        self.assertEqual(card(1).value, 1)
        self.assertEqual(str(card(1)), 'A♠')
        for rank in ('J', 'Q', 'K'):
            self.assertEqual(card(rank).value, 0)
            self.assertFalse(card(rank).is_number)
            self.assertTrue(card(rank).effect)
        with self.assertRaises(ValueError):
            card(11)
        with self.assertRaises(ValueError):
            Card(3, 'x')


class CaravanTests(unittest.TestCase):
    def test_direction_and_suit(self):
        row = Caravan()
        row.add(card(5))
        self.assertEqual(row.direction, 0)
        row.add(card(8, '♥'))
        self.assertEqual(row.direction, 1)
        self.assertFalse(row.can_add(card(8, '♥')))
        self.assertFalse(row.can_add(card(4)))
        row.add(card(4, '♥'))
        self.assertEqual(row.direction, -1)
        self.assertTrue(row.can_add(card(2)))
        self.assertEqual(row.total(), 17)

    def test_figures_empty(self):
        row = Caravan()
        for rank in ('J', 'Q', 'K'):
            self.assertEqual(row.targets(card(rank)), [])
            with self.assertRaises(ValueError):
                row.play(card(rank), 0)

    def test_kings_and_jack(self):
        row = Caravan()
        row.add(card(5))
        for _ in range(3):
            row.play(card('K'), 0)
        self.assertEqual(row.total(), 40)
        removed = row.play(card('J'), 0)
        self.assertEqual(len(removed), 5)
        self.assertEqual(row.total(), 0)
        self.assertEqual(row.loads, [])

    def test_queens(self):
        row = Caravan()
        row.add(card(5))
        row.play(card('Q', '♥'), 0)
        self.assertEqual(row.direction, 0)
        self.assertEqual(row.suit, '♥')
        row.add(card(8))
        row.play(card('Q', '♦'), 1)
        self.assertEqual(row.direction, -1)
        self.assertEqual(row.suit, '♦')
        self.assertFalse(row.can_add(card(9)))
        self.assertTrue(row.can_add(card(9, '♦')))
        self.assertEqual(row.targets(card('Q')), [1])
        row.play(card('Q', '♣'), 1)
        self.assertEqual(row.direction, 1)
        self.assertEqual(row.suit, '♣')

    def test_jack_recalculates_direction(self):
        row = Caravan()
        for rank in (3, 6, 9):
            row.add(card(rank))
        row.play(card('Q', '♥'), 2)
        self.assertEqual(row.direction, -1)
        row.play(card('J'), 2)
        self.assertEqual(row.direction, 1)
        self.assertEqual(row.suit, '♠')
        row.play(card('J'), 0)
        self.assertEqual(row.direction, 0)
        row.play(card('J'), 0)
        self.assertEqual(row.suit, '')

    def test_dismantle(self):
        row = Caravan()
        row.add(card(5))
        row.play(card('K'), 0)
        row.play(card('Q'), 0)
        self.assertEqual(len(row.dismantle()), 3)
        self.assertEqual(row.total(), 0)
        self.assertEqual(row.direction, 0)
        self.assertEqual(row.suit, '')


class GameTests(unittest.TestCase):
    def test_initial_phase(self):
        game = Game(random.Random(2))
        self.assertEqual([len(p.hand) for p in game.players], [8, 8])
        for player in game.players:
            player.hand = [card(n) for n in range(1, 9)]
        for _ in range(6):
            actions = game.legal_actions()
            self.assertFalse(any(a.kind == 'dismantle' for a in actions))
            side = game.current
            action = next(a for a in actions if a.kind == 'play')
            self.assertEqual(action.owner, side)
            self.assertEqual(action.target, 0)
            game.apply(action)
        self.assertFalse(game.setup)
        self.assertEqual([len(p.hand) for p in game.players], [5, 5])
        self.assertEqual([len(p.deck) for p in game.players], [44, 44])
        self.assertEqual(game.current, 0)

    def test_setup_rejects_exchange_and_figures(self):
        game = Game(random.Random(3))
        game.players[0].hand[0] = card('K')
        before = game.players[0].hand[:]
        self.assertTrue(all(a.kind == 'play' for a in game.legal_actions()))
        with self.assertRaises(ValueError):
            game.apply(Action('replace', 0))
        with self.assertRaises(ValueError):
            game.apply(Action('play', 0, 0, 0, 0))
        self.assertEqual(game.players[0].hand, before)
        self.assertEqual(game.current, 0)

    def test_initial_hands_are_playable(self):
        for seed in range(200):
            game = Game(random.Random(seed))
            for player in game.players:
                self.assertGreaterEqual(sum(c.is_number for c in player.hand), 3)
                self.assertEqual(len(player.hand), 8)
                self.assertEqual(len(player.deck), 44)

    def test_unplayable_deal_is_repeated(self):
        deck = Deck(shuffle=False)
        numbers = [c for c in deck.cards if c.is_number]
        figures = [c for c in deck.cards if not c.is_number]
        deck.cards = numbers + figures
        with patch('game.Deck', return_value=deck):
            game = Game(random.Random(7))
        self.assertTrue(all(sum(c.is_number for c in p.hand) >= 3 for p in game.players))
        self.assertEqual(sum(len(p.hand) for p in game.players) + len(deck), 52)

    def test_wrong_action_atomic(self):
        game = normal_game()
        old = copy.deepcopy(game)
        with self.assertRaises(ValueError):
            game.apply(Action('play', 0, 1, 0, 1))
        self.assertEqual(game.players[0].hand, old.players[0].hand)
        self.assertEqual(game.current, old.current)
        self.assertEqual(game.turn, old.turn)
        self.assertEqual(game.discard, [])

    def test_replace(self):
        game = normal_game()
        old = game.players[0].hand[0]
        count = len(game.players[0].deck)
        game.apply(Action('replace', 0))
        self.assertEqual(len(game.players[0].hand), 5)
        self.assertEqual(len(game.players[0].deck), count - 1)
        self.assertIn(old, game.discard)
        self.assertEqual(game.current, 1)

    def test_empty_deck_play(self):
        game = normal_game()
        game.players[0].deck = Deck([])
        self.assertFalse(any(a.kind == 'replace' for a in game.legal_actions()))
        game.apply(Action('play', 0, 0, 0, 1))
        self.assertEqual(len(game.players[0].hand), 4)

    def test_dismantle_returns_figures(self):
        game = normal_game()
        caravan = game.players[0].caravans[0]
        caravan.play(card('K'), 0)
        caravan.play(card('Q'), 0)
        before = len(game.players[0].deck)
        hand = game.players[0].hand[:]
        game.apply(Action('dismantle', owner=0, port=0))
        self.assertEqual(caravan.total(), 0)
        self.assertEqual(len(game.players[0].deck), before + 3)
        self.assertEqual(game.players[0].hand, hand)
        self.assertEqual(game.current, 1)

    def test_leaders_and_end(self):
        game = normal_game()
        for port, values in enumerate(((21, 20), (26, 25), (27, 24))):
            for side, value in enumerate(values):
                set_total(game.players[side].caravans[port], value)
        self.assertEqual(game.leaders(), [0, 0, 1])
        game.check_end()
        self.assertTrue(game.finished)
        self.assertEqual(game.winner, 0)
        self.assertEqual(game.legal_actions(), [])
        with self.assertRaises(ValueError):
            game.apply(Action('replace', 0))

    def test_final_move_ends_immediately(self):
        game = normal_game()
        for port in (0, 1):
            set_total(game.players[0].caravans[port], 21)
        row = game.players[0].caravans[2]
        row.loads = [Load(card(5)), Load(card(9))]
        game.players[0].hand[0] = card(10)
        game.apply(Action('play', 0, 0, 2, 2))
        self.assertTrue(game.finished)
        self.assertEqual(game.winner, 0)
        self.assertEqual(game.current, 0)
        self.assertEqual(game.legal_actions(), [])

    def test_tie_prevents_end(self):
        game = normal_game()
        for player in game.players:
            for caravan in player.caravans:
                set_total(caravan, 21)
        game.check_end()
        self.assertEqual(game.leaders(), [None, None, None])
        self.assertFalse(game.finished)

    def test_forced_pass_draw(self):
        game = normal_game()
        for player in game.players:
            player.hand.clear()
            player.deck = Deck([])
            for caravan in player.caravans:
                caravan.dismantle()
        self.assertEqual(game.legal_actions(), [Action('pass')])
        game.apply(Action('pass'))
        game.apply(Action('pass'))
        self.assertTrue(game.finished)
        self.assertTrue(game.draw)

    def test_figures_on_opponent(self):
        game = normal_game()
        action = Action('play', 3, 1, 0, 0)
        self.assertIn(action, game.legal_actions())
        game.apply(action)
        self.assertEqual(game.players[1].caravans[0].total(), 10)


class BotTests(unittest.TestCase):
    def test_setup(self):
        game = Game(random.Random(4))
        for _ in range(100):
            if not game.setup or game.finished:
                break
            action = choose_action(game, random.Random(5))
            self.assertIn(action, game.legal_actions())
            game.apply(action)
        self.assertFalse(game.setup)

    def test_legal_and_no_mutation(self):
        game = normal_game()
        state = copy.deepcopy(game)
        action = choose_action(game, random.Random(5))
        self.assertIn(action, game.legal_actions())
        self.assertEqual(game.players[0].hand, state.players[0].hand)
        self.assertEqual(game.turn, state.turn)
        self.assertEqual(game.players[0].deck.cards, state.players[0].deck.cards)

    def test_hidden_cards_do_not_affect_choice(self):
        game = normal_game()
        other = copy.deepcopy(game)
        other.players[1].hand = [card(10)] * 5
        other.players[0].deck.cards.reverse()
        other.players[1].deck.cards.reverse()
        self.assertEqual(choose_action(game, random.Random(8)),
                         choose_action(other, random.Random(8)))

    def test_bot_prefers_immediate_win(self):
        game = normal_game()
        game.current = 1
        for port in (0, 1):
            set_total(game.players[1].caravans[port], 21)
        game.players[1].caravans[2].loads = [Load(card(5)), Load(card(9))]
        game.players[1].hand[0] = card(10)
        game.apply(choose_action(game, random.Random(9)))
        self.assertTrue(game.finished)
        self.assertEqual(game.winner, 1)

    def test_simulations_card_conservation(self):
        for seed in range(3):
            game = Game(random.Random(seed))
            rng = random.Random(seed)
            for _ in range(80):
                if game.finished:
                    break
                action = choose_action(game, rng)
                self.assertIn(action, game.legal_actions())
                game.apply(action)
                cards = game.discard[:]
                for player in game.players:
                    cards.extend(player.hand)
                    cards.extend(player.deck.cards)
                    for caravan in player.caravans:
                        for load in caravan.loads:
                            cards.extend(load.all_cards())
                self.assertEqual(len(cards), 104)
                self.assertNotIn(None, cards)
                if not game.setup:
                    self.assertTrue(all(len(p.hand) <= 5 for p in game.players))


if __name__ == '__main__':
    unittest.main()
