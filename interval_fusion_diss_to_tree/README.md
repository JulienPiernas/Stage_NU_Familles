# interval_fusion

Ce dossier contient une implémentation Python qui construit et rend uniquement
le graphe combiné `graph_C_T` à partir d'une matrice de dissimilarité, en
utilisant les boules et leur fermeture par fusion. Il contient également un
outil pour construire un graphe C à partir des intervalles et bags exportés par
la version Go `clustules-main_2`.

Le parcours Python construit les intervalles en fermant la matrice des boules,
puis en déduit directement les bags. L'outil Go construit un graphe C à partir
des bags exportés. Les deux parcours ne calculent pas nécessairement les mêmes
intervalles ni les mêmes bags.

## Contenu du dossier

- `in/` : matrices de dissimilarité d'entrée.
- `out/` : PDF et JSON générés.
- `pipeline/` : étapes intermédiaires du calcul.
- `main.py` : pipeline Python complet depuis la matrice, rendu PDF et export
  JSON du graphe combiné.
- `pipeline/diss_to_inter.py` : boules, fermeture par fusion, relations booléennes et
  calcul des âges par puissances d'adjacence.
- `pipeline/part_to_inter.py` : fermeture d'intervalles vers bags et classification C/T.
- `pipeline/inter_to_T.py` : bags qui partitionnent un intervalle associé à un couple
  `(x, y)` de `T`, groupes `T_groups`, hypergraphe et graphe `T_graph`.
- `pipeline/inter_to_cliques.py` : cliques, hypergraphe, composantes connexes, graphes
  `graph_C` et `graph_C_T`.
- `pipeline/json_to_graph.py` : lecture de l'export Go et création d'un rendu PNG.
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

Depuis le dossier `interval_fusion`, exécuter :

```powershell
python .\main.py
```

Le programme lit la matrice indiquée par `matrix_path` dans `main.py` et nomme
les sorties selon le nom du fichier d'entrée. Il produit uniquement :

- `graph_C_T_<dataset>.pdf` : le rendu du graphe combiné;
- `graphs_<dataset>.json` : les sommets, arêtes et âges de ce graphe.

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
utiliser un autre jeu de données, placer le fichier dans `in/` et changer
`matrix_path` dans `main.py`.

## Étapes et fonctions principales

### Intervalles par boules de dissimilarité

La nouvelle construction commence directement depuis la matrice symétrique de
dissimilarité `diss`. Les indices des éléments vont de `0` à `n-1`.

**Algo-Boule(centre, distance, diss) -> indices de la boule fermée :**

```text
V <- liste vide
pour chaque point z :
    si diss[centre][z] <= distance :
        ajouter z à V
renvoyer V
```

**Algo-M_boules(diss) -> M_b :**

```text
pour chaque x et y :
    r <- diss[x][y]
    M_b[x][y] <- Boule(x,r,diss) inter Boule(y,r,diss)
renvoyer M_b
```

Chaque cellule de `M_b` contient les indices communs aux deux boules fermées
de rayon `diss[x][y]`, centrées respectivement en `x` et en `y`.

**Algo-fusion(M_b) -> M_bb :**

```text
pour chaque x et y :
    M_bb[x][y] <- X
    pour chaque z dans X :
        M_bb[x][y] <- M_bb[x][y] inter (M_b[x][z] union M_b[y][z])
renvoyer M_bb
```

**Algo-convex(M_b) -> matrice stabilisée :**

```text
i <- 0
M_bb <- fusion(M_b)
tant que M_b != M_bb :
    M_b <- M_bb
    M_bb <- fusion(M_bb)
    i <- i + 1
renvoyer M_bb
```

**Algo-inter_to_bags(M_inter) -> M_bag :**

```text
pour chaque x et y :
    U <- ensemble vide
    pour chaque z et t tels que 0 <= z <= t < n :
        I <- M_inter[z][t]
        si x appartient à I et y n'appartient pas à I :
            U <- U union I
    M_bag[x][y] <- U inter M_inter[x][y]
renvoyer M_bag
```

Les éléments de chaque bag sont renvoyés triés. Pour `x = y`, le bag diagonal
est le singleton `[x]`.

Le chemin Python exécuté par `main.py` est le suivant :

1. **Lecture de la matrice** — `load_dissimilarity_matrix` transforme le
   fichier en une liste de noms et une matrice symétrique `D` de nombres.
2. **Boules et fermeture** — `M_boules(D)` construit la matrice des
   intersections de boules fermées. `convex` répète `fusion` jusqu'à stabiliser
   la famille d'intervalles.
