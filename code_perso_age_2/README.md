# code_perso

Ce dossier contient une implémentation Python qui construit le graphe `graph_C`
à partir d'une matrice de dissimilarité. Il contient également un outil pour
construire ce graphe à partir des intervalles et des bags exportés par la
version Go `clustules-main_2`.

Les deux parcours partagent les étapes de construction de l'hypergraphe, des
composantes et de `graph_C`, mais **ne calculent pas nécessairement les mêmes
intervalles ni les mêmes bags**. Le parcours Python part des partitions
minimales; l'export Go contient les bags calculés par l'algorithme Go.

## Contenu du dossier

- `main.py` : pipeline Python complet depuis la matrice, rendu PDF et export
  JSON du graphe.
- `diss_to_part.py` : relations booléennes et partitions issues de la matrice.
- `part_to_inter.py` : partitions minimales, intervalles, bags et classification
  des couples.
- `inter_to_T.py` : bags qui partitionnent un intervalle associé à un couple
  `(x, y)` de `T`, groupes `T_groups`, hypergraphe et graphe `T_graph`.
- `inter_to_cliques.py` : cliques, hypergraphe, composantes connexes et graphe
  `graph_C`.
- `json_to_graph.py` : lecture de l'export Go et création d'un rendu PNG.
- `test/` : tests unitaires avec `pytest`.

## Prérequis

- Python 3.
- Le paquet Python `graphviz`.
- Le programme Graphviz `sfdp` accessible depuis le `PATH` pour les rendus.

Installation du paquet Python, si nécessaire :

```powershell
python -m pip install graphviz
```

Le paquet Python ne remplace pas l'installation du programme Graphviz. Vérifier
que `sfdp -V` fonctionne dans le terminal.

## Parcours Python depuis une matrice

Depuis le dossier `code_perso`, exécuter :

```powershell
python .\main.py
```

Le programme lit la matrice indiquée par `matrix_path` dans `main.py`
(actuellement `exemple.mat`) et nomme les sorties selon le nom du fichier
d'entrée. Par exemple, avec `exemple.mat`, il produit :

- `graph_C_exemple.pdf` et `graph_C_exemple.json` : graphe construit à
  partir des cliques `C`;
- `graph_T_exemple.pdf` et `graph_T_exemple.json` : graphe construit à
  partir des groupes de bags associés aux intervalles `T`.

Les indices d'éléments dans les graphes et JSON sont numérotés à partir de
zéro. Les noms présents dans la matrice servent à identifier les lignes, mais
les nœuds du rendu affichent les indices.

### Format de la matrice d'entrée

`main.py` attend une matrice triangulaire avec un nom par ligne. Il accepte les
formes inférieure et supérieure, diagonale comprise. Pour la forme inférieure,
la ligne d'indice `i` contient `i + 1` distances; pour la forme supérieure,
elle en contient `n - i`. Les distances peuvent être des entiers ou des nombres
décimaux (avec un point comme séparateur décimal).

Exemple :

```text
ObjetA 0
ObjetB 4.5 0
ObjetC 7.25 3 0
```

Le format supérieur correspondant est :

```text
ObjetA 0 4.5 7.25
ObjetB 0 3
ObjetC 0
```

La matrice complète et symétrique est reconstruite par le programme. Pour
utiliser un autre jeu de données, placer le fichier dans `code_perso` et changer
`matrix_path` dans `main.py`.

## Étapes et fonctions principales

Le chemin Python exécuté par `main.py` est le suivant :

1. **Lecture de la matrice** — `load_dissimilarity_matrix` transforme le
   fichier en une liste de noms et une matrice symétrique `D` de nombres.
2. **Relations de dissimilarité** — `apresjan(D)` produit une matrice booléenne
   par élément. Chaque matrice indique les relations définies par la
   comparaison des dissimilarités.
3. **Fermeture transitive finale** — `Roy_Warshall` calcule la fermeture
   transitive de chaque matrice booléenne. Le graphe final est construit à
   partir de ces matrices, comme dans `code_perso`.
4. **Partitions** — `extract_part` ignore l'indice central et calcule les
   composantes connexes des autres éléments de chaque matrice.
