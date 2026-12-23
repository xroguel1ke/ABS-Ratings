"""F1175: two misspelled publishers Hardcover gave on 2026-12-23 ('The Hobbit', 'The Neutronium Alchemist')."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import abs_series as Q


def test_typos_become_the_house():
    assert Q.house980('HarperCollinss') == 'HarperCollins'
    assert Q.house980('Subterranean Pr') == 'Subterranean Press'


def test_the_houses_and_their_neighbours_stay():
    for n in ('HarperCollins', 'HarperCollins UK', 'Subterranean Press', 'Large Print Press'): assert Q.house980(n) == n
