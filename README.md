# Modules de Merly

Ce dépôt est le marché des modules de Merly.

- `catalogue.json` : la liste des modules proposés dans Merly. Merly ne propose rien d'autre.
- `modules/<id>/` : le code de chaque module (module.json, ui.js, module.py).
- Chaque version d'un module est publiée dans les Releases (`<id>-<version>.zip`). Le catalogue donne sa taille et son empreinte SHA-256 : Merly refuse tout fichier différent.

Un module est ajouté ou mis à jour seulement après vérification par l'équipe dev de Merly.
