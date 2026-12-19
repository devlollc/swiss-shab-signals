import pytest

from swiss_shab_signals import legal_entity_name

KEEP = [
    ("Neueintragung Vektra 3D GmbH, Balgach", ("Vektra 3D GmbH", "Balgach")),
    ("Neueintragung TSAMINA Sàrl, Anniviers", ("TSAMINA Sàrl", "Anniviers")),
    ("Neueintragung Roger Stephenson AG, Zug", ("Roger Stephenson AG", "Zug")),
    ("Neueintragung Praxis Dr. E. Rechsteiner GmbH, Luzern", ("Praxis Dr. E. Rechsteiner GmbH", "Luzern")),
    ("Löschung EasyVrac Sàrl en liquidation, Lausanne", ("EasyVrac Sàrl en liquidation", "Lausanne")),
    ("Löschung Fondation Résidence La Faverge, Oron", ("Fondation Résidence La Faverge", "Oron")),
    ("Mutation Corza Medical GmbH, Zürich", ("Corza Medical GmbH", "Zürich")),
    ("Neueintragung XUXU Holding AG, Domat/Ems", ("XUXU Holding AG", "Domat/Ems")),
    ("Neueintragung Casa Rossa Sagl, Lugano", ("Casa Rossa Sagl", "Lugano")),
]
DROP = [
    "Neueintragung Auto Narr Inh. Matthias Bühler, Zürich",
    "Neueintragung Pilates4all Kathrin Kummer, Lindau",
    "Neueintragung CAULMILONE Daniel, Collex-Bossy",
    "Neueintragung Domus Incolis SNC, Genève",
    "Neueintragung Atelier Des Doct'Heures Fabiano Pericles Gois Espinola Junior, Genève",
    "Neueintragung M.L. Giannini - Gestione Bar & Ristoranti, Tresa",
    "Neueintragung Hans Muster Kollektivgesellschaft, Bern",
    "Neueintragung Muster & Co Kommanditgesellschaft, Bern",
    "Neueintragung Muster, Vertretung Foo AG, Bern",
    "Neueintragung Müller Inh. Hans Müller, vormals Foo AG, Bern",
    "Neueintragung Mario Rossi ditta individuale, Lugano",
    "Neueintragung Banca SAGA di Verona, Lugano",
    "Neueintragung no town here",
    "",
]


@pytest.mark.parametrize("title,expected", KEEP)
def test_keeps_juridical_persons(title, expected):
    assert legal_entity_name(title) == expected


@pytest.mark.parametrize("title", DROP)
def test_drops_natural_persons_and_partnerships(title):
    assert legal_entity_name(title) is None