3. **Bags** — `inter_to_bags(M_inter)` applique la formule de séparation à
   chaque paire et produit `M_bag`.
4. **Classification C/T** — `C_and_T(M_inter, M_bag)` classe chaque paire
   d'éléments selon que ses deux bags sont disjoints et couvrent ou non
   l'intervalle.
5. **Groupes** — `Cliques` construit les cliques C directement depuis `M_bag`.
   `T_groups` rassemble les bags associés aux intervalles T, en vérifiant que
   chaque groupe partitionne son intervalle.
6. **Graphe combiné** — les bags des cliques forment l'hypergraphe C;
   `connex` en calcule les composantes. `graph_C_T` relie ensuite les cliques
   C et les groupes T à ces composantes, puis le programme rend et exporte
   uniquement ce graphe combiné.

Les âges restent calculés depuis les relations d'Apresjan, séparément de la
construction des intervalles et des bags : `adjacency_power_steps` calcule les
puissances booléennes cumulées jusqu'à stabilisation. L'âge d'un groupe est le
premier rang où l'union de ses bags est un module; les composantes sont datées
selon l'âge auquel leurs bags finaux les connectent. Un âge non reconnu est
exporté comme `null`.

Dans le graphe combiné, `c` désigne une clique, `t` un groupe T, `s` une
composante ou incidence simple, et `d` une composante ou incidence double.
Les groupes T sont roses; les composantes conservent leurs couleurs standard.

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

Depuis `interval_fusion`, lancer :

```powershell
python .\pipeline\json_to_graph.py ..\clustules-main_2\out\go_intervals_giraudoux.json
```

Par défaut, le PNG est créé dans `out/` avec le suffixe `_graph.png`,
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

Le fichier `graphs_<dataset>.json` contient uniquement la clé `graph_C_T`.
Elle contient les listes `vertices` et `edges`; chaque sommet contient son âge
dans `age` (ou `null` si indéterminé) :

- `vertices` : sommets de groupe de type `c` ou `t` avec leurs `bags`, ou
  sommets `s`/`d` avec leurs `elements`;
- `edges` : identifiants `source` et `target` avec le type `s` ou `d`.

Exemple :

```json
{
  "graph_C_T": {
    "vertices": [
      {"id": "v0", "type": "c", "age": 2, "bags": [[0], [1, 2]]},
      {"id": "v1", "type": "t", "age": 3, "bags": [[0], [1, 2]]},
      {"id": "v2", "type": "s", "age": 4, "elements": [0, 1, 2]}
    ],
    "edges": [
      {"source": "v0", "target": "v2", "type": "s"},
      {"source": "v1", "target": "v2", "type": "d"}
    ]
  }
}
```

`load_graphs_json(path)` lit le graphe combiné et en extrait sommets, arêtes et
âges. Les sommets de type `t` sont roses; les composantes `s`/`d` gardent leurs
couleurs habituelles. Le JSON Python représente le graphe calculé par
`main.py`; il ne s'agit pas du format de l'export des intervalles Go.

## Tests

Depuis `interval_fusion` :

```powershell
python -m pytest -q
```

## Pseudocodes des algorithmes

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

### Algo-C_and_T(M_inter, M_bag) -> (C,T) :

```text
C <- liste vide
T <- liste vide
pour chaque paire x,y dans X telle que x < y :
    A <- M_bag[x][y]
    B <- M_bag[y][x]
    si A inter B est vide :
        si A union B = M_inter[x][y] :
            ajouter (x,y) à C
        sinon :
            ajouter (x,y) à T
renvoyer (C,T)
```

### Algo-Cliques(C, M_inter, M_bag) -> Cliques :

```text
Cliques <- liste vide
C_paires <- ensemble des paires non ordonnées de C
pour chaque paire (x,y) de C :
    K <- {M_bag[x][y], M_bag[y][x]}
    pour chaque z dans X :
        si x n'appartient pas à M_inter[y][z]
           et y n'appartient pas à M_inter[x][z]
           et (y,z) appartient à C_paires
           et (x,z) appartient à C_paires :
            ajouter M_bag[z][x] à K
normaliser chaque K comme un ensemble de bags sans ordre ni doublon
ajouter chaque K distinct à Cliques
renvoyer Cliques
```


### Algo-part(t, M_inter, M_bag) -> partition de bags :

