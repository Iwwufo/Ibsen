import sys

from align_play import align_play
from cards_play import save_cards
from parse_play import parse_play
from plays import PLAYS
from verify_play import verify_play


def build(code):
    parse_play(code)
    aligned, report = align_play(code)
    for act, r in report.items():
        print(f"  {code} act {act}: {r['pairs']} pairs, kinds {r['kinds']}, problems {r['problems']}")
    pairs, bad, flags = verify_play(code)
    print(f"  {code}: {len(pairs)} pairs, speaker mismatches {len(bad)}, anchor flags {len(flags)}")
    cards = save_cards(code)
    print(f"  {code}: {len(cards)} character cards")


if __name__ == "__main__":
    for code in sys.argv[1:] or PLAYS:
        build(code)