5. **Partitions minimales** — `Partitions_Minimales` raffine ces partitions
   par intersections de blocs.
6. **Intervalles** — `create_M_inter` construit une matrice `M_inter` où
   chaque cellule contient la liste des indices appartenant à l'intervalle
   correspondant. La diagonale contient `[i]`; les intervalles sont symétriques.
7. **Couples et cliques** — `C_and_T` sépare les couples en familles `C` et
   `T` selon leurs bags. `Cliques` construit ensuite les cliques comme des
   ensembles de bags et élimine les doublons.
8. **Hypergraphes et graphes** — `hypergraph` utilise les bags des cliques
   comme hyperarêtes, `connex` calcule les composantes et `graph_C` construit
   le graphe `C`. Pour `T`, `T_groups` construit les groupes de bags,
   `T_hypergraph` et `connex` calculent ses composantes, puis `T_graph` crée le
   graphe `T`.

Les âges sont calculés séparément du graphe final. `Roy_Warshall_steps` fournit
les matrices de l'étape initiale `0` jusqu'à la fermeture complète `n`. À
chaque étape, `extract_modules` applique le test de modules fondé sur les
groupes de lignes : les éléments du bag doivent tous appartenir au même groupe
généré pour chaque élément extérieur, sans exiger que ce groupe soit exactement
le bag. Les bags finaux sont testés directement, même s'ils ne sont pas eux-mêmes
générés exactement par une ligne;
les partitions, intervalles et hypergraphes ne sont pas reconstruits aux étapes
intermédiaires. Le premier indice d'étape où un bag est reconnu est son âge.

Tous les bags finaux doivent être reconnus au plus tard à l'étape `n`;
sinon le calcul échoue explicitement au lieu de leur attribuer un âge de repli.
L'âge d'une clique ou d'un groupe T est le maximum des âges de ses bags.
Pour une composante, l'âge est le premier seuil auquel les hyperarêtes finales
dont le bag est apparu relient tous ses éléments. Ce calcul utilise les bags
finaux triés par âge et ne construit aucun hypergraphe intermédiaire.

Dans `graph_C`, `c` désigne une clique, `s` une composante ou arête simple, et
`d` une composante ou arête double. Les règles de typage et de représentation
sont implémentées dans `inter_to_cliques.py`.

`part(t, M_inter, minimal_partition)` dans `inter_to_T.py` construit la liste
des bags pour `t = (x, y)`, en commençant par les bags de `x` et `y`, puis en
traitant les éléments restants de l'intervalle. La fonction vérifie au passage
que les bags sont non vides, deux à deux disjoints et couvrent exactement
`M_inter[x][y]`; une violation provoque une `ValueError`.

`T_groups(T, minimal_partition, M_inter)` applique cette construction à chaque
couple de `T`, normalise l'ordre des bags et supprime les groupes répétés.
`T_graph` relie ensuite les groupes aux composantes de l'hypergraphe selon les
mêmes règles de type simple/double que `graph_C`. Les nœuds de groupe du graphe
`T` sont de type `t`; ceux du graphe `C` sont de type `c`.

## Construire un PNG depuis l'export Go

### 1. Produire le JSON Go

Depuis le dossier `clustules-main_2`, lancer :

```powershell
go run .
```

Le programme écrit `out/go_intervals_giraudoux.json`. Ce JSON contient :

- les indices et noms des éléments;
- les intervalles originaux et ceux de `NUFamily` (triangle supérieur,
  diagonale comprise);
- les maxima, leurs intervalles maximaux et leurs bags calculés par Go.

### 2. Construire le graphe et le PNG

Depuis `code_perso`, lancer :

```powershell
python .\json_to_graph.py ..\clustules-main_2\out\go_intervals_giraudoux.json
```

Par défaut, le PNG est créé dans `code_perso` avec le suffixe `_graph.png`,
par exemple `go_intervals_giraudoux_graph.png`. Pour choisir un autre chemin :

```powershell
python .\json_to_graph.py ..\clustules-main_2\out\go_intervals_giraudoux.json -o .\mon_graphe.png
```

