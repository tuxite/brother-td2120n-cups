# Pilote CUPS pour la Brother TD-2120N

Imprimer des étiquettes **51 × 26 mm** (Brother RD, ID 422) sur une Brother TD-2120N
depuis n'importe quelle application Linux (LibreOffice, gLabels, Inkscape, navigateur…),
sans le pilote propriétaire Brother.

Le pilote s'appuie sur [brother_ql](https://github.com/tuxite/brother_ql/tree/td-2120n)
(branche `td-2120n`), qui ajoute à brother_ql ce dont la série TD a besoin :
- l'information de support `ESC i U` ;
- le mode de compression envoyé à chaque fois (sinon l'imprimante garde celui de P-touch Editor) ;
- les marges propres à la tête 203 dpi.

## Fonctionnement

```
application ──PDF──▶ CUPS ──▶ pdftotd2120n ──raster Brother──▶ socket://imprimante:9100
```

- `ppd/brother-td2120n.ppd` : un seul format, 51 × 26 mm, qui s'affiche dans les applications ; zone imprimable de 47,8 × 19,6 mm (marges de 1,5 mm sur les côtés et de 3 mm aux extrémités) ; deux options, *Black and White Threshold* et *Dithering*.
- `filter/pdftotd2120n` : rend chaque page à 203 dpi avec `pdftoppm`, découpe la zone imprimable, puis la convertit en instructions raster avec brother_ql.
- `find-printer.py` : trouve l'imprimante par mDNS (Bonjour) et donne une URI avec son nom `.local`, qui reste valable même si le DHCP lui donne une autre adresse.
- `test/test_chart_51x26.pdf` : mire de calage vectorielle, à la taille exacte de l'étiquette (`test/test_chart.py` la régénère).

## Installation

Prérequis (Debian/Ubuntu) :

```bash
sudo apt install cups python3-venv poppler-utils git avahi-daemon libnss-mdns
```

Puis, l'imprimante allumée et sur le réseau :

```bash
sudo ./install.sh
```

Le script :
- installe brother_ql (branche `td-2120n`) dans un environnement Python à part, `/opt/brother-td2120n/venv` ;
- installe le filtre dans `/usr/lib/cups/filter` et le PPD dans `/usr/share/ppd/brother-td2120n/` ;
- crée la file `TD-2120N`, non partagée, vers l'imprimante trouvée par mDNS.

Variantes :

```bash
sudo ./install.sh socket://BRNxxxxxxxxxxxx.local:9100 TD-2120N   # URI et nom de file explicites
```

```bash
sudo BROTHER_QL=/chemin/vers/brother_ql ./install.sh             # brother_ql depuis une copie locale
```

```bash
sudo ./install.sh --uninstall                                    # tout retirer
```

Test :

```bash
lp -d TD-2120N test/test_chart_51x26.pdf
```

Le cadre doit tomber à 1,5 mm des bords latéraux et à 3 mm des extrémités.

## Utilisation

- **LibreOffice Writer :** choisir l'imprimante `TD-2120N`. Le format de la page fait partie du document : dans *Format ▸ Page*, régler 50,8 × 25,6 mm en paysage, avec des marges de 1,5 mm à gauche et à droite et de 3 mm en haut et en bas. Une page = une étiquette.
- **Autres applications :** choisir le format « 51 x 26 mm ». Une page en portrait est tournée automatiquement. Une page d'une autre taille est réduite et centrée, et un avertissement apparaît dans le journal CUPS.
- **En ligne de commande :** `lp -d TD-2120N -o BrThreshold=60 -o BrDither=True fichier.pdf`.

## Conseils pour la TD-2120N

- **Désactiver IPP et AirPrint** dans l'interface web de l'imprimante (*Réseau ▸ Protocole*), en gardant *Raw Port* et *mDNS*. Sinon, les applications proposent aussi une destination « Brother_TD_2120N » en IPP Everywhere, qui ne connaît que les formats Letter et A4.
- Si `cups-browsed` crée tout de même une file automatique, ajouter `BrowseFilter NOT usb_MDL TD-2120N` à `/etc/cups/cups-browsed.conf`.
- **Mot de passe de l'interface web :** il est imprimé sur l'étiquette sous l'imprimante, cachée par le bloc batterie s'il est monté.
- **Pare-feu applicatif (OpenSnitch…) :** autoriser le backend CUPS `socket` à joindre le port 9100, sinon le travail reste bloqué avec le message « imprimante injoignable ».

## Limites

- Un seul format pour l'instant (51 × 26 mm), le seul testé. Pour ajouter un autre format, il faut ajouter l'étiquette à brother_ql (avec ses 127 octets d'information de support), puis une entrée `PageSize` au PPD.
- Testé sur la TD-2120N seulement (firmware 1.14). La TD-2130N utilise le même protocole, mais n'a pas été essayée.

## Licence

GPL-3.0, comme brother_ql.
