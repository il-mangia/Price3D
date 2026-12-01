#!/usr/bin/env python3
"""Funzione pura di calcolo del preventivo Price3D.

Nessuna dipendenza da Qt: riceve due dizionari (profilo e dati del
preventivo) e restituisce un dizionario con tutte le voci di costo.
È l'unica fonte di verità per `calculate()`, lo scontrino, il PDF e il Word.
"""

from __future__ import annotations

import math

# Default dei campi del profilo (usati quando la chiave manca).
# `consumo_w` = 150 W per i profili nuovi (potenza media, non max alimentatore).
DEFAULTI = {
    "costo_corrente": 0.25,        # €/kWh
    "consumo_w": 150.0,            # W (media durante la stampa)
    "costo_materiale": 13.0,       # €/kg
    "costo_progettazione": 5.0,    # €/h
    "consumo_pc_w": 150.0,         # W
    "prezzo_stampante": 0.0,       # €
    "vita_utile_ore": 3000.0,      # h
    "manutenzione_oraria": 0.10,   # €/h
    "percentuale_scarti": 10.0,    # %
    "costo_manodopera": 0.0,       # €/h
    "ricarico_percentuale": 0.0,   # %
}


def _f(profilo: dict, chiave: str) -> float:
    """Valore float dal profilo, con default se manca o non numerico."""
    try:
        return float(profilo.get(chiave, DEFAULTI[chiave]))
    except (TypeError, ValueError):
        return float(DEFAULTI[chiave])