`json_to_graph.py` sélectionne les maxima Go de type `C` et leurs bags. Il
utilise les bags comme hyperarêtes, puis réutilise `connex` et `graph_C` pour
construire le graphe. Il **ne recalcule pas** les partitions minimales ni les
bags Python à partir des intervalles Go. Les intervalles sont conservés dans le
JSON pour consultation et comparaison.

## Format du JSON du graphe Python

Les fichiers `graph_C_<dataset>.json` et `graph_T_<dataset>.json` contiennent
deux listes. Chaque sommet contient son âge dans `age` (ou `null` si
indéterminé) :

- `vertices` : sommets de groupe de type `c` ou `t` avec leurs `bags`, ou
  sommets `s`/`d` avec leurs `elements`;
- `edges` : identifiants `source` et `target` avec le type `s` ou `d`.

Exemple de sommet clique :

```json
{"id": "v0", "type": "t", "bags": [[0], [1, 2]]}
```

Le JSON Python représente le graphe calculé par `main.py`; il ne s'agit pas du
format de l'export des intervalles Go.

## Tests

Depuis `code_perso` :

```powershell
python -m pytest -q
```

## Pseudocodes des algorithmes spécifiés

Convention : `X = {0, ..., n-1}`. Les éléments d'une partition sont appelés
blocs; les intervalles et bags sont des ensembles d'indices.

### Algo-apresjan(D) -> (B_x) pour x dans X :

```text
pour chaque x dans X :
    pour chaque y dans X :
        pour chaque z dans X :
            B_x[y][z] <- (D[y][z] < min(D[x][y], D[x][z]))
renvoyer les n matrices B_x
```

### Algo-Roy_Warshall(B) -> fermeture transitive de B :

```text
R <- copie de B
pour chaque pivot k dans X :
    pour chaque i dans X :
        pour chaque j dans X :
            R[i][j] <- R[i][j] OU (R[i][k] ET R[k][j])
renvoyer R
```

### Algo-extract_part((B_i)) -> (P_i) pour i dans X :

```text
pour chaque matrice B_i :
    V_i <- X sans i
    créer un graphe non orienté sur V_i
    relier j et k si B_i[j][k] = 1 ou B_i[k][j] = 1
    P_i <- les composantes connexes de ce graphe
renvoyer les partitions P_i
```

Une version intermédiaire fondée sur l'intersection de groupes qui se
chevauchent a été abandonnée; le pipeline final reprend cette extraction par
composantes connexes.

### Algo-Intersection(P_A, P_B) -> P :

```text
P <- ensemble vide
pour chaque bloc E de P_A :
    pour chaque bloc F de P_B :
        I <- E inter F
        si I n'est pas vide :
            ajouter I à P
renvoyer P
```

### Algo-Partitions_Minimales(P) -> P_min :

```text
P_min <- liste vide
pour chaque x dans X :
    P_x_min <- liste vide
    pour chaque bloc E de P_x :
        P_E <- {E}
        pour chaque z dans X sans les éléments de E :
            P_E <- Intersection(P_E, P_z)
        ajouter les blocs de P_E à P_x_min
    ajouter P_x_min à P_min
renvoyer P_min
```

### Algo-inter(P_min, x, y) -> [x,y] :

```text
I <- {x}
pour chaque z dans X :
    si un bloc E de P_z contient x et ne contient pas y :
        ajouter z à I
renvoyer I
```

Cette version remplace la première esquisse de `trouve_inter`, qui ne testait
pas l'appartenance de `x` et `y` aux blocs. La fonction a ensuite été renommée
`inter`.

### Algo-create_M_inter(P_min) -> M_inter :

```text
pour chaque x dans X :
    M_inter[x][x] <- {x}
    pour chaque y dans X tel que y > x :
        I <- inter(P_min, x, y)
        M_inter[x][y] <- I
        M_inter[y][x] <- I
renvoyer M_inter
```

### Algo-bag(P_min, x, y, M_inter) -> bag(x,y) :

```text
pour chaque bloc E de P_y :
    si E contient x :
        renvoyer E inter M_inter[x][y]
```

L'intersection du bag avec l'intervalle est l'intersection usuelle d'ensembles.
`M_inter` est fourni afin de ne pas recalculer l'intervalle.