```text
t <- (x,y)
I <- M_inter[x][y]
K <- {M_bag[x][y], M_bag[y][x]}, chaque bag restreint à I
retirer de I les éléments déjà couverts par K
tant que I n'est pas vide :
    z <- un élément de I
    B <- M_bag[z][x] restreint à l'intervalle M_inter[x][y]
    si B intersecte un bag déjà dans K :
        B <- M_bag[z][y] restreint à M_inter[x][y]
    ajouter B à K
    retirer de I les éléments de B
vérifier que les bags de K sont non vides, disjoints et couvrent M_inter[x][y]
renvoyer K
```

La règle de remplacement par `bag(z,y)` est la modification demandée lorsque
`bag(z,x)` intersecte un bag déjà choisi.

### Algo-T_groups(T, M_inter, M_bag) -> T_groups :

```text
T_groups <- liste vide
pour chaque paire t de T :
    K <- part(t, M_inter, M_bag)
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
premier âge reconnu est conservé.

### Algo-adjacency_power_steps(B) -> puissances_cumulées :

```text
A <- copie booléenne de B
puissances_cumulées <- [A]
tant que A != (A OU (A produit booléen B)) :
    A <- A OU (A produit booléen B)
    ajouter une copie de A à puissances_cumulées
renvoyer puissances_cumulées
```

Le produit booléen utilise ET pour multiplier et OU pour additionner. La
matrice initiale est l'étape `0`; la séquence s'arrête dès que deux étapes
successives sont identiques.

### Algo-interval_ages((B_x), intervalles) -> âges_des_intervalles :

```text
calculer les puissances cumulées de chaque B_x
pour chaque intervalle U :
    E <- éléments extérieurs à U
    si E est vide :
        âge[U] <- 0
    sinon :
        pour chaque étape i jusqu'à la stabilisation maximale des B_x de E :
            pour chaque x dans E :
                lire sa matrice à l'étape min(i, dernière étape de B_x)
            si toutes les entrées de U × U sont vraies pour chaque x dans E :
                âge[U] <- i
                arrêter pour U
        si aucun âge n'a été trouvé :
            âge[U] <- indéterminé
renvoyer âge
```

### Algo-âge_des_groupes_et_composantes -> âges_des_sommets :

```text
pour chaque clique C ou groupe T :
    U <- union des bags de C ou du groupe T
    âge du sommet <- interval_ages((B_x), U)
pour chaque composante finale :
    trier ses hyperarêtes finales par âge de bag croissant
    ajouter les hyperarêtes dans cet ordre
    âge de la composante <- premier âge où tous ses éléments sont connexes
renvoyer les âges des groupes et composantes
```

### Algo-Main(D) -> graph_C_T avec âges :

```text
M_b <- M_boules(D)
M_inter <- convex(M_b)
M_bag <- inter_to_bags(M_inter)
(C,T) <- C_and_T(M_inter, M_bag)
Cliques <- Cliques(C, M_inter, M_bag)
T_groups <- T_groups(T, M_inter, M_bag)
H_C <- hypergraph_from_cliques(X, Cliques)
composantes_C <- connex(H_C)
construire graph_C_T avec Cliques, T_groups et composantes_C
calculer les âges depuis les relations d'Apresjan et les puissances cumulées
associer les âges aux sommets de graph_C_T
afficher et exporter uniquement graph_C_T
renvoyer graph_C_T
```


### Algo-hypergraph(X, groupes) -> H=(X,E) :

```text
E <- ensemble vide
pour chaque groupe de cliques ou de T_groups :
    pour chaque bag B du groupe :
        si B n'est pas vide :
            ajouter B à E sans doublon
renvoyer H=(X,E)
```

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

### Algo-T_graph(T_groups, composantes_T) -> (V_T,E_T) :

```text
appliquer Algo-graph_C en remplaçant chaque sommet clique de type c
par un sommet T_groups de type t
utiliser les bags des T_groups pour calculer les incidences et leurs types
renvoyer (V_T,E_T)
```

### Algo-graph_C_T(Cliques, T_groups, composantes_C) -> (V_C_T,E_C_T) :

```text
créer un sommet de type c pour chaque clique et de type t pour chaque T_group
pour chaque clique ou T_group G et composante_C Q :
    si un bag de G est égal à Q :
        créer une arête de type s vers Q
    sinon :
        compter les bags B de G strictement inclus dans Q
        si le nombre vaut 1 :
            créer une arête de type s vers Q
            typer le sommet Q en d
        si le nombre est supérieur à 1 :
            créer une arête de type d vers Q
            typer le sommet Q en d
si une autre incidence promeut Q en d :
    réutiliser le sommet Q de type d sans modifier les types des arêtes déjà créées
ne créer les sommets Q que pour les composantes ayant au moins une incidence
ne créer aucune arête directe entre une clique et un T_group
renvoyer (V_C_T,E_C_T)
```
