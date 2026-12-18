# interval_fusion

Ce projet construit le graphe combiné `graph_C_T` à partir d'une matrice de
Dissimilarités. Le parcours Python calcule les boules, ferme leurs intervalles
par fusion, dérive les bags, classe les couples en `C` et `T`, puis construit
et rend le graphe. Un outil séparé construit un graphe C à partir d'un export
JSON produit par `clustules-main_2`.

## Contenu

- `in/` : matrices de dissimilarité.
- `out/` : rendus PDF et exports JSON.
- `pipeline/` : étapes de calcul et outils de rendu.
- `main.py` : choix du jeu de données et orchestration du pipeline.
- `pipeline/render_graph.py` : chargement de la matrice, construction de l'état
  du graphe, rendu PDF et lecture/export JSON.
- `pipeline/diss_to_inter.py` : boules, fermeture par fusion et relations booléennes.
- `pipeline/part_to_inter.py` : calcul des bags et classification C/T.
- `pipeline/inter_to_T.py` : groupes T construits à partir des bags.
- `pipeline/inter_to_cliques.py` : cliques, hypergraphe, composantes et graphes.
- `pipeline/json_to_graph.py` : rendu d'un graphe depuis l'export Go.
- `test/` : tests unitaires avec pytest.

## Prérequis

- Python 3.
- Le paquet Python `graphviz`.
- Les paquets Python `numpy` et `scikit-learn` pour l'exemple Iris.
- Le programme Graphviz `sfdp` accessible depuis le `PATH`.

Installation du paquet Python :

```powershell
python -m pip install graphviz numpy scikit-learn
```

Le paquet Python ne remplace pas l'installation de Graphviz. Vérifier que
`sfdp -V` fonctionne dans le terminal.

## Exécution

Depuis le dossier `interval_fusion_diss_to_tree` :

```powershell
python .\main.py
```

Le programme lit la matrice indiquée par `matrix_path` dans `main.py` et écrit
`graph_C_T_<dataset>.pdf` ainsi que `graphs_<dataset>.json` dans `out/`.

### Format de la matrice

`main.py` attend une matrice triangulaire avec un nom par ligne. Les formats
inférieur et supérieur, diagonale comprise, sont acceptés. Les distances
peuvent être des entiers ou des nombres décimaux avec un point :

```text
ObjetA 0
ObjetB 4.5 0
ObjetC 7.25 3 0
```

Pour le format supérieur correspondant :

```text
ObjetA 0 4.5 7.25
ObjetB 0 3
ObjetC 0
```

La matrice complète et symétrique est reconstruite par le programme. Pour
utiliser un autre jeu de données, placer son fichier dans `in/` et changer
`matrix_path` dans `main.py`.

## Exemple avec Iris

`main_data.py` applique le même calcul à Iris, chargé depuis scikit-learn. Les
distances euclidiennes sont calculées depuis les mesures; les étiquettes de
classe (`0`, `1`, `2`) servent de noms dans les infobulles. Le programme écrit
`out/graph_C_T_iris.pdf` et `out/graphs_iris.json`.

```powershell
python .\main_data.py
```

## Parcours de construction

1. `M_boules(D)` construit les intersections de boules fermées.
2. `convex` applique `fusion` jusqu'à stabilisation pour produire `M_inter`.
3. `inter_to_bags(M_inter)` calcule `M_bag`.
4. `C_and_T(M_inter, M_bag)` classe les couples.
5. `Cliques` et `T_groups` construisent les groupes C et T.
6. Les bags des cliques forment l'hypergraphe C; `connex` en calcule les
   composantes. `graph_C_T` relie les cliques et groupes T à ces composantes.
7. Le programme rend le graphe combiné en PDF et exporte ses sommets et arêtes
   en JSON.

Dans le graphe, `c` désigne une clique, `t` un groupe T, `s` une composante ou
incidence simple, et `d` une composante ou incidence double. Les groupes T sont
roses; les composantes gardent leurs couleurs habituelles.

## Graphe depuis l'export Go

Depuis `clustules-main_2`, produire l'export avec :

```powershell
go run .
```

Puis, depuis ce projet, rendre le PNG :

```powershell
python .\pipeline\json_to_graph.py ..\clustules-main_2\out\go_intervals_giraudoux.json
```

Le PNG est écrit dans `out/` avec le suffixe `_graph.png`. Un autre chemin peut
être fourni avec `-o`. L'outil sélectionne les maxima Go de type `C` et leurs
bags, qu'il utilise comme hyperarêtes. Il ne recalcule pas les intervalles ni
les bags Python à partir de l'export Go.

## Format JSON Python

`graphs_<dataset>.json` contient la clé `graph_C_T` avec `vertices` et `edges`.
Les sommets de groupe `c` et `t` contiennent `bags`; les sommets de composante
`s` et `d` contiennent `elements`. Le document ne contient pas de métadonnées

```json
{
  "graph_C_T": {
    "vertices": [
      {"id": "v0", "type": "c", "bags": [[0], [1, 2]]},
      {"id": "v1", "type": "t", "bags": [[0], [1, 2]]},
      {"id": "v2", "type": "s", "elements": [0, 1, 2]}
    ],
    "edges": [
      {"source": "v0", "target": "v2", "type": "s"},
      {"source": "v1", "target": "v2", "type": "d"}
    ]
  }
}
```

## Tests

```powershell
python -m pytest -q
```
