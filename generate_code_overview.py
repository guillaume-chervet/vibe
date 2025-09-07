#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generate_code_overview.py

Génère un fichier Markdown listant le contenu (et le code) des fichiers contenus
dans un ou plusieurs répertoires. Les fichiers sont affichés avec coloration
syntaxique adaptée au format Markdown.

Usage exemple :
    python generate_code_overview.py C:\\github\\SlimFaas\\src\\SlimFaasMcp C:\\autre\\proj -o overview.md
    # Restreindre aux C# et Dockerfile :
    python generate_code_overview.py ./src -o overview.md --include .cs --include Dockerfile
    # Ou sous forme de liste :
    python generate_code_overview.py ./src --include ".cs,.csproj,Dockerfile"
"""

import argparse
import os
from pathlib import Path
from typing import Iterable, List, Set

# === Configuration par défaut ===
# Extensions / noms spéciaux à inclure si --include n'est pas fourni
DEFAULT_INCLUDES: Set[str] = {
    ".cs", ".js", ".jsx", ".ts", ".tsx", ".json", ".mjs",
    ".css", ".scss", ".html", ".csproj", ".toml", ".sh", ".py",
    ".yml", ".yaml",
    "Dockerfile"  # gère aussi Dockerfile.*, voir file_is_included()
}

# Répertoires à ignorer
IGNORED_DIRS = {".git", "bin", "obj", ".vs", "__pycache__", "node_modules"}

# Détection du langage pour la coloration Markdown
def get_lang(path: Path) -> str:
    """Retourne l’étiquette de langage Markdown correspondant au fichier."""
    name_lower = path.name.lower()
    if name_lower == "dockerfile" or name_lower.startswith("dockerfile."):
        return "dockerfile"

    ext = path.suffix.lower()
    return {
        ".jsx": "javascript",
        ".js": "javascript",
        ".ts": "typescript",
        ".tsx": "typescript",
        ".cs": "csharp",
        ".html": "html",
        ".csproj": "xml",
        ".py": "python",
        ".sh": "bash",
        ".toml": "toml",
        ".json": "json",
        ".mjs": "javascript",
        ".css": "css",
        ".scss": "scss",
        ".yml": "yaml",
        ".yaml": "yaml",
    }.get(ext, "")

def normalize_includes(raw_items: Iterable[str]) -> Set[str]:
    """
    Normalise la liste des filtres:
    - split sur la virgule si un item contient une liste
    - trim espaces
    - force un point devant les extensions si absent (ex: 'cs' -> '.cs')
    - garde 'Dockerfile' tel quel (matchera Dockerfile et Dockerfile.*)
    """
    includes: Set[str] = set()
    for item in raw_items:
        if not item:
            continue
        parts = [p.strip() for p in item.split(",") if p.strip()]
        for p in parts:
            if p.lower() == "dockerfile":  # cas spécial
                includes.add("Dockerfile")
                continue
            if p.startswith("."):
                includes.add(p.lower())
            else:
                # si c'est manifestement une extension sans point: ajoute le point
                if len(p) <= 6 and p.isalnum():  # heuristique légère
                    includes.add("." + p.lower())
                else:
                    # autre nom exact (peu probable), on le garde tel quel
                    includes.add(p)
    return includes

def file_is_included(path: Path, include_filters: Set[str]) -> bool:
    """
    Détermine si un fichier correspond aux filtres.
    - Si 'Dockerfile' est dans les filtres, match 'Dockerfile' ET 'Dockerfile.*' (case-insensitive).
    - Sinon, match par extension (ex: '.cs', '.ts', etc.).
    """
    name = path.name
    name_lower = name.lower()

    # Cas spécial Dockerfile
    if "Dockerfile" in include_filters:
        if name_lower == "dockerfile" or name_lower.startswith("dockerfile."):
            return True

    # Extensions
    ext = path.suffix.lower()
    if ext and ext in include_filters:
        return True

    # Fichiers sans extension explicitement nommés dans les filtres (rare)
    if name in include_filters or name_lower in include_filters:
        return True

    return False

def collect_markdown(base_dirs: List[Path], include_filters: Set[str]) -> List[str]:
    """Parcourt les répertoires et construit les lignes Markdown."""
    markdown_lines: List[str] = ["# Code Overview\n"]

    for base_dir in base_dirs:
        base_dir = base_dir.resolve()
        if not base_dir.is_dir():
            print(f"[Avertissement] {base_dir} n'est pas un répertoire valide, ignoré.")
            continue

        markdown_lines.append(f"\n## Dossier : `{base_dir}`\n")

        for root, dirs, files in os.walk(base_dir, topdown=True):
            # Filtrage des dossiers ignorés
            dirs[:] = [d for d in dirs if d not in IGNORED_DIRS and not d.startswith(".")]

            for file in files:
                abs_path = Path(root) / file
                if not file_is_included(abs_path, include_filters):
                    continue

                rel_path = abs_path.relative_to(base_dir).as_posix()
                try:
                    # Lecture texte UTF-8 ; en cas d'échec, on skip avec message
                    with abs_path.open("r", encoding="utf-8") as f:
                        content = f.read()
                    lang = get_lang(abs_path)
                    markdown_lines.append(f"### `{rel_path}`\n")
                    markdown_lines.append(f"```{lang}\n{content}\n```\n")
                except Exception as e:
                    print(f"[Erreur lecture] {rel_path}: {e}")
    return markdown_lines

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Génère un aperçu Markdown du code présent dans un ou plusieurs répertoires."
    )
    parser.add_argument(
        "dirs",
        nargs="+",
        help="Un ou plusieurs chemins de répertoires à analyser",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="code_overview.md",
        help="Chemin du fichier Markdown de sortie",
    )
    parser.add_argument(
        "--include",
        action="append",
        default=None,
        help=(
            "Filtre(s) des types de fichiers à inclure. "
            "Accepte plusieurs occurrences ou une liste séparée par des virgules. "
            "Exemples: --include .cs --include Dockerfile  ou  --include \".cs,.csproj,Dockerfile\". "
            "Si non fourni, on utilise une liste par défaut."
        ),
    )
    args = parser.parse_args()

    # Ligne de commande prioritaire : si --include est fourni, on ignore DEFAULT_INCLUDES
    include_filters = normalize_includes(args.include) if args.include else DEFAULT_INCLUDES

    base_dirs = [Path(p) for p in args.dirs]
    markdown_lines = collect_markdown(base_dirs, include_filters)

    output_md = Path(args.output).resolve()
    with output_md.open("w", encoding="utf-8") as f:
        f.write("\n".join(markdown_lines))

    print(f"✅ Markdown généré : {output_md}")

if __name__ == "__main__":
    main()
