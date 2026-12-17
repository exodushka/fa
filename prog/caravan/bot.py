"""Простой соперник: оценивает только допустимые действия."""
import copy
import random


def _worth(value):
    if value > 26:
        return -30 - (value - 26)
    return value + (35 if value >= 21 else 0)


def choose_action(game, rng=None):
    rng = rng if rng is not None else random.Random()
    side = game.current
    actions = game.legal_actions()
    if not actions:
        raise ValueError('Партия завершена')
    if game.setup:
        plays = [action for action in actions if action.kind == 'play']
        if plays:
            return max(plays, key=lambda a: game.players[side].hand[a.index].value)
        return rng.choice(actions)

    def score(action):
        trial = copy.deepcopy(game)
        trial.apply(action)
        if trial.finished and trial.winner is not None:
            return 10000 if trial.winner == side else -10000
        value = sum(_worth(c.total()) for c in trial.players[side].caravans)
        value -= sum(_worth(c.total()) for c in trial.players[1 - side].caravans)
        leaders = trial.leaders()
        value += 65 * (leaders.count(side) - leaders.count(1 - side))
        if action.kind == 'replace':
            value -= 4
        elif action.kind == 'dismantle':
            value -= 2
        return value + rng.random() * 0.1

    return max(actions, key=score)
