# Changelog

## 0.1.9

- **Configurer** : option **Afficher la variation des lumières**. Décochée, les éclairages restent en marche / arrêt, sans glisser pour varier

## 0.1.8

- Ouvertures : une baie / fenêtre et son volet s’affichent sur **une seule tuile** (ex. Baie vitrée Sud + Volet Sud)
- Ouvertures : le bandeau n’affiche plus « Tout est fermé » deux fois
- **Configurer** : champs **Ordre des lumières** et **Ordre des ouvertures** (une entité par ligne)
- Ouvertures : tuiles plus compactes, sans répéter la pièce ni l’état déjà visible sur le dessin
- Lumières : le suffixe **(Lumière)** des noms Home Assistant n’est plus affiché

## 0.1.7

- Page **Ouvertures** dans l’app Maison : tuiles illustrées (baie, fenêtre, porte, portail, garage, piscine), groupées par pièce
- Portail et garage commandables depuis la tuile (Ouvrir / Fermer / Stop), avec popup de confirmation
- Accueil : carte si une ouverture est ouverte
- Compatible capteurs HA et états du module Gestion des ouvertures, sans en dépendre

## 0.1.6

- Branding : logo / bannière / icônes PWA remplacés par le visuel villa perso (plus Usvegliu)

## 0.1.5

- `ha_home_ui.house_link` renvoie maintenant une **réponse JSON** (url + token) dans Outils de développement
- Notification persistante plus explicite + capteurs Lien / Chemin / Token tablette
- Meilleure construction de l’URL LAN si `internal_url` est vide

## 0.1.4

- **Configurer = un seul écran** avec ~50 champs : clim, lumières, accès, ouvertures, caméras, bornes, TV×4, son×6
- Ajout ouvertures (portes/fenêtres) + sélecteur d’entités libres
- Plus d’écran suivant obligatoire pour voir les options

## 0.1.3

- **Configurer** : thermostats, lumières, accès, caméras, piscine… visibles dès le 1er écran
- TV & son passent sur l’écran suivant

## 0.1.2

- Assistant d’ajout multi-écrans : choix des entités dès l’installation
- Capteur **Lien tablette** + notification persistante avec l’URL Maison
- README : où cliquer pour Configurer / ouvrir l’interface

## 0.1.1

- Fix crash 500 au chargement du flux de configuration sur Home Assistant récent
- OptionsFlow aligné API HA 2024.4+ (`self.config_entry` fourni par le core)
- Sélecteurs Entity/Select/Boolean officiels (même pattern que Usvegliu)

## 0.1.0

- Première version installable via HACS
- Intégration `ha_home_ui` : PWA Maison tablette murale (LAN)
- Options : clim, lumières, accès, TV (4 slots), son (6 zones), piscine, infos
- Lien tablette : `/ha_home_ui/house/<token>`
