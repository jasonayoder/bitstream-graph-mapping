"""Every slide of the deck (presentations/deck/project/slides/) is well formed: exactly one <section> whose id is the
file name, every tag closed in order, and every slide listed in deck.json. Why: browsers forgive a stray closing tag,
but the deck's viewer does not — slide hw-equals-model broke in the published deck on 2026-12-15 because of one extra
</div> that the local preview rendered without complaint."""

from __future__ import annotations

import json
import os
from html.parser import HTMLParser

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SLIDES = os.path.join(ROOT, "presentations", "deck", "project", "slides")
VOID = {"img", "br", "hr", "meta", "input", "link", "source", "wbr", "area", "col", "embed", "param", "track"}


def _problems(text: str) -> list[str]:
    """Unbalanced or misordered tags in one slide file."""
    stack: list[str] = []
    errs: list[str] = []

    class P(HTMLParser):
        def handle_starttag(self, tag, attrs):
            if tag not in VOID:
                stack.append(tag)

        def handle_endtag(self, tag):
            if tag in VOID:
                return
            if stack and stack[-1] == tag:
                stack.pop()
            else:
                errs.append(f"unexpected </{tag}> (open: {stack[-3:]})")

    P().feed(text)
    return errs + [f"unclosed <{t}>" for t in stack]


@pytest.mark.parametrize("name", sorted(os.listdir(SLIDES)))
def test_slide_is_well_formed(name):
    """One <section id=name>, all tags balanced."""
    text = open(os.path.join(SLIDES, name)).read()
    assert text.count("<section") == 1 and f'id="{name[:-5]}"' in text
    assert _problems(text) == []


def test_every_slide_is_in_the_order():
    """deck.json lists every slide file exactly once, and nothing else."""
    order = json.load(open(os.path.join(ROOT, "presentations", "deck", "project", "deck.json")))["order"]
    assert sorted(order) == sorted(n[:-5] for n in os.listdir(SLIDES))
