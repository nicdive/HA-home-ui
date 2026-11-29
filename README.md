# HA Wall Panel Card

Custom card Home Assistant pour interface murale iPad, basée sur la grammaire visuelle de l'UI Maison de Usvegliu et pensée pour rester partageable avec cette base plus tard.

## Objectifs couverts

- style visuel repris de la base Usvegliu
- usage LAN / PWA tablette
- aucune logique location, token invité ou workflow séjour
- options de configuration ordonnées
- entités sélectionnables par domaine
- zones TV et son avec nommage explicite
- sections dédiées : lumières, accès, clim, pool, info

## Installation

1. Copier `ha-wall-panel-card.js` dans `/config/www/ha-wall-panel-card.js`
2. Ajouter la ressource Lovelace :

```yaml
url: /local/ha-wall-panel-card.js
type: module
```

3. Ajouter la carte :

```yaml
type: custom:ha-wall-panel-card
title: Maison
subtitle: Interface murale
greeting: Bienvenue
tab_order:
  - home
  - climate
  - lights
  - access
  - openings
  - pool
  - sound
  - tv
  - info
climate:
  entities:
    - climate.salon
    - climate.chambre_principale
lights:
  entities:
    - entity: light.salon
      name: Salon
      group: Jour
    - entity: light.cuisine
      name: Cuisine
      group: Jour
access:
  entities:
    - entity: lock.porte_entree
      name: Porte d'entrée
    - entity: cover.portail
      name: Portail
openings:
  entities:
    - entity: binary_sensor.fenetre_salon
      name: Fenêtre salon
      type: window
    - entity: binary_sensor.porte_terrasse
      name: Baie terrasse
      type: baie
    - entity: cover.volet_chambre_amis
      name: Volet chambre d'amis
      type: shutter
pool:
  temperature: sensor.pool_temperature
  ph: sensor.pool_ph
  lights:
    - entity: light.pool
      name: Éclairage bassin
sound:
  zones:
    - entity: media_player.salon
      name: Salon
    - entity: media_player.terrasse
      name: Terrasse
tv:
  zones:
    - entity: media_player.tv_salon
      name: Salon TV
info:
  items:
    - label: Wi-Fi
      value: Maison-Invite
    - label: Temp. extérieure
      entity: sensor.outdoor_temperature
```

## Configuration

### Métadonnées

- `title`: titre principal
- `subtitle`: sous-titre optionnel
- `greeting`: texte d’accueil
- `tab_order`: ordre des onglets parmi `home`, `climate`, `lights`, `access`, `openings`, `pool`, `sound`, `tv`, `info`

### Domaines

- `climate.entities`: liste d’entités `climate.*`
- `lights.entities`: liste d’objets `{ entity, name, group }`
- `access.entities`: liste d’objets `{ entity, name }` compatible surtout avec `lock`, `cover`, `switch`, `button`
- `openings.entities`: liste d’objets `{ entity, name, type }` pour fenêtres, portes, baies et volets (`type`: `window`, `door`, `baie`, `shutter`) ; la page affiche en tête uniquement les ouvertures en cours hors volets
- `pool.temperature`: capteur température
- `pool.ph`: capteur pH
- `pool.lights`: liste d’objets `{ entity, name }`
- `sound.zones`: liste d’objets `{ entity, name }` sur `media_player`
- `tv.zones`: liste d’objets `{ entity, name }` sur `media_player`
- `info.items`: liste d’objets `{ label, entity, value }`

## Éditeur Lovelace

La carte expose un éditeur :

- champs de tête de carte
- ordre des onglets
- sélecteurs d’entités filtrés par domaine
- zones TV / son nommables
- regroupement des lumières par pièce
- page ouvertures dédiée, pouvant réutiliser les mêmes entités que le module ouvertures du HA

## Notes d’architecture

- un seul module autonome pour faciliter l’installation dans Home Assistant
- structure interne déjà découpée par domaines et helpers pour préparer un futur partage avec la base UI Usvegliu
- palette, arrondis, densité et hiérarchie visuelle conservés pour rester cohérents avec l’UI validée
- la carte consomme directement les entités Home Assistant ; elle ne lit pas la composition du dashboard Lovelace lui-même, ce qui évite un couplage fragile aux widgets