def calcola_preventivo(profilo: dict, dati: dict) -> dict:
    """Calcola il preventivo completo di una stampa 3D.

    Args:
        profilo: chiavi di costo del profilo stampante (vedi DEFAULTI).
            Possono mancare: subentrano i default.
        dati: dati del singolo preventivo. Chiavi:
            - grammi (float): filamento per stampa, spurghi compresi;
            - ore, minuti (float): tempo per stampa;
            - ore_progettazione (float): ore di design (una tantum);
            - n_stampe (int): N, default 1;
            - n_oggetti (int): M, default 1;
            - usa_progettazione (bool): se False la progettazione è 0;
            - ore_lavoro (float): lavoro manuale, una tantum per ordine;
            - extra (list[dict] | float): extra una tantum, con "prezzo";
              oppure la somma già calcolata;
            - ricarico_percentuale (float): override del profilo;
            - prezzo_filamento (float): override €/kg del profilo;
            - arrotonda (bool): arrotondamento all'euro.

    Returns:
        dict con tutte le voci (arrotondate a 4 decimali) e i totali.
    """
    # ---- parametri dal profilo (con default) -------------------------
    costo_corrente = _f(profilo, "costo_corrente")
    consumo_w = _f(profilo, "consumo_w")
    costo_materiale = _f(profilo, "costo_materiale")
    costo_progettazione = _f(profilo, "costo_progettazione")
    consumo_pc_w = _f(profilo, "consumo_pc_w")
    prezzo_stampante = _f(profilo, "prezzo_stampante")
    vita_utile_ore = _f(profilo, "vita_utile_ore")
    manutenzione_oraria = _f(profilo, "manutenzione_oraria")
    percentuale_scarti = _f(profilo, "percentuale_scarti")
    costo_manodopera = _f(profilo, "costo_manodopera")
    ricarico_percentuale = _f(profilo, "ricarico_percentuale")

    # ---- dati del preventivo -----------------------------------------
    grammi = float(dati.get("grammi", 0.0) or 0.0)
    ore = float(dati.get("ore", 0.0) or 0.0)
    minuti = float(dati.get("minuti", 0.0) or 0.0)
    n_stampe = int(dati.get("n_stampe", 1) or 1)
    n_oggetti = int(dati.get("n_oggetti", 1) or 1)
    if n_stampe < 1:
        n_stampe = 1
    if n_oggetti < 1:
        n_oggetti = 1

    usa_progettazione = bool(dati.get("usa_progettazione", True))
    if usa_progettazione:
        ore_progettazione = float(dati.get("ore_progettazione", 0.0) or 0.0)
    else:
        ore_progettazione = 0.0

    ore_lavoro = float(dati.get("ore_lavoro", 0.0) or 0.0)

    # override dal singolo preventivo
    if "prezzo_filamento" in dati and dati["prezzo_filamento"] is not None:
        try:
            costo_materiale = float(dati["prezzo_filamento"])
        except (TypeError, ValueError):
            pass
    if "ricarico_percentuale" in dati and dati["ricarico_percentuale"] is not None:
        try:
            ricarico_percentuale = float(dati["ricarico_percentuale"])
        except (TypeError, ValueError):
            pass

    # extra: somma una tantum per ordine
    extra = dati.get("extra", 0.0)
    if isinstance(extra, (list, tuple)):
        extra_totale = 0.0
        for item in extra:
            try:
                extra_totale += float(item.get("prezzo", 0.0) or 0.0)
            except (TypeError, ValueError, AttributeError):
                continue
    else:
        try:
            extra_totale = float(extra or 0.0)
        except (TypeError, ValueError):
            extra_totale = 0.0

    arrotonda = bool(dati.get("arrotonda", False))

    # ---- formule (§3.3) ----------------------------------------------
    h = ore + minuti / 60.0

    materiale_ps = grammi / 1000.0 * costo_materiale
    energia_ps = consumo_w / 1000.0 * h * costo_corrente
    ammortamento_ps = (h * prezzo_stampante / vita_utile_ore) if vita_utile_ore > 0 else 0.0
    manutenzione_ps = h * manutenzione_oraria

    base_ps = materiale_ps + energia_ps + ammortamento_ps + manutenzione_ps
    scarti_ps = base_ps * percentuale_scarti / 100.0
    costo_stampa = base_ps + scarti_ps

    stampe_totale = costo_stampa * n_stampe

    # progettazione: ore × €/h + consumo PC/1000 × ore × €/kWh
    # (nessuno scarto sulla progettazione)
    progettazione = (
        ore_progettazione * costo_progettazione
        + consumo_pc_w / 1000.0 * ore_progettazione * costo_corrente
    )

    lavoro = ore_lavoro * costo_manodopera

    totale_costi = stampe_totale + progettazione + lavoro + extra_totale
    ricarico = totale_costi * ricarico_percentuale / 100.0
    prezzo = totale_costi + ricarico

    if arrotonda:
        arrotondamento = math.ceil(prezzo) - prezzo
    else:
        arrotondamento = 0.0
    prezzo_finale = prezzo + arrotondamento

    per_pezzo = prezzo_finale / n_oggetti
    margine_pct = ((ricarico + arrotondamento) / prezzo_finale * 100.0) if prezzo_finale else 0.0

    def r(x: float) -> float:
        return round(x, 4)

    return {
        # ---- voci per stampa ----
        "materiale": r(materiale_ps),
        "energia": r(energia_ps),
        "ammortamento": r(ammortamento_ps),
        "manutenzione": r(manutenzione_ps),
        "base": r(base_ps),
        "scarti": r(scarti_ps),
        "costo_stampa": r(costo_stampa),
        # ---- totali ----
        "stampe_totale": r(stampe_totale),
        "progettazione": r(progettazione),
        "lavoro": r(lavoro),
        "extra": r(extra_totale),
        "totale_costi": r(totale_costi),
        "ricarico": r(ricarico),
        "prezzo": r(prezzo),
        "arrotondamento": r(arrotondamento),
        "prezzo_finale": r(prezzo_finale),
        "per_pezzo": r(per_pezzo),
        "margine_percentuale": r(margine_pct),
        # ---- metadati / parametri effettivi ----
        "n_stampe": n_stampe,
        "n_oggetti": n_oggetti,
        "ore": r(h),
        "grammi": grammi,
        "ore_progettazione": r(ore_progettazione),
        "ore_lavoro": r(ore_lavoro),
        "percentuale_scarti": r(percentuale_scarti),
        "ricarico_percentuale": r(ricarico_percentuale),
        "prezzo_filamento": r(costo_materiale),
        "consumo_w": r(consumo_w),
        "arrotondamento_attivo": arrotonda,
    }