"""
Запуск тестов симулятора лифтов.

  python run_tests.py --cmd "python elevator.py" --tests public_tests
  python run_tests.py --cmd "java -jar elevator.jar" --tests public_tests --verbose

Тест — это папка с файлами:
  config.json, passengers.csv  — входные данные;
  expected_log.txt             — ожидаемый журнал (обязательно);
  expected_stats.txt           — ожидаемая статистика (необязательно);
  description.txt              — что проверяет тест (необязательно).
Для каждого теста запускается команда
  <cmd> <папка>/config.json <папка>/passengers.csv <журнал> <статистика>
Журнал должен совпасть построчно; статистика, если она задана, — с точностью до 0.01.
"""
import argparse
import os
import shlex
import subprocess
import sys
import tempfile


def read_lines(path):
    with open(path, encoding="utf-8") as f:
        lines = [ln.rstrip() for ln in f.read().splitlines()]
    while lines and not lines[-1]:
        lines.pop()
    return lines


def parse_stats(lines):
    res = {}
    for ln in lines:
        parts = ln.split()
        if len(parts) == 2:
            res[parts[0]] = parts[1]
    return res


def compare_stats(exp, got):
    errs = []
    for k, v in exp.items():
        if k not in got:
            errs.append(f"нет строки «{k}»")
            continue
        try:
            if abs(float(v) - float(got[k])) > 0.0100001:
                errs.append(f"{k}: ожидалось {v}, получено {got[k]}")
        except ValueError:
            errs.append(f"{k}: не число «{got[k]}»")
    return errs


def run_one(cmd, d, timeout, verbose, debug=False):
    with tempfile.TemporaryDirectory() as tmp:
        log, st = os.path.join(tmp, "log.txt"), os.path.join(tmp, "stats.txt")
        args = shlex.split(cmd) + [os.path.join(d, "config.json"), os.path.join(d, "passengers.csv"), log, st]
        if debug:
            args.append("--debug")
            print(f"\n=== Лог: {os.path.basename(d)} ===", file=sys.stderr, flush=True)
        try:
            r = subprocess.run(
                args, stdout=subprocess.PIPE,
                stderr=None if debug else subprocess.PIPE,
                text=True, timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return False, f"превышено время ({timeout} с) — возможно, бесконечный цикл"
        except FileNotFoundError as e:
            return False, f"не удалось запустить команду: {e}"
        if r.returncode != 0:
            tail = (r.stderr or r.stdout or "Подробности ошибки выведены выше в stderr.").strip().splitlines()[-5:]
            return False, "программа завершилась с ошибкой:\n      " + "\n      ".join(tail)
        if not os.path.exists(log):
            return False, "файл журнала не создан"
        exp, got = read_lines(os.path.join(d, "expected_log.txt")), read_lines(log)
        for i in range(max(len(exp), len(got))):
            e = exp[i] if i < len(exp) else "<конец журнала>"
            g = got[i] if i < len(got) else "<конец журнала>"
            if e != g:
                msg = [f"журнал расходится в строке {i + 1}:"]
                lo = max(0, i - (5 if verbose else 2))
                for j in range(lo, i):
                    msg.append(f"        {exp[j]}")
                msg.append(f"      ожидалось: {e}")
                msg.append(f"      получено:  {g}")
                return False, "\n      ".join(msg)
        exp_st = os.path.join(d, "expected_stats.txt")
        if not os.path.exists(exp_st):
            return True, ""
        if not os.path.exists(st):
            return False, "журнал совпал, но файл статистики не создан"
        errs = compare_stats(parse_stats(read_lines(exp_st)), parse_stats(read_lines(st)))
        if errs:
            return False, "журнал совпал, статистика — нет: " + "; ".join(errs)
        return True, ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cmd", required=True, help='команда запуска, например "python elevator.py"')
    ap.add_argument("--tests", default="public_tests")
    ap.add_argument("--timeout", type=int, default=30)
    ap.add_argument("--only", default=None, help="запустить только тесты, в имени которых есть эта строка")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--debug", action="store_true",
                    help="передать программе --debug и показывать объяснения из stderr")
    a = ap.parse_args()
    names = sorted(n for n in os.listdir(a.tests) if os.path.isdir(os.path.join(a.tests, n)))
    if a.only:
        names = [n for n in names if a.only in n]
    passed = 0
    for n in names:
        ok, msg = run_one(a.cmd, os.path.join(a.tests, n), a.timeout, a.verbose, a.debug)
        passed += ok
        desc = ""
        dp = os.path.join(a.tests, n, "description.txt")
        if os.path.exists(dp):
            with open(dp, encoding="utf-8") as f:
                desc = f.read().strip()
        print(f"[{'OK ' if ok else 'FAIL'}] {n}" + (f" — {desc}" if desc else "")
              + ("" if ok else "\n      " + msg), flush=True)
    print(f"\nПройдено {passed} из {len(names)}")
    sys.exit(0 if passed == len(names) else 1)


if __name__ == "__main__":
    main()