### Algo-C_and_T(P_min, M_inter) -> (C,T) :

```text
C <- liste vide
T <- liste vide
pour chaque paire x,y dans X telle que x < y :
    A <- bag(x,y)
    B <- bag(y,x)
    si A inter B est vide :
        si A union B = M_inter[x][y] :
            ajouter (x,y) à C
        sinon :
            ajouter (x,y) à T
renvoyer (C,T)
```

Les résultats sont les couples `(x,y)`, et non les intervalles répétés. Les
paires diagonales ne sont pas traitées. `P_min` est fourni à la fonction car
elle calcule les bags; il était omis dans la première signature proposée.

### Algo-Cliques(C, P_min, M_inter) -> Cliques :

```text
Cliques <- liste vide
C_paires <- ensemble des paires non ordonnées de C
pour chaque paire (x,y) de C :
    K <- {bag(x,y), bag(y,x)}
    pour chaque z dans X :
        si x n'appartient pas à M_inter[y][z]
           et y n'appartient pas à M_inter[x][z]
           et (y,z) appartient à C_paires
           et (x,z) appartient à C_paires :
            ajouter bag(z,x) à K
normaliser chaque K comme un ensemble de bags sans ordre ni doublon
ajouter chaque K distinct à Cliques
renvoyer Cliques
```

Les bags répétés et les cliques ayant les mêmes bags sont dédupliqués; les
paires auxiliaires `(x,z)` et `(y,z)` doivent également appartenir à `C`.

### Algo-part(t, M_inter, P_min) -> partition de bags :

```text
t <- (x,y)
I <- M_inter[x][y]
K <- {bag(x,y), bag(y,x)}, chaque bag restreint à I
retirer de I les éléments déjà couverts par K
tant que I n'est pas vide :
    z <- un élément de I
    B <- bag(z,x) restreint à l'intervalle M_inter[x][y]
    si B intersecte un bag déjà dans K :
        B <- bag(z,y) restreint à M_inter[x][y]
    ajouter B à K
    retirer de I les éléments de B
vérifier que les bags de K sont non vides, disjoints et couvrent M_inter[x][y]
renvoyer K
```

La règle de remplacement par `bag(z,y)` est la modification demandée lorsque
`bag(z,x)` intersecte un bag déjà choisi.

### Algo-T_groups(T, P_min, M_inter) -> T_groups :

```text
T_groups <- liste vide
pour chaque paire t de T :
    K <- part(t, M_inter, P_min)
    normaliser K comme un ensemble de bags sans ordre ni doublon
    si K n'est pas déjà dans T_groups :
        ajouter K à T_groups
renvoyer T_groups
```

### Algo-groupes_par_centre((B_x)) -> (G_x) :

```text
pour chaque centre x dans X :
    G_x <- ensemble vide
    pour chaque ligne y de B_x telle que y != x :
        V <- {z dans X sans x | B_x[y][z] = 1}
        si V n'est pas vide :
            ajouter V à G_x
        pour chaque z dans X sans x et sans les éléments de V :
            ajouter {z} à G_x
renvoyer les familles G_x, sans doublons
```

### Algo-extract_modules((B_x), candidats) -> modules reconnus :

```text
G <- groupes_par_centre((B_x))
modules <- ensemble vide
pour chaque candidat M :
    est_module <- vrai
    pour chaque x dans X sans les éléments de M :
        si aucun groupe H de G_x ne contient M :
            est_module <- faux
    si est_module :
        ajouter M à modules
ajouter X et tous les singletons à modules
renvoyer modules
```

La condition de validation a été modifiée : il suffit que les éléments du bag
soient tous dans un même groupe `H`; le groupe n'a pas à être exactement égal
au bag. Les bags finaux sont passés comme `candidats`, même si aucune ligne ne
génère exactement l'un d'eux.

### Algo-find_bag_ages((B_x), bags_finaux) -> âges_des_bags :

