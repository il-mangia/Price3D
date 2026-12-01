#!/usr/bin/env python3
"""Test della funzione pura `calcola_preventivo` (casi A–F della specifica)."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from calcolo_preventivo import calcola_preventivo  # noqa: E402

TOL = 0.01

# Profilo di prova comune a tutti i casi (§3.4)
PROFILO = {
    "nome": "Test",
    "costo_corrente": 0.35,          # €/kWh
    "consumo_w": 130.0,              # W
    "costo_materiale": 20.0,         # €/kg
    "prezzo_stampante": 439.0,       # €
    "vita_utile_ore": 3000.0,        # h
    "manutenzione_oraria": 0.10,     # €/h
    "percentuale_scarti": 10.0,      # %
    "costo_manodopera": 10.0,        # €/h
    "ricarico_percentuale": 20.0,    # %
    "costo_progettazione": 5.0,      # €/h
    "consumo_pc_w": 150.0,           # W
}


def vicino(actual, expected):
    return abs(actual - expected) <= TOL


# ----------------------------------------------------------------------
# A – singola
# 18 h, 825 g, extra 16,40 €, 4 h lavoro, senza progettazione.
def test_a_singola():
    dati = {
        "grammi": 825,
        "ore": 18,
        "minuti": 0,
        "usa_progettazione": False,
        "ore_lavoro": 4,
        "extra": 16.40,
    }
    res = calcola_preventivo(PROFILO, dati)
    assert vicino(res["materiale"], 16.50)
    assert vicino(res["energia"], 0.82)
    assert vicino(res["ammortamento"], 2.63)
    assert vicino(res["manutenzione"], 1.80)
    assert vicino(res["scarti"], 2.18)
    assert vicino(res["costo_stampa"], 23.93)
    assert vicino(res["lavoro"], 40.00)
    assert vicino(res["totale_costi"], 80.33)
    assert vicino(res["ricarico"], 16.07)
    assert vicino(res["prezzo"], 96.39)


# ----------------------------------------------------------------------
# B – multi
# 5 h e 200 g per stampa, N = 2 stampe, M = 90 oggetti.
def test_b_multi():
    dati = {
        "grammi": 200,
        "ore": 5,
        "minuti": 0,
        "n_stampe": 2,
        "n_oggetti": 90,
        "usa_progettazione": False,
        "ore_lavoro": 0,
        "extra": 0,
    }
    res = calcola_preventivo(PROFILO, dati)
    assert vicino(res["costo_stampa"], 6.01)
    assert vicino(res["stampe_totale"], 12.01)
    assert vicino(res["totale_costi"], 12.01)
    assert vicino(res["ricarico"], 2.40)
    assert vicino(res["prezzo"], 14.41)
    assert vicino(res["per_pezzo"], 0.16)


# ----------------------------------------------------------------------
# C – multi con una tantum
# 2 h e 50 g per stampa, N = 2, M = 3, progettazione 1 h attiva, extra 5,00 €.
def test_c_multi_una_tantum():
    dati = {
        "grammi": 50,
        "ore": 2,
        "minuti": 0,
        "n_stampe": 2,
        "n_oggetti": 3,
        "usa_progettazione": True,
        "ore_progettazione": 1,
        "ore_lavoro": 0,
        "extra": 5.00,
    }
    res = calcola_preventivo(PROFILO, dati)
    assert vicino(res["stampe_totale"], 3.48)
    assert vicino(res["progettazione"], 5.05)
    assert vicino(res["totale_costi"], 13.54)
    assert vicino(res["ricarico"], 2.71)
    assert vicino(res["prezzo"], 16.24)
    assert vicino(res["per_pezzo"], 5.41)
    # NON deve essere moltiplicato per M
    assert not vicino(res["per_pezzo"], 48.73)


# ----------------------------------------------------------------------
# D – arrotondamento (come A, con arrotondamento attivo)
def test_d_arrotondamento():
    dati = {
        "grammi": 825,
        "ore": 18,
        "minuti": 0,
        "usa_progettazione": False,
        "ore_lavoro": 4,
        "extra": 16.40,
        "arrotonda": True,
    }
    res = calcola_preventivo(PROFILO, dati)
    assert vicino(res["prezzo_finale"], 97.00)
    assert vicino(res["arrotondamento"], 0.61)
    # nessuna voce di costo modificata dall'arrotondamento
    assert vicino(res["materiale"], 16.50)
    assert vicino(res["costo_stampa"], 23.93)
    assert vicino(res["totale_costi"], 80.33)
    assert vicino(res["ricarico"], 16.07)


# ----------------------------------------------------------------------
# E – valori zero: vita utile 0, ricarico 0, scarti 0
def test_e_valori_zero():
    profilo = dict(PROFILO)
    profilo["vita_utile_ore"] = 0
    profilo["ricarico_percentuale"] = 0
    profilo["percentuale_scarti"] = 0

    dati = {
        "grammi": 100,
        "ore": 2,
        "minuti": 0,
        "usa_progettazione": False,
        "ore_lavoro": 0,
        "extra": 0,
    }
    res = calcola_preventivo(profilo, dati)
    # nessuna divisione per zero
    assert res["ammortamento"] == 0.0
    assert res["ricarico"] == 0.0
    assert res["scarti"] == 0.0
    # prezzo = somma delle voci
    somma = (res["materiale"] + res["energia"] + res["ammortamento"]
             + res["manutenzione"] + res["scarti"])
    assert vicino(res["prezzo"], somma)
    assert vicino(res["totale_costi"], somma)


# ----------------------------------------------------------------------
# F – profili vecchi: JSON con solo le 5 chiavi storiche.
def test_f_profili_vecchi(tmp_path, monkeypatch):
    """load_profiles/save_profile completano le chiavi nuove senza toccare
    consumo_w. Richiede main.py importabile (PyQt6 presente)."""
    main = pytest.importorskip("main")

    prof_dir = tmp_path / "profiles"
    prof_dir.mkdir()
    monkeypatch.setattr(main, "PROFILES_DIR", prof_dir)

    vecchio = {
        "nome": "Vecchio",
        "costo_corrente": 0.25,
        "consumo_w": 1300.0,
        "costo_materiale": 13.0,
        "costo_progettazione": 5.0,
        "consumo_pc_w": 150.0,
    }
    (prof_dir / "vecchio.json").write_text(
        json.dumps(vecchio), encoding="utf-8")

    profili = main.load_profiles()
    assert "Vecchio" in profili
    p = profili["Vecchio"]
    # default dei nuovi campi presenti
    assert p["prezzo_stampante"] == 0
    assert p["vita_utile_ore"] == 3000
    assert p["manutenzione_oraria"] == pytest.approx(0.10)
    assert p["percentuale_scarti"] == 10
    assert p["costo_manodopera"] == 0
    assert p["ricarico_percentuale"] == 0
    # consumo_w invariato
    assert p["consumo_w"] == 1300.0

    # al salvataggio contiene tutte le chiavi
    main.save_profile(p)
    salvato = json.loads((prof_dir / "vecchio.json").read_text(encoding="utf-8"))
    for chiave in ("prezzo_stampante", "vita_utile_ore", "manutenzione_oraria",
                   "percentuale_scarti", "costo_manodopera", "ricarico_percentuale"):
        assert chiave in salvato
    assert salvato["consumo_w"] == 1300.0