```text
calculer les matrices Roy_Warshall_steps(B_x), pour chaque x
bags_a_tester <- bags_finaux
pour chaque étape i de 0 à n :
    R_i <- la matrice à l'étape i de chaque fermeture Roy-Warshall
    M_i <- extract_modules((R_i), bags_a_tester)
    pour chaque bag dans bags_a_tester intersect M_i :
        âge[bag] <- i
        retirer bag de bags_a_tester
si bags_a_tester n'est pas vide :
    signaler une erreur
renvoyer âge
```

L'étape 0 est la matrice initiale; l'étape `n` est la fermeture complète. Le
premier âge reconnu est conservé. Contrairement à une ancienne proposition,
les graphes finaux restent construits par le pipeline à partitions; les modules
servent uniquement à dater leurs bags.

### Algo-âge_des_groupes_et_composantes -> âges_des_sommets :

```text
pour chaque clique C ou groupe T :
    âge du groupe <- maximum des âges de ses bags
pour chaque composante finale :
    trier ses hyperarêtes finales par âge de bag croissant
    ajouter les hyperarêtes dans cet ordre
    âge de la composante <- premier âge où tous ses éléments sont connexes
renvoyer les âges des groupes et composantes
```

### Algo-Main(D) -> graph_C et graph_T avec âges :

```text
B <- apresjan(D)
fermer chaque B_x avec Roy_Warshall
état_final <- construire partitions, intervalles, cliques, T_groups,
              composantes et graphes depuis les matrices fermées
bags_finaux <- bags des cliques et des T_groups de état_final
âges_des_bags <- find_bag_ages((B_x), bags_finaux)
calculer les âges des groupes et composantes finaux
afficher et exporter graph_C et graph_T avec leurs âges
renvoyer graph_C et graph_T
```

La proposition antérieure de construire les intervalles directement depuis une
famille de modules a été abandonnée; elle n'est pas utilisée dans ce pipeline.

### Algo-hypergraph(X, groupes) -> H=(X,E) :

```text
E <- ensemble vide
pour chaque groupe de cliques ou de T_groups :
    pour chaque bag B du groupe :
        si B n'est pas vide :
            ajouter B à E sans doublon
renvoyer H=(X,E)
```

Les sommets de l'hypergraphe sont tous les éléments de `X`; ses hyperarêtes
sont les bags des cliques pour `H_C`, ou les bags des `T_groups` pour `H_T`.

### Algo-connex(H=(X,E)) -> composantes connexes :

```text
initialiser Union-Find avec chaque sommet de X dans sa propre classe
pour chaque hyperarête B de E :
    si B n'est pas vide :
        choisir un élément b de B
        pour chaque autre élément v de B :
            UNION(b,v)
regrouper les sommets ayant le même représentant FIND
renvoyer ces groupes, y compris les sommets isolés
```

`connex` calcule donc les composantes par Union-Find; chaque hyperarête relie
tous ses éléments entre eux.

### Algo-graph_C(Cliques, composantes_C) -> (V_C,E_C) :

```text
normaliser et dédoublonner les cliques comme ensembles de bags
créer un sommet de type c pour chaque clique K
initialiser chaque composante Q avec le type s
pour chaque clique K et composante Q :
    B_Q <- {B dans K | B est inclus dans Q}
    si B_Q n'est pas vide :
        si un bag B de B_Q est strictement inclus dans Q :
            type du sommet Q <- d
        type de l'arête (K,Q) <- d si |B_Q| > 1, sinon s
créer un sommet pour chaque composante avec son type s ou d
créer les arêtes d'incidence calculées entre cliques et composantes
renvoyer (V_C,E_C)
```

Un sommet composante est simple (`s`) si aucun bag incident n'est strictement
plus petit que lui; il est double (`d`) si au moins un bag y est strictement
inclus. Une arête est double si la clique a plusieurs bags inclus dans cette
composante; sinon elle est simple.

### Algo-T_graph(T_groups, composantes_T) -> (V_T,E_T) :

```text
appliquer Algo-graph_C en remplaçant chaque sommet clique de type c
par un sommet T_groups de type t
utiliser les bags des T_groups pour calculer les incidences et leurs types
renvoyer (V_T,E_T)
```

Les fonctions de rendu et d'export n'ont pas reçu de pseudocode algorithmique.
